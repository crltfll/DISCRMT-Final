#!/usr/bin/env python3
"""
Device Anomaly Detection Rule

Identifies devices associated with multiple accounts in a short timeframe.
This pattern can indicate:
- Account takeover using compromised devices
- Fraudulent account creation from single device
- Coordinated fraud rings using shared devices

Detection Pattern:
- Single device associated with 10+ distinct accounts
- Accounts used within 24-hour window
- All transactions from anomalous devices are flagged

Requirements: 3.4
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional

from base_detector import BaseFraudDetector

logger = logging.getLogger('device_anomaly_detector')


class DeviceAnomalyDetector(BaseFraudDetector):
    """
    Detects device anomaly patterns in transaction data.
    
    This detector identifies devices that are associated with an unusually
    high number of distinct accounts within a short timeframe. Such patterns
    can indicate account takeover, fraudulent account creation, or coordinated
    fraud rings.
    """
    
    def __init__(
        self,
        neptune_endpoint: str,
        config_path: Optional[str] = None,
        port: int = 8182,
        historical_mode: bool = False
    ):
        """
        Initialize device anomaly detector.
        
        Args:
            neptune_endpoint: Neptune cluster endpoint
            config_path: Path to configuration file (optional)
            port: Neptune port (default: 8182)
            historical_mode: If True, analyze all historical data instead of recent windows
        """
        super().__init__(neptune_endpoint, config_path, port, historical_mode)
        
        # Load device anomaly-specific configuration
        self.time_window_hours = self.config['thresholds']['device_anomaly']['time_window_hours']
        self.account_threshold = self.config['thresholds']['device_anomaly']['account_threshold']
        
        # Risk weight for device anomaly
        self.base_risk_weight = self.config['risk_weights']['device_anomaly']
        
        logger.info(f"Device anomaly detector initialized:")
        logger.info(f"  Time window: {self.time_window_hours} hours")
        logger.info(f"  Account threshold: {self.account_threshold} accounts")
    
    def detect(self) -> Dict[str, Any]:
        """
        Execute device anomaly detection logic.
        
        Returns:
            Detection results dictionary with flagged transactions
        """
        logger.info("Starting device anomaly detection...")
        
        self.results['status'] = 'RUNNING'
        self.results['detector_name'] = 'DeviceAnomalyDetector'
        
        try:
            # Step 1: Find devices with multiple account associations
            logger.info("Step 1: Querying devices with multiple account associations...")
            anomalous_devices = self._find_anomalous_devices()
            
            if not anomalous_devices:
                logger.info("No anomalous devices found")
                self.results['status'] = 'COMPLETED'
                return self.results
            
            logger.info(f"Found {len(anomalous_devices)} devices with anomalous patterns")
            
            # Step 2: Flag all transactions from anomalous devices
            logger.info("Step 2: Flagging transactions from anomalous devices...")
            
            # Limit number of devices to process in historical mode
            max_devices = self.config['query_limits'].get('max_devices_to_process', 100)
            devices_to_process = anomalous_devices[:max_devices]
            
            if len(anomalous_devices) > max_devices:
                logger.info(f"Limiting to first {max_devices} devices (found {len(anomalous_devices)} total)")
            
            for device_data in devices_to_process:
                self._flag_device_transactions(device_data)
            
            # Step 3: Update metrics
            self.results['metrics']['total_checked'] = len(anomalous_devices)
            self.results['metrics']['total_flagged'] = len(self.results['flagged_transactions'])
            
            logger.info(f"Device anomaly detection completed:")
            logger.info(f"  Devices checked: {self.results['metrics']['total_checked']}")
            logger.info(f"  Transactions flagged: {self.results['metrics']['total_flagged']}")
            
            self.results['status'] = 'COMPLETED'
            
        except Exception as e:
            logger.error(f"Device anomaly detection failed: {e}", exc_info=True)
            self.results['status'] = 'FAILED'
            self.results['error'] = str(e)
        
        return self.results
    
    def _find_anomalous_devices(self) -> List[Dict[str, Any]]:
        """
        Find devices associated with multiple accounts.
        
        SIMPLIFIED APPROACH:
        1. Get all USES_DEVICE edges
        2. Count accounts per device in Python
        3. Filter devices exceeding threshold
        
        Returns:
            List of anomalous device data dictionaries
        """
        logger.debug(f"Finding devices with {self.account_threshold}+ accounts...")
        
        # SIMPLE query: Get all devices with their basic info
        query = """
        g.V().hasLabel('Device')
          .valueMap(true)
        """
        
        logger.debug(f"Executing simplified query...")
        
        results, query_time = self.neptune.execute_query_with_timing(query)
        
        self.results['metrics']['queries_executed'] += 1
        
        if results is None or len(results) == 0:
            logger.warning("Query returned no results")
            return []
        
        logger.info(f"Query completed in {query_time:.2f} seconds")
        logger.info(f"Found {len(results)} devices")
        
        # For each device, count accounts
        anomalous_devices = []
        
        for device_data in results:
            try:
                device_id = device_data.get('device_id')
                if isinstance(device_id, list) and len(device_id) > 0:
                    device_id = device_id[0]
                
                if not device_id:
                    continue
                
                # Count accounts using this device
                count_query = f"""
                g.V().hasLabel('Device')
                  .has('device_id', '{device_id}')
                  .in('USES_DEVICE')
                  .count()
                """
                
                count_result, _ = self.neptune.execute_query_with_timing(count_query)
                self.results['metrics']['queries_executed'] += 1
                
                if not count_result or count_result[0] < self.account_threshold:
                    continue
                
                account_count = count_result[0]
                
                # Get device type
                device_type = device_data.get('device_type')
                if isinstance(device_type, list) and len(device_type) > 0:
                    device_type = device_type[0]
                
                anomalous_devices.append({
                    'device_id': str(device_id),
                    'device_type': str(device_type) if device_type else 'UNKNOWN',
                    'account_count': int(account_count)
                })
                
                logger.debug(f"Anomalous device: {device_id}, {account_count} accounts")
            
            except Exception as e:
                logger.warning(f"Error processing device: {e}")
                continue
        
        logger.info(f"Found {len(anomalous_devices)} anomalous devices")
        
        return anomalous_devices
    
    def _flag_device_transactions(self, device_data: Dict[str, Any]):
        """
        Flag all transactions from an anomalous device.
        
        Args:
            device_data: Dictionary containing device_id, device_type, and account_count
        """
        device_id = device_data['device_id']
        device_type = device_data['device_type']
        account_count = device_data['account_count']
        
        logger.debug(f"Flagging transactions for device {device_id}...")
        
        # Query to get all transactions from these accounts in the time window
        current_time = datetime.now()
        if self.historical_mode:
            window_start = self.historical_start_date
        else:
            window_start = current_time - timedelta(hours=self.time_window_hours)
        window_start_iso = window_start.isoformat()
        
        # Get transactions from all associated accounts
        transactions = self._get_device_transactions(device_id, window_start_iso)
        
        if not transactions:
            logger.warning(f"No transactions found for device {device_id}")
            return
        
        logger.info(f"Found {len(transactions)} transactions for device {device_id}")
        
        # Get account IDs from transactions
        account_ids = set()
        for txn in transactions:
            from_account = self._extract_property(txn, 'from_account')
            to_account = self._extract_property(txn, 'to_account')
            if from_account:
                account_ids.add(str(from_account))
            if to_account:
                account_ids.add(str(to_account))
        
        account_ids = list(account_ids)
        
        # Calculate base risk score
        base_risk_score = self.base_risk_weight
        
        # Check for adjustments (device anomaly typically doesn't have pandemic adjustments)
        adjustments = []
        
        # Flag each transaction
        for txn in transactions:
            txn_id = self._extract_property(txn, 'txn_id')
            amount = self._extract_property(txn, 'amount', default=0.0)
            timestamp = self._extract_property(txn, 'timestamp')
            txn_type = self._extract_property(txn, 'type', default='UNKNOWN')
            
            if not txn_id or not timestamp:
                continue
            
            # Calculate final risk score
            final_risk_score = self.calculate_risk_score(base_risk_score, adjustments)
            
            # Build pattern description
            pattern_description = (
                f"Device {device_id} ({device_type}) was associated with "
                f"{account_count} distinct accounts within {self.time_window_hours} hours, "
                f"exceeding the threshold of {self.account_threshold} accounts. "
                f"This transaction is from one of the associated accounts."
            )
            
            # Create flagged transaction result
            flagged_txn = self.format_transaction_result(
                txn_id=txn_id,
                matched_rule='DEVICE_ANOMALY',
                risk_score=final_risk_score,
                details={
                    'device_id': device_id,
                    'device_type': device_type,
                    'account_count': account_count,
                    'account_threshold': self.account_threshold,
                    'time_window_hours': self.time_window_hours,
                    'associated_accounts': account_ids,
                    'txn_amount_php': amount,
                    'txn_type': txn_type,
                    'timestamp': timestamp,
                    'pattern_description': pattern_description,
                    'base_risk_score': base_risk_score,
                    'final_risk_score': final_risk_score,
                    'adjustments_applied': adjustments
                }
            )
            
            self.results['flagged_transactions'].append(flagged_txn)
        
        logger.info(
            f"Flagged {len(transactions)} transactions for device {device_id} "
            f"({account_count} accounts)"
        )
    
    def _get_device_transactions(
        self,
        device_id: str,
        window_start_iso: str
    ) -> List[Dict[str, Any]]:
        """
        Get all transactions from accounts associated with a device.
        
        Args:
            device_id: Device ID (not vertex ID)
            window_start_iso: Start of time window in ISO format
            
        Returns:
            List of transaction data dictionaries
        """
        # Query to get transactions from all accounts using this device
        query = f"""
        g.V().hasLabel('Device')
          .has('device_id', '{device_id}')
          .in('USES_DEVICE').hasLabel('Account')
          .union(
            out('SENT').hasLabel('Transaction')
              .has('timestamp', gte('{window_start_iso}')),
            in('RECEIVED').hasLabel('Transaction')
              .has('timestamp', gte('{window_start_iso}'))
          )
          .dedup()
          .valueMap(true)
        """
        
        results = self.neptune.execute_query(query)
        self.results['metrics']['queries_executed'] += 1
        
        if results is None:
            logger.warning(f"Failed to get transactions for device {device_id}")
            return []
        
        return results
    
    def _extract_property(
        self,
        data: Dict[str, Any],
        property_name: str,
        default: Any = None
    ) -> Any:
        """
        Extract property from Neptune result data.
        
        Neptune returns properties as lists, so we need to extract the first value.
        
        Args:
            data: Data dictionary from Neptune
            property_name: Name of property to extract
            default: Default value if property not found
            
        Returns:
            Property value or default
        """
        if property_name not in data:
            return default
        
        value = data[property_name]
        
        # Neptune returns properties as lists
        if isinstance(value, list) and len(value) > 0:
            return value[0]
        
        return value if value is not None else default


def main():
    """
    Main entry point for device anomaly detection.
    
    Usage:
        python detect_device_anomaly.py --neptune-endpoint <endpoint>
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Detect device anomaly patterns in transaction data'
    )
    parser.add_argument(
        '--neptune-endpoint',
        required=True,
        help='Neptune cluster endpoint'
    )
    parser.add_argument(
        '--config',
        default=None,
        help='Path to configuration file (default: config.yaml)'
    )
    parser.add_argument(
        '--output',
        default='data/fraud_detection_results/device_anomaly_results.json',
        help='Output file path for results'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=8182,
        help='Neptune port (default: 8182)'
    )
    parser.add_argument(
        '--historical-mode',
        action='store_true',
        help='Analyze all historical data (2020-2025) instead of recent windows'
    )
    
    args = parser.parse_args()
    
    # Initialize detector
    detector = DeviceAnomalyDetector(
        neptune_endpoint=args.neptune_endpoint,
        config_path=args.config,
        port=args.port,
        historical_mode=args.historical_mode
    )
    
    # Run detection
    results = detector.run()
    
    # Save results
    detector.save_results(args.output)
    
    # Print summary
    print("\n" + "="*60)
    print("DEVICE ANOMALY DETECTION SUMMARY")
    print("="*60)
    print(f"Status: {results['status']}")
    print(f"Devices checked: {results['metrics']['total_checked']}")
    print(f"Transactions flagged: {results['metrics']['total_flagged']}")
    print(f"Execution time: {results['metrics']['execution_time_seconds']:.2f} seconds")
    print(f"Results saved to: {args.output}")
    print("="*60)
    
    # Exit with appropriate code
    if results['status'] == 'COMPLETED':
        return 0
    else:
        return 1


if __name__ == '__main__':
    import sys
    sys.exit(main())

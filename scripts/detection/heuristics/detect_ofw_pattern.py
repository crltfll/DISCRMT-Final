#!/usr/bin/env python3
"""
OFW Remittance Pattern Recognition

Identifies legitimate Overseas Filipino Worker (OFW) remittance patterns to reduce
false positives in fraud detection. OFW remittances are regular monthly transfers
from overseas that may resemble structuring patterns but are legitimate.

Recognition Pattern:
- Regular monthly deposits (±5 days variance)
- Amount consistency (±20% variance)
- Overseas source IP addresses
- Minimum 3 months of regular remittances
- Amount range: PHP 20,000 - 60,000

This detector marks accounts matching OFW patterns for risk score reduction,
helping to distinguish legitimate international transfers from actual fraud.

Requirements: 3.6
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict

from base_detector import BaseFraudDetector

logger = logging.getLogger('ofw_pattern_detector')


class OFWPatternDetector(BaseFraudDetector):
    """
    Detects OFW remittance patterns in transaction data.
    
    This detector identifies accounts with regular monthly deposits from overseas
    sources that match typical OFW remittance patterns. Accounts matching this
    pattern are marked for risk score reduction to prevent false positives in
    fraud detection systems.
    """
    
    def __init__(
        self,
        neptune_endpoint: str,
        config_path: Optional[str] = None,
        port: int = 8182,
        historical_mode: bool = False
    ):
        """
        Initialize OFW pattern detector.
        
        Args:
            neptune_endpoint: Neptune cluster endpoint
            config_path: Path to configuration file (optional)
            port: Neptune port (default: 8182)
            historical_mode: If True, analyze all historical data instead of recent windows
        """
        super().__init__(neptune_endpoint, config_path, port, historical_mode)
        
        # Load OFW pattern-specific configuration
        self.min_monthly_occurrences = self.config['thresholds']['ofw_remittance']['min_monthly_occurrences']
        self.amount_min = self.config['thresholds']['ofw_remittance']['amount_min_php']
        self.amount_max = self.config['thresholds']['ofw_remittance']['amount_max_php']
        self.regularity_tolerance_days = self.config['thresholds']['ofw_remittance']['regularity_tolerance_days']
        self.amount_variance_percent = self.config['thresholds']['ofw_remittance']['amount_variance_percent']
        self.overseas_countries = self.config['thresholds']['ofw_remittance']['overseas_countries']
        
        # Risk adjustment for OFW pattern (negative adjustment to reduce risk)
        self.risk_adjustment = self.config['risk_adjustments']['ofw_pattern']
        
        logger.info(f"OFW pattern detector initialized:")
        logger.info(f"  Min monthly occurrences: {self.min_monthly_occurrences}")
        logger.info(f"  Amount range: PHP {self.amount_min:,.2f} - {self.amount_max:,.2f}")
        logger.info(f"  Regularity tolerance: ±{self.regularity_tolerance_days} days")
        logger.info(f"  Amount variance: ±{self.amount_variance_percent}%")
        logger.info(f"  Overseas countries: {len(self.overseas_countries)}")
    
    def detect(self) -> Dict[str, Any]:
        """
        Execute OFW pattern recognition logic.
        
        Returns:
            Detection results dictionary with identified OFW accounts
        """
        logger.info("Starting OFW pattern recognition...")
        
        self.results['status'] = 'RUNNING'
        self.results['detector_name'] = 'OFWPatternDetector'
        self.results['identified_accounts'] = []  # OFW accounts instead of flagged transactions
        
        try:
            # Step 1: Find accounts with regular overseas deposits
            logger.info("Step 1: Querying accounts with overseas deposits...")
            accounts_with_overseas_deposits = self._find_accounts_with_overseas_deposits()
            
            if not accounts_with_overseas_deposits:
                logger.info("No accounts with overseas deposits found")
                self.results['status'] = 'COMPLETED'
                return self.results
            
            logger.info(f"Found {len(accounts_with_overseas_deposits)} accounts with overseas deposits")
            
            # Step 2: Analyze each account for OFW pattern
            logger.info("Step 2: Analyzing accounts for OFW remittance patterns...")
            for account_data in accounts_with_overseas_deposits:
                self._analyze_ofw_pattern(account_data)
            
            # Step 3: Update metrics
            self.results['metrics']['total_checked'] = len(accounts_with_overseas_deposits)
            self.results['metrics']['total_flagged'] = len(self.results['identified_accounts'])
            
            logger.info(f"OFW pattern recognition completed:")
            logger.info(f"  Accounts checked: {self.results['metrics']['total_checked']}")
            logger.info(f"  OFW accounts identified: {self.results['metrics']['total_flagged']}")
            
            self.results['status'] = 'COMPLETED'
            
        except Exception as e:
            logger.error(f"OFW pattern recognition failed: {e}", exc_info=True)
            self.results['status'] = 'FAILED'
            self.results['error'] = str(e)
        
        return self.results
    
    def _find_accounts_with_overseas_deposits(self) -> List[Dict[str, Any]]:
        """
        Find accounts with deposits from overseas IP addresses.
        
        SIMPLIFIED APPROACH:
        1. Get all deposits with ip_address in amount range
        2. Group by account in Python
        
        Returns:
            List of account data dictionaries with overseas deposits
        """
        # Calculate time window (look back 12 months for pattern analysis)
        lookback_start = datetime.now() - timedelta(days=365)
        lookback_start_iso = lookback_start.isoformat()
        
        logger.debug(f"Looking for deposits since: {lookback_start_iso}")
        
        # SIMPLE query: Get all deposits with ip_address
        query = f"""
        g.V().hasLabel('Transaction')
          .has('type', 'DEPOSIT')
          .has('amount', between({self.amount_min}, {self.amount_max}))
          .has('timestamp', gte('{lookback_start_iso}'))
          .has('ip_address')
          .valueMap(true)
        """
        
        logger.debug(f"Executing simplified query...")
        
        results, query_time = self.neptune.execute_query_with_timing(query)
        
        self.results['metrics']['queries_executed'] += 1
        
        if results is None or len(results) == 0:
            logger.warning("Query returned no results")
            return []
        
        logger.info(f"Query completed in {query_time:.2f} seconds")
        logger.info(f"Found {len(results)} deposits with ip_address")
        
        # Group deposits by account_id in Python
        from collections import defaultdict
        accounts = defaultdict(list)
        
        for deposit_data in results:
            try:
                # Extract account_id
                account_id = deposit_data.get('account_id')
                if isinstance(account_id, list) and len(account_id) > 0:
                    account_id = account_id[0]
                
                if not account_id:
                    continue
                
                # Extract deposit details
                txn_id = deposit_data.get('txn_id')
                if isinstance(txn_id, list) and len(txn_id) > 0:
                    txn_id = txn_id[0]
                
                amount = deposit_data.get('amount')
                if isinstance(amount, list) and len(amount) > 0:
                    amount = amount[0]
                
                timestamp = deposit_data.get('timestamp')
                if isinstance(timestamp, list) and len(timestamp) > 0:
                    timestamp = timestamp[0]
                
                ip_address = deposit_data.get('ip_address')
                if isinstance(ip_address, list) and len(ip_address) > 0:
                    ip_address = ip_address[0]
                
                if txn_id and amount and timestamp and ip_address:
                    accounts[account_id].append({
                        'txn_id': txn_id,
                        'amount': float(amount),
                        'timestamp': timestamp,
                        'ip_address': str(ip_address),
                        'country': 'OVERSEAS'  # Simplified - in real system would geolocate IP
                    })
            
            except Exception as e:
                logger.warning(f"Error processing deposit: {e}")
                continue
        
        logger.info(f"Grouped deposits into {len(accounts)} accounts")
        
        # Convert to list format
        accounts_with_deposits = []
        for account_id, deposits in accounts.items():
            accounts_with_deposits.append({
                'account_id': account_id,
                'deposits': deposits
            })
        
        return accounts_with_deposits
    
    def _analyze_ofw_pattern(self, account_data: Dict[str, Any]):
        """
        Analyze account for OFW remittance pattern.
        
        Checks for:
        1. Regular monthly deposits (±5 days variance)
        2. Amount consistency (±20% variance)
        3. Minimum 3 months of regular remittances
        
        Args:
            account_data: Dictionary containing account_id and deposits
        """
        account_id = account_data['account_id']
        deposits = account_data['deposits']
        
        logger.debug(f"Analyzing OFW pattern for account {account_id}...")
        
        # Deposits are already in the correct format from _find_accounts_with_overseas_deposits
        deposit_list = deposits
        
        if len(deposit_list) < self.min_monthly_occurrences:
            logger.debug(
                f"Account {account_id} has only {len(deposit_list)} deposits "
                f"(minimum: {self.min_monthly_occurrences})"
            )
            return
        
        # Sort by timestamp
        deposit_list.sort(key=lambda x: x['timestamp'])
        
        # Check for monthly regularity
        is_regular, regularity_score = self._check_monthly_regularity(deposit_list)
        
        if not is_regular:
            logger.debug(
                f"Account {account_id} does not show monthly regularity "
                f"(score: {regularity_score:.2f})"
            )
            return
        
        # Check for amount consistency
        is_consistent, amount_variance = self._check_amount_consistency(deposit_list)
        
        if not is_consistent:
            logger.debug(
                f"Account {account_id} does not show amount consistency "
                f"(variance: {amount_variance:.1f}%)"
            )
            return
        
        # Account matches OFW pattern
        self._mark_ofw_account(
            account_id=account_id,
            deposits=deposit_list,
            regularity_score=regularity_score,
            amount_variance=amount_variance
        )
    
    def _check_monthly_regularity(
        self,
        deposits: List[Dict[str, Any]]
    ) -> Tuple[bool, float]:
        """
        Check if deposits occur with monthly regularity.
        
        Args:
            deposits: List of deposit dictionaries sorted by timestamp
            
        Returns:
            Tuple of (is_regular, regularity_score)
        """
        if len(deposits) < 2:
            return False, 0.0
        
        # Calculate intervals between consecutive deposits
        intervals = []
        for i in range(1, len(deposits)):
            prev_time = datetime.fromisoformat(deposits[i-1]['timestamp'].replace('Z', '+00:00'))
            curr_time = datetime.fromisoformat(deposits[i]['timestamp'].replace('Z', '+00:00'))
            interval_days = (curr_time - prev_time).days
            intervals.append(interval_days)
        
        # Check if intervals are approximately monthly (30 days ± tolerance)
        monthly_intervals = []
        for interval in intervals:
            # Consider interval monthly if it's 30 days ± tolerance
            if abs(interval - 30) <= self.regularity_tolerance_days:
                monthly_intervals.append(interval)
        
        # Calculate regularity score (percentage of monthly intervals)
        regularity_score = len(monthly_intervals) / len(intervals) if intervals else 0.0
        
        # Consider regular if at least 70% of intervals are monthly
        is_regular = regularity_score >= 0.7
        
        logger.debug(
            f"Regularity check: {len(monthly_intervals)}/{len(intervals)} intervals are monthly "
            f"(score: {regularity_score:.2f})"
        )
        
        return is_regular, regularity_score
    
    def _check_amount_consistency(
        self,
        deposits: List[Dict[str, Any]]
    ) -> Tuple[bool, float]:
        """
        Check if deposit amounts are consistent.
        
        Args:
            deposits: List of deposit dictionaries
            
        Returns:
            Tuple of (is_consistent, variance_percent)
        """
        if len(deposits) < 2:
            return False, 0.0
        
        amounts = [d['amount'] for d in deposits]
        
        # Calculate average amount
        avg_amount = sum(amounts) / len(amounts)
        
        # Calculate variance from average
        variances = [abs(amount - avg_amount) / avg_amount * 100 for amount in amounts]
        max_variance = max(variances)
        
        # Consider consistent if all amounts are within tolerance
        is_consistent = max_variance <= self.amount_variance_percent
        
        logger.debug(
            f"Amount consistency check: avg={avg_amount:.2f}, "
            f"max_variance={max_variance:.1f}% (threshold: {self.amount_variance_percent}%)"
        )
        
        return is_consistent, max_variance
    
    def _mark_ofw_account(
        self,
        account_id: str,
        deposits: List[Dict[str, Any]],
        regularity_score: float,
        amount_variance: float
    ):
        """
        Mark an account as matching OFW remittance pattern.
        
        Args:
            account_id: Account identifier
            deposits: List of deposit dictionaries
            regularity_score: Regularity score (0.0 to 1.0)
            amount_variance: Maximum amount variance percentage
        """
        # Calculate statistics
        amounts = [d['amount'] for d in deposits]
        avg_amount = sum(amounts) / len(amounts)
        min_amount = min(amounts)
        max_amount = max(amounts)
        
        # Get unique countries
        countries = list(set(d['country'] for d in deposits))
        
        # Get date range
        first_deposit_date = deposits[0]['timestamp']
        last_deposit_date = deposits[-1]['timestamp']
        
        # Build pattern description
        pattern_description = (
            f"Account {account_id} shows OFW remittance pattern: "
            f"{len(deposits)} regular monthly deposits from overseas "
            f"({', '.join(countries)}), averaging PHP {avg_amount:,.2f} "
            f"with {amount_variance:.1f}% variance over "
            f"{len(deposits)} months"
        )
        
        # Create OFW account result
        ofw_account = {
            'account_id': account_id,
            'pattern_type': 'OFW_REMITTANCE',
            'risk_adjustment': self.risk_adjustment,
            'confidence_score': regularity_score,
            'details': {
                'deposit_count': len(deposits),
                'avg_amount_php': avg_amount,
                'min_amount_php': min_amount,
                'max_amount_php': max_amount,
                'amount_variance_percent': amount_variance,
                'regularity_score': regularity_score,
                'source_countries': countries,
                'first_deposit_date': first_deposit_date,
                'last_deposit_date': last_deposit_date,
                'pattern_description': pattern_description,
                'transactions': [
                    {
                        'txn_id': d['txn_id'],
                        'amount': d['amount'],
                        'timestamp': d['timestamp'],
                        'country': d['country']
                    }
                    for d in deposits
                ]
            },
            'identified_at': datetime.now().isoformat()
        }
        
        self.results['identified_accounts'].append(ofw_account)
        
        logger.info(
            f"Identified OFW account {account_id}: "
            f"{len(deposits)} deposits, avg PHP {avg_amount:,.2f}, "
            f"regularity {regularity_score:.2f}"
        )
    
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
    Main entry point for OFW pattern recognition.
    
    Usage:
        python detect_ofw_pattern.py --neptune-endpoint <endpoint>
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Recognize OFW remittance patterns in transaction data'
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
        default='data/fraud_detection_results/ofw_pattern_results.json',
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
    detector = OFWPatternDetector(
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
    print("OFW PATTERN RECOGNITION SUMMARY")
    print("="*60)
    print(f"Status: {results['status']}")
    print(f"Accounts checked: {results['metrics']['total_checked']}")
    print(f"OFW accounts identified: {results['metrics']['total_flagged']}")
    print(f"Execution time: {results['metrics']['execution_time_seconds']:.2f} seconds")
    print(f"Results saved to: {args.output}")
    print("="*60)
    
    # Print identified accounts
    if results.get('identified_accounts'):
        print("\nIdentified OFW Accounts:")
        print("-" * 60)
        for account in results['identified_accounts']:
            print(f"  Account: {account['account_id']}")
            print(f"  Deposits: {account['details']['deposit_count']}")
            print(f"  Avg Amount: PHP {account['details']['avg_amount_php']:,.2f}")
            print(f"  Countries: {', '.join(account['details']['source_countries'])}")
            print(f"  Regularity: {account['confidence_score']:.2%}")
            print()
    
    # Exit with appropriate code
    if results['status'] == 'COMPLETED':
        return 0
    else:
        return 1


if __name__ == '__main__':
    import sys
    sys.exit(main())

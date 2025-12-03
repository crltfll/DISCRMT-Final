#!/usr/bin/env python3
"""
Structuring Detection Rule

Identifies accounts splitting large transactions into multiple sub-threshold amounts
to avoid detection. This is a common money laundering technique where criminals
break up large sums into smaller transactions that fall below reporting thresholds.

Detection Pattern:
- Multiple transactions from same account within 7-day rolling window
- Each transaction below threshold (e.g., PHP 500,000)
- Sum of transactions exceeds threshold
- Minimum number of transactions to avoid false positives

Requirements: 3.2
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional

from base_detector import BaseFraudDetector

logger = logging.getLogger('structuring_detector')


class StructuringDetector(BaseFraudDetector):
    """
    Detects structuring patterns in transaction data.
    
    Structuring (also known as "smurfing") involves breaking up large transactions
    into smaller amounts to avoid detection thresholds. This detector identifies
    accounts with multiple sub-threshold transactions that sum to exceed the threshold
    within a specified time window.
    """
    
    def __init__(
        self,
        neptune_endpoint: str,
        config_path: Optional[str] = None,
        port: int = 8182,
        historical_mode: bool = False
    ):
        """
        Initialize structuring detector.
        
        Args:
            neptune_endpoint: Neptune cluster endpoint
            config_path: Path to configuration file (optional)
            port: Neptune port (default: 8182)
            historical_mode: If True, analyze all historical data instead of recent windows
        """
        super().__init__(neptune_endpoint, config_path, port, historical_mode)
        
        # Load structuring-specific configuration
        self.time_window_days = self.config['thresholds']['structuring']['time_window_days']
        self.amount_threshold = self.config['thresholds']['structuring']['amount_threshold_php']
        self.transaction_threshold = self.config['thresholds']['structuring']['transaction_threshold']
        self.min_transaction_count = self.config['thresholds']['structuring'].get('min_transaction_count', 3)
        
        # Risk weight for structuring
        self.base_risk_weight = self.config['risk_weights']['structuring']
        
        logger.info(f"Structuring detector initialized:")
        logger.info(f"  Time window: {self.time_window_days} days")
        logger.info(f"  Amount threshold: PHP {self.amount_threshold:,.2f}")
        logger.info(f"  Transaction threshold: PHP {self.transaction_threshold:,.2f}")
        logger.info(f"  Min transaction count: {self.min_transaction_count}")
    
    def detect(self) -> Dict[str, Any]:
        """
        Execute structuring detection logic.
        
        Returns:
            Detection results dictionary with flagged transactions
        """
        logger.info("Starting structuring detection...")
        
        self.results['status'] = 'RUNNING'
        self.results['detector_name'] = 'StructuringDetector'
        
        try:
            # Step 1: Find accounts with multiple sub-threshold transactions
            logger.info("Step 1: Querying accounts with multiple transactions in time window...")
            suspicious_accounts = self._find_suspicious_accounts()
            
            if not suspicious_accounts:
                logger.info("No suspicious accounts found")
                self.results['status'] = 'COMPLETED'
                return self.results
            
            logger.info(f"Found {len(suspicious_accounts)} accounts with potential structuring patterns")
            
            # Step 2: Analyze each suspicious account
            logger.info("Step 2: Analyzing transaction patterns...")
            for account_data in suspicious_accounts:
                self._analyze_account_transactions(account_data)
            
            # Step 3: Update metrics
            self.results['metrics']['total_checked'] = len(suspicious_accounts)
            self.results['metrics']['total_flagged'] = len(self.results['flagged_transactions'])
            
            logger.info(f"Structuring detection completed:")
            logger.info(f"  Accounts checked: {self.results['metrics']['total_checked']}")
            logger.info(f"  Transactions flagged: {self.results['metrics']['total_flagged']}")
            
            self.results['status'] = 'COMPLETED'
            
        except Exception as e:
            logger.error(f"Structuring detection failed: {e}", exc_info=True)
            self.results['status'] = 'FAILED'
            self.results['error'] = str(e)
        
        return self.results
    
    def _find_suspicious_accounts(self) -> List[Dict[str, Any]]:
        """
        Find accounts with multiple sub-threshold transactions in time window.
        
        SIMPLIFIED APPROACH:
        1. Get all transactions in time window below threshold
        2. Group by account in Python
        3. Filter accounts where sum >= threshold and count >= min
        
        Returns:
            List of suspicious account data dictionaries
        """
        # Calculate time window
        window_start = self.get_time_window_start(self.time_window_days)
        window_start_iso = window_start.isoformat()
        
        logger.debug(f"Time window: {window_start_iso} to now")
        
        # SIMPLE query: Get all sub-threshold transactions in time window
        query = f"""
        g.V().hasLabel('Transaction')
          .has('timestamp', gte('{window_start_iso}'))
          .has('amount', lt({self.transaction_threshold}))
          .valueMap(true)
        """
        
        logger.debug(f"Executing simplified query...")
        
        results, query_time = self.neptune.execute_query_with_timing(query)
        
        self.results['metrics']['queries_executed'] += 1
        
        if results is None or len(results) == 0:
            logger.warning("Query returned no results")
            return []
        
        logger.info(f"Query completed in {query_time:.2f} seconds")
        logger.info(f"Found {len(results)} sub-threshold transactions")
        
        # Group transactions by account_id in Python
        from collections import defaultdict
        accounts = defaultdict(list)
        
        for txn_data in results:
            try:
                # Extract account_id
                account_id = txn_data.get('account_id')
                if isinstance(account_id, list) and len(account_id) > 0:
                    account_id = account_id[0]
                
                if not account_id:
                    continue
                
                # Extract transaction details
                txn_id = txn_data.get('txn_id')
                if isinstance(txn_id, list) and len(txn_id) > 0:
                    txn_id = txn_id[0]
                
                amount = txn_data.get('amount')
                if isinstance(amount, list) and len(amount) > 0:
                    amount = amount[0]
                
                timestamp = txn_data.get('timestamp')
                if isinstance(timestamp, list) and len(timestamp) > 0:
                    timestamp = timestamp[0]
                
                if txn_id and amount and timestamp:
                    accounts[account_id].append({
                        'txn_id': txn_id,
                        'amount': float(amount),
                        'timestamp': timestamp,
                        'raw_data': txn_data
                    })
            
            except Exception as e:
                logger.warning(f"Error processing transaction: {e}")
                continue
        
        logger.info(f"Grouped transactions into {len(accounts)} accounts")
        
        # Filter accounts that match structuring pattern
        suspicious_accounts = []
        
        for account_id, transactions in accounts.items():
            # Check if account has enough transactions
            if len(transactions) < self.min_transaction_count:
                continue
            
            # Calculate total amount
            total_amount = sum(t['amount'] for t in transactions)
            
            # Check if total exceeds threshold
            if total_amount >= self.amount_threshold:
                suspicious_accounts.append({
                    'account_id': account_id,
                    'transactions': transactions,
                    'total_amount': total_amount,
                    'transaction_count': len(transactions)
                })
                
                logger.debug(
                    f"Suspicious account: {account_id}, "
                    f"{len(transactions)} txns, "
                    f"PHP {total_amount:,.2f}"
                )
        
        logger.info(f"Found {len(suspicious_accounts)} accounts with structuring patterns")
        
        return suspicious_accounts
    
    def _analyze_account_transactions(self, account_data: Dict[str, Any]):
        """
        Analyze transactions for a suspicious account and flag if structuring detected.
        
        Args:
            account_data: Dictionary containing account_id, transactions, and totals
        """
        account_id = account_data['account_id']
        transactions = account_data['transactions']
        total_amount = account_data['total_amount']
        transaction_count = account_data['transaction_count']
        
        logger.debug(f"Analyzing account {account_id}...")
        
        # Transactions are already in the correct format from _find_suspicious_accounts
        txn_details = transactions
        
        if not txn_details:
            logger.warning(f"No valid transaction details for account {account_id}")
            return
        
        # Sort by timestamp
        txn_details.sort(key=lambda x: x['timestamp'])
        
        # Calculate time span
        first_txn_time = datetime.fromisoformat(txn_details[0]['timestamp'].replace('Z', '+00:00'))
        last_txn_time = datetime.fromisoformat(txn_details[-1]['timestamp'].replace('Z', '+00:00'))
        time_span_days = (last_txn_time - first_txn_time).days
        
        # Calculate base risk score
        base_risk_score = self.base_risk_weight
        
        # Check for pandemic period adjustment
        adjustments = []
        pandemic_adjustment_applied = False
        
        # Check if any transaction falls within pandemic period
        for txn in txn_details:
            if self.is_pandemic_period(txn['timestamp']):
                adjustments.append('pandemic_period')
                pandemic_adjustment_applied = True
                logger.debug(
                    f"Pandemic period adjustment applied for transaction {txn['txn_id']} "
                    f"at {txn['timestamp']}"
                )
                break
        
        # Calculate final risk score with adjustments
        final_risk_score = self.calculate_risk_score(base_risk_score, adjustments)
        
        # Log adjustment rationale
        if pandemic_adjustment_applied:
            sensitivity_reduction = self.config['pandemic_period'].get('sensitivity_reduction', 0.3)
            logger.info(
                f"Pandemic-era adjustment applied to account {account_id}: "
                f"Risk score reduced by {sensitivity_reduction * 100:.0f}% "
                f"(from {base_risk_score:.2f} to {final_risk_score:.2f}). "
                f"Rationale: Transactions occurred during COVID-19 pandemic period "
                f"({self.config['pandemic_period']['start_date']} to "
                f"{self.config['pandemic_period']['end_date']}), when increased "
                f"international transfers and irregular patterns were common due to "
                f"economic disruption, OFW remittances, and government aid programs."
            )
        
        # Flag each transaction in the pattern
        for txn in txn_details:
            # Build pattern description
            pattern_description = (
                f"Account {account_id} made {transaction_count} transactions "
                f"totaling PHP {total_amount:,.2f} over {time_span_days} days, "
                f"with each transaction below PHP {self.transaction_threshold:,.2f}"
            )
            
            # Add pandemic adjustment note if applicable
            adjustment_note = None
            if pandemic_adjustment_applied:
                adjustment_note = (
                    f"Pandemic-era adjustment applied: Risk score reduced by 30% "
                    f"due to transactions occurring during COVID-19 pandemic period. "
                    f"Increased international transfers and irregular patterns were "
                    f"common during this time due to economic disruption."
                )
            
            flagged_txn = self.format_transaction_result(
                txn_id=txn['txn_id'],
                matched_rule='STRUCTURING',
                risk_score=final_risk_score,
                details={
                    'account_id': account_id,
                    'total_amount_php': total_amount,
                    'transaction_count': transaction_count,
                    'time_span_days': time_span_days,
                    'time_window_days': self.time_window_days,
                    'individual_amount_php': txn['amount'],
                    'timestamp': txn['timestamp'],
                    'pattern_description': pattern_description,
                    'pandemic_adjustment_applied': pandemic_adjustment_applied,
                    'adjustment_note': adjustment_note,
                    'base_risk_score': base_risk_score,
                    'final_risk_score': final_risk_score,
                    'adjustments_applied': adjustments
                }
            )
            
            self.results['flagged_transactions'].append(flagged_txn)
        
        logger.info(
            f"Flagged {len(txn_details)} transactions for account {account_id} "
            f"(total: PHP {total_amount:,.2f})"
        )
    
    def _extract_amount(self, txn: Dict[str, Any]) -> float:
        """
        Extract amount from transaction data.
        
        Args:
            txn: Transaction data dictionary
            
        Returns:
            Transaction amount as float
        """
        return self._extract_property(txn, 'amount', default=0.0)
    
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
    Main entry point for structuring detection.
    
    Usage:
        python detect_structuring.py --neptune-endpoint <endpoint>
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Detect structuring patterns in transaction data'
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
        default='data/fraud_detection_results/structuring_results.json',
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
    detector = StructuringDetector(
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
    print("STRUCTURING DETECTION SUMMARY")
    print("="*60)
    print(f"Status: {results['status']}")
    print(f"Accounts checked: {results['metrics']['total_checked']}")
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

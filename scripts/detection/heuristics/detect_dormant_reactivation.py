#!/usr/bin/env python3
"""
Dormant Account Reactivation Detection Rule

Identifies accounts that have been inactive for an extended period (90+ days)
and then suddenly receive large deposits. This pattern can indicate:
- Account takeover fraud
- Money laundering using dormant accounts
- Suspicious reactivation for illicit purposes

Detection Pattern:
- Account has zero transactions for 90+ days (dormancy period)
- Account receives deposit exceeding 3x historical average
- Deposit amount exceeds minimum threshold (PHP 100,000)

Requirements: 3.3
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional

from base_detector import BaseFraudDetector

logger = logging.getLogger('dormant_reactivation_detector')


class DormantReactivationDetector(BaseFraudDetector):
    """
    Detects dormant account reactivation patterns in transaction data.
    
    This detector identifies accounts that have been inactive for an extended
    period and then suddenly receive large deposits. Such patterns can indicate
    account takeover, money laundering, or other fraudulent activities.
    """
    
    def __init__(
        self,
        neptune_endpoint: str,
        config_path: Optional[str] = None,
        port: int = 8182,
        historical_mode: bool = False
    ):
        """
        Initialize dormant reactivation detector.
        
        Args:
            neptune_endpoint: Neptune cluster endpoint
            config_path: Path to configuration file (optional)
            port: Neptune port (default: 8182)
            historical_mode: If True, analyze all historical data instead of recent windows
        """
        super().__init__(neptune_endpoint, config_path, port, historical_mode)
        
        # Load dormant reactivation-specific configuration
        self.dormancy_days = self.config['thresholds']['dormant_reactivation']['dormancy_days']
        self.amount_multiplier = self.config['thresholds']['dormant_reactivation']['amount_multiplier']
        self.min_amount = self.config['thresholds']['dormant_reactivation']['min_amount_php']
        
        # Risk weight for dormant reactivation
        self.base_risk_weight = self.config['risk_weights']['dormant_reactivation']
        
        logger.info(f"Dormant reactivation detector initialized:")
        logger.info(f"  Dormancy period: {self.dormancy_days} days")
        logger.info(f"  Amount multiplier: {self.amount_multiplier}x historical average")
        logger.info(f"  Minimum amount: PHP {self.min_amount:,.2f}")

    def detect(self) -> Dict[str, Any]:
        """
        Execute dormant reactivation detection logic.
        
        Returns:
            Detection results dictionary with flagged transactions
        """
        logger.info("Starting dormant reactivation detection...")
        
        self.results['status'] = 'RUNNING'
        self.results['detector_name'] = 'DormantReactivationDetector'
        
        try:
            # Step 1: Find accounts with recent large deposits
            logger.info("Step 1: Querying accounts with recent large deposits...")
            accounts_with_large_deposits = self._find_accounts_with_large_deposits()
            
            if not accounts_with_large_deposits:
                logger.info("No accounts with large deposits found")
                self.results['status'] = 'COMPLETED'
                return self.results
            
            logger.info(f"Found {len(accounts_with_large_deposits)} accounts with large deposits")
            
            # Step 2: Check each account for dormancy pattern
            logger.info("Step 2: Checking accounts for dormancy patterns...")
            for account_data in accounts_with_large_deposits:
                self._check_dormancy_pattern(account_data)
            
            # Step 3: Update metrics
            self.results['metrics']['total_checked'] = len(accounts_with_large_deposits)
            self.results['metrics']['total_flagged'] = len(self.results['flagged_transactions'])
            
            logger.info(f"Dormant reactivation detection completed:")
            logger.info(f"  Accounts checked: {self.results['metrics']['total_checked']}")
            logger.info(f"  Transactions flagged: {self.results['metrics']['total_flagged']}")
            
            self.results['status'] = 'COMPLETED'
            
        except Exception as e:
            logger.error(f"Dormant reactivation detection failed: {e}", exc_info=True)
            self.results['status'] = 'FAILED'
            self.results['error'] = str(e)
        
        return self.results

    def _find_accounts_with_large_deposits(self) -> List[Dict[str, Any]]:
        """
        Find accounts with recent large deposits (above minimum threshold).
        
        SIMPLIFIED APPROACH:
        1. Get all large deposits in recent window
        2. Group by account in Python
        
        Returns:
            List of account data dictionaries with recent deposits
        """
        # Calculate time window for "recent" deposits
        recent_window_start = self.get_time_window_start(30)
        recent_window_start_iso = recent_window_start.isoformat()
        
        logger.debug(f"Looking for deposits since: {recent_window_start_iso}")
        
        # SIMPLE query: Get all large deposits
        query = f"""
        g.V().hasLabel('Transaction')
          .has('type', 'DEPOSIT')
          .has('timestamp', gte('{recent_window_start_iso}'))
          .has('amount', gte({self.min_amount}))
          .valueMap(true)
        """
        
        logger.debug(f"Executing simplified query...")
        
        results, query_time = self.neptune.execute_query_with_timing(query)
        
        self.results['metrics']['queries_executed'] += 1
        
        if results is None or len(results) == 0:
            logger.warning("Query returned no results")
            return []
        
        logger.info(f"Query completed in {query_time:.2f} seconds")
        logger.info(f"Found {len(results)} large deposits")
        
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
                
                if txn_id and amount and timestamp:
                    accounts[account_id].append({
                        'txn_id': txn_id,
                        'amount': float(amount),
                        'timestamp': timestamp,
                        'raw_data': deposit_data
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

    def _check_dormancy_pattern(self, account_data: Dict[str, Any]):
        """
        Check if an account exhibits dormant reactivation pattern.
        
        SIMPLIFIED APPROACH:
        1. Get all transactions for this account
        2. Check if there's a 90+ day gap before the large deposit
        3. Check if deposit is > 2x historical average
        
        Args:
            account_data: Dictionary containing account_id and deposits
        """
        account_id = account_data['account_id']
        deposits = account_data['deposits']
        
        logger.debug(f"Checking dormancy pattern for account {account_id}...")
        
        # Get all transactions for this account
        query = f"""
        g.V().hasLabel('Transaction')
          .has('account_id', '{account_id}')
          .valueMap('txn_id', 'timestamp', 'amount', 'type')
        """
        
        all_txns, _ = self.neptune.execute_query_with_timing(query)
        self.results['metrics']['queries_executed'] += 1
        
        if not all_txns:
            logger.debug(f"No transaction history for account {account_id}")
            return
        
        # Parse transactions
        transactions = []
        for txn_data in all_txns:
            try:
                txn_id = txn_data.get('txn_id', [None])[0]
                timestamp = txn_data.get('timestamp', [None])[0]
                amount = txn_data.get('amount', [0])[0]
                txn_type = txn_data.get('type', [None])[0]
                
                if txn_id and timestamp:
                    transactions.append({
                        'txn_id': txn_id,
                        'timestamp': timestamp,
                        'amount': float(amount),
                        'type': txn_type
                    })
            except:
                continue
        
        # Sort by timestamp
        transactions.sort(key=lambda x: x['timestamp'])
        
        # Process each large deposit
        for deposit in deposits:
            deposit_txn_id = deposit['txn_id']
            deposit_amount = deposit['amount']
            deposit_timestamp = deposit['timestamp']
            
            # Find transactions before this deposit
            prior_txns = [t for t in transactions if t['timestamp'] < deposit_timestamp]
            
            if not prior_txns:
                continue
            
            # Check dormancy: gap between last transaction and this deposit
            last_txn = prior_txns[-1]
            last_txn_time = datetime.fromisoformat(last_txn['timestamp'].replace('Z', '+00:00'))
            deposit_time = datetime.fromisoformat(deposit_timestamp.replace('Z', '+00:00'))
            dormancy_days = (deposit_time - last_txn_time).days
            
            if dormancy_days < self.dormancy_days:
                logger.debug(f"Account {account_id} only dormant for {dormancy_days} days")
                continue
            
            # Calculate historical average
            historical_amounts = [t['amount'] for t in prior_txns if t['type'] == 'DEPOSIT']
            if not historical_amounts:
                historical_avg = 0
            else:
                historical_avg = sum(historical_amounts) / len(historical_amounts)
            
            # Check if deposit exceeds threshold
            if historical_avg > 0:
                multiplier = deposit_amount / historical_avg
                
                if multiplier < self.amount_multiplier:
                    logger.debug(
                        f"Deposit {deposit_txn_id} is only {multiplier:.1f}x "
                        f"historical average (threshold: {self.amount_multiplier}x)"
                    )
                    continue
            else:
                # No historical average - flag if amount is significant
                multiplier = None
                logger.debug(
                    f"No historical average for account {account_id}, "
                    f"flagging based on amount alone"
                )
            
            # Flag this transaction
            self._flag_dormant_reactivation(
                account_id=account_id,
                deposit_txn_id=deposit_txn_id,
                deposit_amount=deposit_amount,
                deposit_timestamp=deposit_timestamp,
                dormancy_days=dormancy_days,
                historical_avg=historical_avg,
                multiplier=multiplier
            )

    def _check_dormancy_before_deposit(
        self,
        vertex_id: str,
        deposit_timestamp: str
    ) -> tuple[bool, int]:
        """
        Check if account was dormant before the deposit.
        
        Args:
            vertex_id: Neptune vertex ID for the account
            deposit_timestamp: Timestamp of the deposit
            
        Returns:
            Tuple of (is_dormant, dormancy_days)
        """
        # Calculate dormancy window
        deposit_time = datetime.fromisoformat(deposit_timestamp.replace('Z', '+00:00'))
        dormancy_start = deposit_time - timedelta(days=self.dormancy_days)
        dormancy_start_iso = dormancy_start.isoformat()
        
        # Query to check for any transactions in dormancy window
        query = f"""
        g.V('{vertex_id}')
          .union(
            out('SENT').hasLabel('Transaction')
              .has('timestamp', between('{dormancy_start_iso}', '{deposit_timestamp}')),
            in('RECEIVED').hasLabel('Transaction')
              .has('timestamp', between('{dormancy_start_iso}', '{deposit_timestamp}'))
          )
          .count()
        """
        
        results = self.neptune.execute_query(query)
        self.results['metrics']['queries_executed'] += 1
        
        if results is None:
            logger.warning(f"Failed to check dormancy for vertex {vertex_id}")
            return False, 0
        
        transaction_count = results[0] if results else 0
        
        # Account is dormant if there were no transactions in the window
        is_dormant = (transaction_count == 0)
        
        if is_dormant:
            # Calculate actual dormancy period by finding last transaction before deposit
            last_txn_query = f"""
            g.V('{vertex_id}')
              .union(
                out('SENT').hasLabel('Transaction')
                  .has('timestamp', lt('{dormancy_start_iso}')),
                in('RECEIVED').hasLabel('Transaction')
                  .has('timestamp', lt('{dormancy_start_iso}'))
              )
              .order().by('timestamp', desc)
              .limit(1)
              .values('timestamp')
            """
            
            last_txn_results = self.neptune.execute_query(last_txn_query)
            self.results['metrics']['queries_executed'] += 1
            
            if last_txn_results and len(last_txn_results) > 0:
                last_txn_timestamp = last_txn_results[0]
                last_txn_time = datetime.fromisoformat(
                    last_txn_timestamp.replace('Z', '+00:00')
                )
                actual_dormancy_days = (deposit_time - last_txn_time).days
            else:
                # No previous transactions found - account was always dormant
                actual_dormancy_days = self.dormancy_days
            
            return True, actual_dormancy_days
        
        return False, 0

    def _calculate_historical_average(
        self,
        vertex_id: str,
        deposit_timestamp: str
    ) -> float:
        """
        Calculate historical average transaction amount for the account.
        
        Only considers transactions before the dormancy period.
        
        Args:
            vertex_id: Neptune vertex ID for the account
            deposit_timestamp: Timestamp of the deposit
            
        Returns:
            Historical average transaction amount
        """
        # Calculate cutoff date (before dormancy period)
        deposit_time = datetime.fromisoformat(deposit_timestamp.replace('Z', '+00:00'))
        cutoff_time = deposit_time - timedelta(days=self.dormancy_days)
        cutoff_iso = cutoff_time.isoformat()
        
        # Query to calculate average of historical transactions
        query = f"""
        g.V('{vertex_id}')
          .union(
            out('SENT').hasLabel('Transaction')
              .has('timestamp', lt('{cutoff_iso}')),
            in('RECEIVED').hasLabel('Transaction')
              .has('timestamp', lt('{cutoff_iso}'))
          )
          .values('amount')
          .mean()
        """
        
        results = self.neptune.execute_query(query)
        self.results['metrics']['queries_executed'] += 1
        
        if results and len(results) > 0 and results[0] is not None:
            return float(results[0])
        
        return 0.0

    def _flag_dormant_reactivation(
        self,
        account_id: str,
        deposit_txn_id: str,
        deposit_amount: float,
        deposit_timestamp: str,
        dormancy_days: int,
        historical_avg: float,
        multiplier: Optional[float]
    ):
        """
        Flag a transaction as dormant reactivation.
        
        Args:
            account_id: Account identifier
            deposit_txn_id: Transaction ID of the deposit
            deposit_amount: Amount of the deposit
            deposit_timestamp: Timestamp of the deposit
            dormancy_days: Number of days account was dormant
            historical_avg: Historical average transaction amount
            multiplier: Deposit amount / historical average (or None)
        """
        # Calculate base risk score
        base_risk_score = self.base_risk_weight
        
        # Check for adjustments
        adjustments = []
        
        # Check if deposit occurred during pandemic period
        if self.is_pandemic_period(deposit_timestamp):
            adjustments.append('pandemic_period')
            logger.debug(
                f"Pandemic period adjustment applied for transaction {deposit_txn_id} "
                f"at {deposit_timestamp}"
            )
        
        # Calculate final risk score
        final_risk_score = self.calculate_risk_score(base_risk_score, adjustments)
        
        # Build pattern description
        if multiplier is not None:
            pattern_description = (
                f"Account {account_id} was dormant for {dormancy_days} days "
                f"(no transactions for {self.dormancy_days}+ days) and then received "
                f"a deposit of PHP {deposit_amount:,.2f}, which is {multiplier:.1f}x "
                f"the historical average of PHP {historical_avg:,.2f}"
            )
        else:
            pattern_description = (
                f"Account {account_id} was dormant for {dormancy_days} days "
                f"(no transactions for {self.dormancy_days}+ days) and then received "
                f"a large deposit of PHP {deposit_amount:,.2f} with no prior transaction history"
            )
        
        # Add adjustment note if applicable
        adjustment_note = None
        if 'pandemic_period' in adjustments:
            adjustment_note = (
                f"Pandemic-era adjustment applied: Risk score reduced by 10% "
                f"due to transaction occurring during COVID-19 pandemic period. "
                f"Dormant account reactivations were more common during this time "
                f"due to economic disruption, emergency funds, and government aid programs."
            )
        
        # Create flagged transaction result
        flagged_txn = self.format_transaction_result(
            txn_id=deposit_txn_id,
            matched_rule='DORMANT_REACTIVATION',
            risk_score=final_risk_score,
            details={
                'account_id': account_id,
                'deposit_amount_php': deposit_amount,
                'timestamp': deposit_timestamp,
                'dormancy_days': dormancy_days,
                'dormancy_threshold_days': self.dormancy_days,
                'historical_average_php': historical_avg if historical_avg > 0 else None,
                'amount_multiplier': multiplier,
                'multiplier_threshold': self.amount_multiplier,
                'pattern_description': pattern_description,
                'adjustment_note': adjustment_note,
                'base_risk_score': base_risk_score,
                'final_risk_score': final_risk_score,
                'adjustments_applied': adjustments
            }
        )
        
        self.results['flagged_transactions'].append(flagged_txn)
        
        logger.info(
            f"Flagged transaction {deposit_txn_id} for account {account_id}: "
            f"dormant {dormancy_days} days, deposit PHP {deposit_amount:,.2f}"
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
    Main entry point for dormant reactivation detection.
    
    Usage:
        python detect_dormant_reactivation.py --neptune-endpoint <endpoint>
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Detect dormant account reactivation patterns in transaction data'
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
        default='data/fraud_detection_results/dormant_reactivation_results.json',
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
    detector = DormantReactivationDetector(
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
    print("DORMANT REACTIVATION DETECTION SUMMARY")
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

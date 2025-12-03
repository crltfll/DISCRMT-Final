#!/usr/bin/env python3
"""
Risk Scoring Algorithm

Aggregates detection results from all fraud detection rules and calculates
final risk scores for transactions. Applies rule weights and adjustments
(OFW patterns, pandemic period, etc.) to produce normalized risk scores.

The risk scorer:
1. Loads detection results from all rule JSON files
2. Aggregates matched rules per transaction
3. Applies rule weights (structuring: +0.6, dormant: +0.5, device: +0.7)
4. Applies negative adjustments (OFW: -0.3, pandemic: -0.1)
5. Clamps final score to [0.0, 1.0] range
6. Outputs scored transactions to fraud_scores.json

Requirements: 3.1, 3.5, 3.6
"""

import json
import logging
import yaml
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
from collections import defaultdict

logger = logging.getLogger('risk_scorer')


class RiskScorer:
    """
    Aggregates fraud detection results and calculates risk scores.
    
    This class loads results from multiple fraud detection rules, aggregates
    matched rules per transaction, applies weights and adjustments, and
    produces final risk scores normalized to [0.0, 1.0] range.
    """
    
    def __init__(
        self,
        config_path: Optional[str] = None,
        results_directory: Optional[str] = None
    ):
        """
        Initialize risk scorer.
        
        Args:
            config_path: Path to configuration file (default: config.yaml)
            results_directory: Directory containing detection result files
        """
        # Load configuration
        if config_path is None:
            config_path = Path(__file__).parent / 'config.yaml'
        
        self.config = self._load_config(config_path)
        
        # Set results directory
        if results_directory is None:
            results_directory = self.config['output']['results_directory']
        
        self.results_directory = Path(results_directory)
        
        # Load weights and adjustments from config
        self.risk_weights = self.config['risk_weights']
        self.risk_adjustments = self.config['risk_adjustments']
        self.pandemic_period = self.config['pandemic_period']
        
        # Initialize results storage
        self.transaction_scores = {}  # txn_id -> score data
        self.metrics = {
            'total_transactions_scored': 0,
            'transactions_with_multiple_rules': 0,
            'avg_risk_score': 0.0,
            'high_risk_count': 0,  # score >= 0.7
            'medium_risk_count': 0,  # 0.4 <= score < 0.7
            'low_risk_count': 0,  # score < 0.4
            'rules_loaded': [],
            'ofw_adjustments_applied': 0,
            'pandemic_adjustments_applied': 0
        }
        
        logger.info("Risk scorer initialized")
        logger.info(f"  Results directory: {self.results_directory}")
        logger.info(f"  Risk weights: {self.risk_weights}")
        logger.info(f"  Risk adjustments: {self.risk_adjustments}")
    
    def _load_config(self, config_path: Path) -> Dict[str, Any]:
        """
        Load configuration from YAML file.
        
        Args:
            config_path: Path to configuration file
            
        Returns:
            Configuration dictionary
        """
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            logger.info(f"Configuration loaded from {config_path}")
            return config
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise
    
    def score_all_transactions(self) -> Dict[str, Any]:
        """
        Load all detection results and calculate risk scores.
        
        Returns:
            Dictionary containing scored transactions and metrics
        """
        logger.info("Starting risk scoring process...")
        
        start_time = datetime.now()
        
        try:
            # Step 1: Load detection results from all rule files
            logger.info("Step 1: Loading detection results...")
            detection_results = self._load_all_detection_results()
            
            if not detection_results:
                logger.warning("No detection results found")
                return self._build_output()
            
            logger.info(f"Loaded results from {len(detection_results)} detection rules")
            
            # Step 2: Aggregate matched rules per transaction
            logger.info("Step 2: Aggregating matched rules per transaction...")
            self._aggregate_transaction_rules(detection_results)
            
            # Step 3: Calculate risk scores with adjustments
            logger.info("Step 3: Calculating risk scores...")
            self._calculate_risk_scores()
            
            # Step 4: Calculate metrics
            logger.info("Step 4: Calculating metrics...")
            self._calculate_metrics()
            
            # Calculate execution time
            execution_time = (datetime.now() - start_time).total_seconds()
            
            logger.info(f"Risk scoring completed in {execution_time:.2f} seconds")
            logger.info(f"  Total transactions scored: {self.metrics['total_transactions_scored']}")
            logger.info(f"  High risk (>=0.7): {self.metrics['high_risk_count']}")
            logger.info(f"  Medium risk (0.4-0.7): {self.metrics['medium_risk_count']}")
            logger.info(f"  Low risk (<0.4): {self.metrics['low_risk_count']}")
            
            return self._build_output()
            
        except Exception as e:
            logger.error(f"Risk scoring failed: {e}", exc_info=True)
            raise
    
    def _load_all_detection_results(self) -> Dict[str, Dict[str, Any]]:
        """
        Load detection results from all rule JSON files.
        
        Expected files:
        - structuring_results.json
        - dormant_reactivation_results.json
        - device_anomaly_results.json
        - ofw_pattern_results.json
        
        Returns:
            Dictionary mapping rule name to detection results
        """
        detection_results = {}
        
        # Define expected result files
        result_files = {
            'structuring': 'structuring_results.json',
            'dormant_reactivation': 'dormant_reactivation_results.json',
            'device_anomaly': 'device_anomaly_results.json',
            'ofw_pattern': 'ofw_pattern_results.json'
        }
        
        for rule_name, filename in result_files.items():
            file_path = self.results_directory / filename
            
            if not file_path.exists():
                logger.warning(f"Result file not found: {file_path}")
                continue
            
            try:
                with open(file_path, 'r') as f:
                    results = json.load(f)
                
                detection_results[rule_name] = results
                self.metrics['rules_loaded'].append(rule_name)
                
                # Log summary
                if rule_name == 'ofw_pattern':
                    # OFW pattern has identified_accounts instead of flagged_transactions
                    account_count = len(results.get('identified_accounts', []))
                    logger.info(f"  Loaded {rule_name}: {account_count} accounts identified")
                else:
                    txn_count = len(results.get('flagged_transactions', []))
                    logger.info(f"  Loaded {rule_name}: {txn_count} transactions flagged")
                
            except Exception as e:
                logger.error(f"Failed to load {file_path}: {e}")
                continue
        
        return detection_results
    
    def _aggregate_transaction_rules(self, detection_results: Dict[str, Dict[str, Any]]):
        """
        Aggregate matched rules per transaction.
        
        For each transaction, collect all rules that flagged it and store
        relevant details for risk score calculation.
        
        Args:
            detection_results: Dictionary of detection results by rule name
        """
        # Process fraud detection rules (structuring, dormant, device)
        for rule_name, results in detection_results.items():
            if rule_name == 'ofw_pattern':
                # OFW pattern is handled separately (it's a negative adjustment)
                continue
            
            flagged_transactions = results.get('flagged_transactions', [])
            
            for txn in flagged_transactions:
                txn_id = txn.get('txn_id')
                if not txn_id:
                    continue
                
                # Initialize transaction entry if not exists
                if txn_id not in self.transaction_scores:
                    self.transaction_scores[txn_id] = {
                        'txn_id': txn_id,
                        'matched_rules': [],
                        'rule_details': {},
                        'adjustments': [],
                        'base_risk_score': 0.0,
                        'final_risk_score': 0.0,
                        'risk_level': 'LOW'
                    }
                
                # Add matched rule
                self.transaction_scores[txn_id]['matched_rules'].append(rule_name)
                
                # Store rule-specific details
                self.transaction_scores[txn_id]['rule_details'][rule_name] = {
                    'risk_score': txn.get('risk_score', 0.0),
                    'details': txn.get('details', {})
                }
                
                # Check for pandemic adjustment in transaction details
                details = txn.get('details', {})
                if details.get('pandemic_adjustment_applied'):
                    if 'pandemic_period' not in self.transaction_scores[txn_id]['adjustments']:
                        self.transaction_scores[txn_id]['adjustments'].append('pandemic_period')
        
        logger.info(f"Aggregated rules for {len(self.transaction_scores)} transactions")
    
    def _calculate_risk_scores(self):
        """
        Calculate final risk scores for all transactions.
        
        For each transaction:
        1. Sum base weights for all matched rules
        2. Apply negative adjustments (OFW, pandemic)
        3. Clamp to [0.0, 1.0] range
        """
        # First, identify OFW accounts for adjustment
        ofw_accounts = self._identify_ofw_accounts()
        
        for txn_id, txn_data in self.transaction_scores.items():
            # Calculate base risk score from matched rules
            base_score = 0.0
            
            for rule_name in txn_data['matched_rules']:
                weight = self.risk_weights.get(rule_name, 0.0)
                base_score += weight
            
            txn_data['base_risk_score'] = base_score
            
            # Apply adjustments
            final_score = base_score
            
            # Check if transaction is from OFW account
            account_id = self._get_account_id_from_transaction(txn_data)
            if account_id and account_id in ofw_accounts:
                ofw_adjustment = self.risk_adjustments.get('ofw_pattern', 0.0)
                final_score += ofw_adjustment
                if 'ofw_pattern' not in txn_data['adjustments']:
                    txn_data['adjustments'].append('ofw_pattern')
                self.metrics['ofw_adjustments_applied'] += 1
            
            # Pandemic adjustment is already applied in individual detectors
            # Just count it if present
            if 'pandemic_period' in txn_data['adjustments']:
                self.metrics['pandemic_adjustments_applied'] += 1
            
            # Clamp to [0.0, 1.0] range
            final_score = max(0.0, min(1.0, final_score))
            
            txn_data['final_risk_score'] = final_score
            
            # Assign risk level
            if final_score >= 0.7:
                txn_data['risk_level'] = 'HIGH'
            elif final_score >= 0.4:
                txn_data['risk_level'] = 'MEDIUM'
            else:
                txn_data['risk_level'] = 'LOW'
    
    def _identify_ofw_accounts(self) -> Set[str]:
        """
        Identify accounts with OFW remittance patterns.
        
        Returns:
            Set of account IDs identified as OFW accounts
        """
        ofw_accounts = set()
        
        ofw_file = self.results_directory / 'ofw_pattern_results.json'
        
        if not ofw_file.exists():
            logger.debug("OFW pattern results not found")
            return ofw_accounts
        
        try:
            with open(ofw_file, 'r') as f:
                ofw_results = json.load(f)
            
            identified_accounts = ofw_results.get('identified_accounts', [])
            
            for account in identified_accounts:
                account_id = account.get('account_id')
                if account_id:
                    ofw_accounts.add(account_id)
            
            logger.info(f"Identified {len(ofw_accounts)} OFW accounts for risk adjustment")
            
        except Exception as e:
            logger.error(f"Failed to load OFW pattern results: {e}")
        
        return ofw_accounts
    
    def _get_account_id_from_transaction(self, txn_data: Dict[str, Any]) -> Optional[str]:
        """
        Extract account ID from transaction data.
        
        Args:
            txn_data: Transaction data dictionary
            
        Returns:
            Account ID or None
        """
        # Check each rule's details for account_id
        for rule_name, rule_details in txn_data.get('rule_details', {}).items():
            details = rule_details.get('details', {})
            account_id = details.get('account_id')
            if account_id:
                return account_id
        
        return None
    
    def _calculate_metrics(self):
        """
        Calculate summary metrics for scored transactions.
        """
        if not self.transaction_scores:
            return
        
        self.metrics['total_transactions_scored'] = len(self.transaction_scores)
        
        # Count transactions with multiple rules
        multi_rule_count = sum(
            1 for txn in self.transaction_scores.values()
            if len(txn['matched_rules']) > 1
        )
        self.metrics['transactions_with_multiple_rules'] = multi_rule_count
        
        # Calculate average risk score
        total_score = sum(
            txn['final_risk_score']
            for txn in self.transaction_scores.values()
        )
        self.metrics['avg_risk_score'] = total_score / len(self.transaction_scores)
        
        # Count by risk level
        for txn in self.transaction_scores.values():
            risk_level = txn['risk_level']
            if risk_level == 'HIGH':
                self.metrics['high_risk_count'] += 1
            elif risk_level == 'MEDIUM':
                self.metrics['medium_risk_count'] += 1
            else:
                self.metrics['low_risk_count'] += 1
    
    def _build_output(self) -> Dict[str, Any]:
        """
        Build output dictionary with scored transactions and metrics.
        
        Returns:
            Output dictionary
        """
        # Convert transaction_scores dict to list
        scored_transactions = list(self.transaction_scores.values())
        
        # Sort by risk score (descending)
        scored_transactions.sort(key=lambda x: x['final_risk_score'], reverse=True)
        
        output = {
            'scored_transactions': scored_transactions,
            'metrics': self.metrics,
            'generated_at': datetime.now().isoformat(),
            'config': {
                'risk_weights': self.risk_weights,
                'risk_adjustments': self.risk_adjustments,
                'pandemic_period': self.pandemic_period
            }
        }
        
        return output
    
    def save_results(self, output_path: str):
        """
        Save scored transactions to JSON file.
        
        Args:
            output_path: Path to output file
        """
        output_path = Path(output_path)
        
        # Create directory if it doesn't exist
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Build output
        output = self._build_output()
        
        # Save to file
        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2)
        
        logger.info(f"Results saved to {output_path}")
    
    def run(self, output_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Run risk scoring and optionally save results.
        
        Args:
            output_path: Optional path to save results
            
        Returns:
            Scoring results dictionary
        """
        results = self.score_all_transactions()
        
        if output_path:
            self.save_results(output_path)
        
        return results


def main():
    """
    Main entry point for risk scoring.
    
    Usage:
        python risk_scorer.py --results-dir <directory> --output <file>
    """
    import argparse
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    parser = argparse.ArgumentParser(
        description='Calculate risk scores from fraud detection results'
    )
    parser.add_argument(
        '--results-dir',
        default='data/fraud_detection_results',
        help='Directory containing detection result files'
    )
    parser.add_argument(
        '--config',
        default=None,
        help='Path to configuration file (default: config.yaml)'
    )
    parser.add_argument(
        '--output',
        default='data/fraud_detection_results/fraud_scores.json',
        help='Output file path for scored transactions'
    )
    
    args = parser.parse_args()
    
    # Initialize scorer
    scorer = RiskScorer(
        config_path=args.config,
        results_directory=args.results_dir
    )
    
    # Run scoring
    results = scorer.run(output_path=args.output)
    
    # Print summary
    print("\n" + "="*70)
    print("RISK SCORING SUMMARY")
    print("="*70)
    print(f"Total transactions scored: {results['metrics']['total_transactions_scored']}")
    print(f"Transactions with multiple rules: {results['metrics']['transactions_with_multiple_rules']}")
    print(f"Average risk score: {results['metrics']['avg_risk_score']:.3f}")
    print()
    print("Risk Level Distribution:")
    print(f"  HIGH (>=0.7):   {results['metrics']['high_risk_count']:4d} transactions")
    print(f"  MEDIUM (0.4-0.7): {results['metrics']['medium_risk_count']:4d} transactions")
    print(f"  LOW (<0.4):     {results['metrics']['low_risk_count']:4d} transactions")
    print()
    print("Adjustments Applied:")
    print(f"  OFW pattern adjustments: {results['metrics']['ofw_adjustments_applied']}")
    print(f"  Pandemic period adjustments: {results['metrics']['pandemic_adjustments_applied']}")
    print()
    print(f"Rules loaded: {', '.join(results['metrics']['rules_loaded'])}")
    print(f"Results saved to: {args.output}")
    print("="*70)
    
    # Show top 10 highest risk transactions
    if results['scored_transactions']:
        print("\nTop 10 Highest Risk Transactions:")
        print("-" * 70)
        for i, txn in enumerate(results['scored_transactions'][:10], 1):
            print(f"{i:2d}. Transaction {txn['txn_id']}")
            print(f"    Risk Score: {txn['final_risk_score']:.3f} ({txn['risk_level']})")
            print(f"    Matched Rules: {', '.join(txn['matched_rules'])}")
            if txn['adjustments']:
                print(f"    Adjustments: {', '.join(txn['adjustments'])}")
            print()
    
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())

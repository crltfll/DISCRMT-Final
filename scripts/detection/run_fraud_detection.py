#!/usr/bin/env python3
"""
Fraud Detection Orchestrator

Orchestrates the complete fraud detection workflow by executing all detection
rules sequentially, aggregating results using RiskScorer, and generating
comprehensive detection reports with timing metrics.

This script:
1. Executes all detection rules sequentially:
   - Structuring detection
   - Dormant reactivation detection
   - Device anomaly detection
   - OFW pattern recognition
2. Aggregates results using RiskScorer
3. Generates comprehensive detection report with timing metrics
4. Saves all outputs to data/fraud_detection_results/ directory

Requirements: 3.1, 3.7, 7.2

Usage:
    python run_fraud_detection.py --neptune-endpoint <endpoint>
    
    # With custom config and output directory
    python run_fraud_detection.py --neptune-endpoint <endpoint> \
        --config config.yaml \
        --output-dir data/fraud_detection_results
"""

import sys
import json
import logging
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

# Import detection modules
from detect_structuring import StructuringDetector
from detect_dormant_reactivation import DormantReactivationDetector
from detect_device_anomaly import DeviceAnomalyDetector
from detect_ofw_pattern import OFWPatternDetector
from risk_scorer import RiskScorer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('fraud_detection_orchestrator')


class FraudDetectionOrchestrator:
    """
    Orchestrates the complete fraud detection workflow.
    
    This class manages the execution of all fraud detection rules,
    aggregates results, and generates comprehensive reports.
    """
    
    def __init__(
        self,
        neptune_endpoint: str,
        config_path: Optional[str] = None,
        output_dir: Optional[str] = None,
        port: int = 8182,
        historical_mode: bool = False
    ):
        """
        Initialize fraud detection orchestrator.
        
        Args:
            neptune_endpoint: Neptune cluster endpoint
            config_path: Path to configuration file (optional)
            output_dir: Output directory for results (optional)
            port: Neptune port (default: 8182)
            historical_mode: If True, analyze all historical data instead of recent windows
        """
        self.neptune_endpoint = neptune_endpoint
        self.config_path = config_path
        self.port = port
        self.historical_mode = historical_mode
        
        # Set output directory
        if output_dir is None:
            output_dir = 'data/fraud_detection_results'
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize detectors
        self.detectors = []
        self._initialize_detectors()
        
        # Orchestration results
        self.orchestration_results = {
            'orchestrator': 'FraudDetectionOrchestrator',
            'timestamp': datetime.now().isoformat(),
            'neptune_endpoint': neptune_endpoint,
            'output_directory': str(self.output_dir),
            'detection_results': [],
            'risk_scoring_results': None,
            'summary': {
                'total_detectors_run': 0,
                'successful_detectors': 0,
                'failed_detectors': 0,
                'total_transactions_flagged': 0,
                'total_ofw_accounts_identified': 0,
                'total_execution_time_seconds': 0.0
            },
            'status': 'NOT_STARTED'
        }
        
        logger.info("Fraud detection orchestrator initialized")
        logger.info(f"  Neptune endpoint: {neptune_endpoint}")
        logger.info(f"  Output directory: {self.output_dir}")
        logger.info(f"  Historical mode: {'ENABLED' if historical_mode else 'DISABLED'}")
        logger.info(f"  Detectors configured: {len(self.detectors)}")
    
    def _initialize_detectors(self):
        """
        Initialize all fraud detection rule detectors.
        """
        # Define detectors in execution order
        detector_configs = [
            {
                'name': 'Structuring Detection',
                'class': StructuringDetector,
                'output_file': 'structuring_results.json'
            },
            {
                'name': 'Dormant Reactivation Detection',
                'class': DormantReactivationDetector,
                'output_file': 'dormant_reactivation_results.json'
            },
            {
                'name': 'Device Anomaly Detection',
                'class': DeviceAnomalyDetector,
                'output_file': 'device_anomaly_results.json'
            },
            {
                'name': 'OFW Pattern Recognition',
                'class': OFWPatternDetector,
                'output_file': 'ofw_pattern_results.json'
            }
        ]
        
        for config in detector_configs:
            self.detectors.append(config)
            logger.debug(f"Configured detector: {config['name']}")
    
    def run_all_detectors(self) -> List[Dict[str, Any]]:
        """
        Execute all fraud detection rules sequentially.
        
        Returns:
            List of detection results from all detectors
        """
        logger.info("="*70)
        logger.info("STARTING FRAUD DETECTION WORKFLOW")
        logger.info("="*70)
        logger.info(f"Total detectors to run: {len(self.detectors)}")
        logger.info("")
        
        detection_results = []
        
        for i, detector_config in enumerate(self.detectors, 1):
            detector_name = detector_config['name']
            detector_class = detector_config['class']
            output_file = detector_config['output_file']
            
            logger.info(f"[{i}/{len(self.detectors)}] Running {detector_name}...")
            logger.info("-" * 70)
            
            try:
                # Initialize detector
                detector = detector_class(
                    neptune_endpoint=self.neptune_endpoint,
                    config_path=self.config_path,
                    port=self.port,
                    historical_mode=self.historical_mode
                )
                
                # Run detection
                start_time = datetime.now()
                results = detector.run()
                execution_time = (datetime.now() - start_time).total_seconds()
                
                # Save results to file
                output_path = self.output_dir / output_file
                detector.save_results(str(output_path))
                
                # Log summary
                status = results.get('status', 'UNKNOWN')
                
                if status == 'COMPLETED':
                    logger.info(f"✓ {detector_name} completed successfully")
                    
                    # Log metrics based on detector type
                    if detector_name == 'OFW Pattern Recognition':
                        # OFW detector has identified_accounts instead of flagged_transactions
                        account_count = len(results.get('identified_accounts', []))
                        logger.info(f"  Accounts identified: {account_count}")
                        self.orchestration_results['summary']['total_ofw_accounts_identified'] += account_count
                    else:
                        flagged_count = results['metrics'].get('total_flagged', 0)
                        logger.info(f"  Transactions flagged: {flagged_count}")
                        self.orchestration_results['summary']['total_transactions_flagged'] += flagged_count
                    
                    logger.info(f"  Execution time: {execution_time:.2f} seconds")
                    logger.info(f"  Results saved to: {output_path}")
                    
                    self.orchestration_results['summary']['successful_detectors'] += 1
                else:
                    logger.error(f"✗ {detector_name} failed with status: {status}")
                    error_msg = results.get('error', 'Unknown error')
                    logger.error(f"  Error: {error_msg}")
                    
                    self.orchestration_results['summary']['failed_detectors'] += 1
                
                # Store results
                detection_results.append({
                    'detector_name': detector_name,
                    'output_file': output_file,
                    'status': status,
                    'execution_time_seconds': execution_time,
                    'metrics': results.get('metrics', {}),
                    'error': results.get('error')
                })
                
                logger.info("")
                
            except Exception as e:
                logger.error(f"✗ {detector_name} failed with exception: {e}", exc_info=True)
                
                detection_results.append({
                    'detector_name': detector_name,
                    'output_file': output_file,
                    'status': 'EXCEPTION',
                    'execution_time_seconds': 0.0,
                    'error': str(e)
                })
                
                self.orchestration_results['summary']['failed_detectors'] += 1
                logger.info("")
        
        self.orchestration_results['summary']['total_detectors_run'] = len(self.detectors)
        
        return detection_results
    
    def run_risk_scoring(self) -> Dict[str, Any]:
        """
        Run risk scoring to aggregate detection results.
        
        Returns:
            Risk scoring results dictionary
        """
        logger.info("="*70)
        logger.info("RUNNING RISK SCORING")
        logger.info("="*70)
        
        try:
            # Initialize risk scorer
            scorer = RiskScorer(
                config_path=self.config_path,
                results_directory=str(self.output_dir)
            )
            
            # Run scoring
            start_time = datetime.now()
            results = scorer.run()
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Save results
            output_path = self.output_dir / 'fraud_scores.json'
            scorer.save_results(str(output_path))
            
            logger.info("✓ Risk scoring completed successfully")
            logger.info(f"  Transactions scored: {results['metrics']['total_transactions_scored']}")
            logger.info(f"  High risk (>=0.7): {results['metrics']['high_risk_count']}")
            logger.info(f"  Medium risk (0.4-0.7): {results['metrics']['medium_risk_count']}")
            logger.info(f"  Low risk (<0.4): {results['metrics']['low_risk_count']}")
            logger.info(f"  Execution time: {execution_time:.2f} seconds")
            logger.info(f"  Results saved to: {output_path}")
            logger.info("")
            
            return {
                'status': 'COMPLETED',
                'execution_time_seconds': execution_time,
                'metrics': results['metrics'],
                'output_file': 'fraud_scores.json'
            }
            
        except Exception as e:
            logger.error(f"✗ Risk scoring failed: {e}", exc_info=True)
            
            return {
                'status': 'FAILED',
                'execution_time_seconds': 0.0,
                'error': str(e)
            }
    
    def generate_comprehensive_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive detection report with all metrics.
        
        Returns:
            Comprehensive report dictionary
        """
        logger.info("="*70)
        logger.info("GENERATING COMPREHENSIVE REPORT")
        logger.info("="*70)
        
        report = {
            'report_title': 'Fraud Detection Comprehensive Report',
            'generated_at': datetime.now().isoformat(),
            'neptune_endpoint': self.neptune_endpoint,
            'output_directory': str(self.output_dir),
            'execution_summary': self.orchestration_results['summary'],
            'detection_results': self.orchestration_results['detection_results'],
            'risk_scoring_results': self.orchestration_results['risk_scoring_results'],
            'timing_metrics': self._calculate_timing_metrics(),
            'recommendations': self._generate_recommendations()
        }
        
        # Save report to file
        report_path = self.output_dir / 'comprehensive_report.json'
        
        try:
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
            
            logger.info(f"✓ Comprehensive report saved to: {report_path}")
            
        except Exception as e:
            logger.error(f"Failed to save comprehensive report: {e}")
        
        # Also generate human-readable text report
        self._generate_text_report(report)
        
        return report
    
    def _calculate_timing_metrics(self) -> Dict[str, Any]:
        """
        Calculate timing metrics for all detection steps.
        
        Returns:
            Timing metrics dictionary
        """
        timing_metrics = {
            'total_execution_time_seconds': self.orchestration_results['summary']['total_execution_time_seconds'],
            'detector_timings': []
        }
        
        for result in self.orchestration_results['detection_results']:
            timing_metrics['detector_timings'].append({
                'detector_name': result['detector_name'],
                'execution_time_seconds': result['execution_time_seconds'],
                'status': result['status']
            })
        
        # Add risk scoring timing
        if self.orchestration_results['risk_scoring_results']:
            risk_scoring_time = self.orchestration_results['risk_scoring_results'].get('execution_time_seconds', 0.0)
            timing_metrics['risk_scoring_time_seconds'] = risk_scoring_time
        
        return timing_metrics
    
    def _generate_recommendations(self) -> List[str]:
        """
        Generate recommendations based on detection results.
        
        Returns:
            List of recommendation strings
        """
        recommendations = []
        
        # Check for failed detectors
        if self.orchestration_results['summary']['failed_detectors'] > 0:
            recommendations.append(
                f"⚠ {self.orchestration_results['summary']['failed_detectors']} detector(s) failed. "
                "Review error logs and ensure Neptune connectivity."
            )
        
        # Check risk scoring results
        if self.orchestration_results['risk_scoring_results']:
            risk_results = self.orchestration_results['risk_scoring_results']
            
            if risk_results.get('status') == 'COMPLETED':
                metrics = risk_results.get('metrics', {})
                high_risk_count = metrics.get('high_risk_count', 0)
                
                if high_risk_count > 0:
                    recommendations.append(
                        f"🔴 {high_risk_count} high-risk transactions detected (risk score >= 0.7). "
                        "Prioritize these for immediate investigation."
                    )
                
                ofw_adjustments = metrics.get('ofw_adjustments_applied', 0)
                if ofw_adjustments > 0:
                    recommendations.append(
                        f"✓ {ofw_adjustments} OFW pattern adjustments applied, reducing false positives."
                    )
                
                pandemic_adjustments = metrics.get('pandemic_adjustments_applied', 0)
                if pandemic_adjustments > 0:
                    recommendations.append(
                        f"✓ {pandemic_adjustments} pandemic-era adjustments applied for contextual accuracy."
                    )
        
        # Check OFW accounts
        ofw_count = self.orchestration_results['summary']['total_ofw_accounts_identified']
        if ofw_count > 0:
            recommendations.append(
                f"✓ {ofw_count} OFW remittance accounts identified. "
                "These accounts will receive reduced risk scores to prevent false positives."
            )
        
        # General recommendations
        recommendations.append(
            "📊 Review fraud_scores.json for complete risk scoring results."
        )
        recommendations.append(
            "📈 Use query_flagged_transactions.py to retrieve specific flagged transactions."
        )
        
        return recommendations
    
    def _generate_text_report(self, report: Dict[str, Any]):
        """
        Generate human-readable text report.
        
        Args:
            report: Report dictionary
        """
        report_path = self.output_dir / 'comprehensive_report.txt'
        
        try:
            with open(report_path, 'w') as f:
                f.write("="*70 + "\n")
                f.write("FRAUD DETECTION COMPREHENSIVE REPORT\n")
                f.write("="*70 + "\n")
                f.write(f"Generated: {report['generated_at']}\n")
                f.write(f"Neptune Endpoint: {report['neptune_endpoint']}\n")
                f.write(f"Output Directory: {report['output_directory']}\n")
                f.write("\n")
                
                # Execution Summary
                f.write("EXECUTION SUMMARY\n")
                f.write("-"*70 + "\n")
                summary = report['execution_summary']
                f.write(f"Total Detectors Run: {summary['total_detectors_run']}\n")
                f.write(f"Successful: {summary['successful_detectors']}\n")
                f.write(f"Failed: {summary['failed_detectors']}\n")
                f.write(f"Total Transactions Flagged: {summary['total_transactions_flagged']}\n")
                f.write(f"OFW Accounts Identified: {summary['total_ofw_accounts_identified']}\n")
                f.write(f"Total Execution Time: {summary['total_execution_time_seconds']:.2f} seconds\n")
                f.write("\n")
                
                # Detection Results
                f.write("DETECTION RESULTS\n")
                f.write("-"*70 + "\n")
                for result in report['detection_results']:
                    status_symbol = "✓" if result['status'] == 'COMPLETED' else "✗"
                    f.write(f"{status_symbol} {result['detector_name']}\n")
                    f.write(f"   Status: {result['status']}\n")
                    f.write(f"   Execution Time: {result['execution_time_seconds']:.2f} seconds\n")
                    
                    if result.get('metrics'):
                        metrics = result['metrics']
                        if 'total_flagged' in metrics:
                            f.write(f"   Transactions Flagged: {metrics['total_flagged']}\n")
                        if 'total_checked' in metrics:
                            f.write(f"   Items Checked: {metrics['total_checked']}\n")
                    
                    if result.get('error'):
                        f.write(f"   Error: {result['error']}\n")
                    
                    f.write(f"   Output: {result['output_file']}\n")
                    f.write("\n")
                
                # Risk Scoring Results
                if report['risk_scoring_results']:
                    f.write("RISK SCORING RESULTS\n")
                    f.write("-"*70 + "\n")
                    risk_results = report['risk_scoring_results']
                    
                    status_symbol = "✓" if risk_results['status'] == 'COMPLETED' else "✗"
                    f.write(f"{status_symbol} Risk Scoring\n")
                    f.write(f"   Status: {risk_results['status']}\n")
                    f.write(f"   Execution Time: {risk_results['execution_time_seconds']:.2f} seconds\n")
                    
                    if risk_results.get('metrics'):
                        metrics = risk_results['metrics']
                        f.write(f"   Transactions Scored: {metrics.get('total_transactions_scored', 0)}\n")
                        f.write(f"   High Risk (>=0.7): {metrics.get('high_risk_count', 0)}\n")
                        f.write(f"   Medium Risk (0.4-0.7): {metrics.get('medium_risk_count', 0)}\n")
                        f.write(f"   Low Risk (<0.4): {metrics.get('low_risk_count', 0)}\n")
                        f.write(f"   Average Risk Score: {metrics.get('avg_risk_score', 0.0):.3f}\n")
                        f.write(f"   OFW Adjustments: {metrics.get('ofw_adjustments_applied', 0)}\n")
                        f.write(f"   Pandemic Adjustments: {metrics.get('pandemic_adjustments_applied', 0)}\n")
                    
                    f.write(f"   Output: {risk_results['output_file']}\n")
                    f.write("\n")
                
                # Timing Metrics
                f.write("TIMING METRICS\n")
                f.write("-"*70 + "\n")
                timing = report['timing_metrics']
                f.write(f"Total Execution Time: {timing['total_execution_time_seconds']:.2f} seconds\n")
                f.write("\nDetector Timings:\n")
                for detector_timing in timing['detector_timings']:
                    f.write(f"  {detector_timing['detector_name']}: {detector_timing['execution_time_seconds']:.2f}s\n")
                if 'risk_scoring_time_seconds' in timing:
                    f.write(f"  Risk Scoring: {timing['risk_scoring_time_seconds']:.2f}s\n")
                f.write("\n")
                
                # Recommendations
                f.write("RECOMMENDATIONS\n")
                f.write("-"*70 + "\n")
                for i, recommendation in enumerate(report['recommendations'], 1):
                    f.write(f"{i}. {recommendation}\n")
                f.write("\n")
                
                f.write("="*70 + "\n")
                f.write("END OF REPORT\n")
                f.write("="*70 + "\n")
            
            logger.info(f"✓ Text report saved to: {report_path}")
            
        except Exception as e:
            logger.error(f"Failed to generate text report: {e}")
    
    def run(self) -> Dict[str, Any]:
        """
        Run complete fraud detection orchestration workflow.
        
        Returns:
            Orchestration results dictionary
        """
        logger.info("\n")
        logger.info("="*70)
        logger.info("FRAUD DETECTION ORCHESTRATION STARTED")
        logger.info("="*70)
        logger.info(f"Timestamp: {datetime.now().isoformat()}")
        logger.info(f"Neptune Endpoint: {self.neptune_endpoint}")
        logger.info(f"Output Directory: {self.output_dir}")
        logger.info("="*70)
        logger.info("\n")
        
        overall_start_time = datetime.now()
        self.orchestration_results['status'] = 'RUNNING'
        
        try:
            # Step 1: Run all detection rules
            detection_results = self.run_all_detectors()
            self.orchestration_results['detection_results'] = detection_results
            
            # Step 2: Run risk scoring
            risk_scoring_results = self.run_risk_scoring()
            self.orchestration_results['risk_scoring_results'] = risk_scoring_results
            
            # Calculate total execution time
            total_execution_time = (datetime.now() - overall_start_time).total_seconds()
            self.orchestration_results['summary']['total_execution_time_seconds'] = total_execution_time
            
            # Step 3: Generate comprehensive report
            comprehensive_report = self.generate_comprehensive_report()
            
            # Update status
            if self.orchestration_results['summary']['failed_detectors'] == 0:
                self.orchestration_results['status'] = 'COMPLETED'
            else:
                self.orchestration_results['status'] = 'COMPLETED_WITH_ERRORS'
            
            logger.info("="*70)
            logger.info("FRAUD DETECTION ORCHESTRATION COMPLETED")
            logger.info("="*70)
            logger.info(f"Status: {self.orchestration_results['status']}")
            logger.info(f"Total Execution Time: {total_execution_time:.2f} seconds")
            logger.info(f"Successful Detectors: {self.orchestration_results['summary']['successful_detectors']}/{self.orchestration_results['summary']['total_detectors_run']}")
            logger.info(f"Transactions Flagged: {self.orchestration_results['summary']['total_transactions_flagged']}")
            logger.info(f"OFW Accounts Identified: {self.orchestration_results['summary']['total_ofw_accounts_identified']}")
            logger.info("="*70)
            logger.info("\n")
            
            return self.orchestration_results
            
        except Exception as e:
            logger.error(f"Orchestration failed: {e}", exc_info=True)
            self.orchestration_results['status'] = 'FAILED'
            self.orchestration_results['error'] = str(e)
            
            return self.orchestration_results


def main():
    """
    Main entry point for fraud detection orchestration.
    
    Usage:
        python run_fraud_detection.py --neptune-endpoint <endpoint>
    """
    parser = argparse.ArgumentParser(
        description='Orchestrate complete fraud detection workflow',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with default settings
  python run_fraud_detection.py --neptune-endpoint my-neptune-cluster.us-east-1.neptune.amazonaws.com
  
  # Run with custom config and output directory
  python run_fraud_detection.py --neptune-endpoint my-neptune-cluster.us-east-1.neptune.amazonaws.com \\
      --config fraud_detection/config.yaml \\
      --output-dir data/fraud_results
  
  # Run with custom port
  python run_fraud_detection.py --neptune-endpoint my-neptune-cluster.us-east-1.neptune.amazonaws.com \\
      --port 8182
        """
    )
    parser.add_argument(
        '--neptune-endpoint',
        required=True,
        help='Neptune cluster endpoint (e.g., my-cluster.us-east-1.neptune.amazonaws.com)'
    )
    parser.add_argument(
        '--config',
        default=None,
        help='Path to configuration file (default: fraud_detection/config.yaml)'
    )
    parser.add_argument(
        '--output-dir',
        default='data/fraud_detection_results',
        help='Output directory for results (default: data/fraud_detection_results)'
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
    
    # Initialize orchestrator
    orchestrator = FraudDetectionOrchestrator(
        neptune_endpoint=args.neptune_endpoint,
        config_path=args.config,
        output_dir=args.output_dir,
        port=args.port,
        historical_mode=args.historical_mode
    )
    
    # Run orchestration
    results = orchestrator.run()
    
    # Print final summary
    print("\n" + "="*70)
    print("FRAUD DETECTION ORCHESTRATION SUMMARY")
    print("="*70)
    print(f"Status: {results['status']}")
    print(f"Total Execution Time: {results['summary']['total_execution_time_seconds']:.2f} seconds")
    print(f"Detectors Run: {results['summary']['total_detectors_run']}")
    print(f"  Successful: {results['summary']['successful_detectors']}")
    print(f"  Failed: {results['summary']['failed_detectors']}")
    print(f"Transactions Flagged: {results['summary']['total_transactions_flagged']}")
    print(f"OFW Accounts Identified: {results['summary']['total_ofw_accounts_identified']}")
    print(f"\nOutput Directory: {results['output_directory']}")
    print(f"Comprehensive Report: {results['output_directory']}/comprehensive_report.txt")
    print("="*70)
    
    # Exit with appropriate code
    if results['status'] in ['COMPLETED', 'COMPLETED_WITH_ERRORS']:
        if results['summary']['failed_detectors'] > 0:
            print("\n⚠ Warning: Some detectors failed. Check logs for details.")
            return 1
        return 0
    else:
        print("\n✗ Error: Orchestration failed. Check logs for details.")
        return 1


if __name__ == '__main__':
    sys.exit(main())

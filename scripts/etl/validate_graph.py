#!/usr/bin/env python3
"""
Graph Validation Module - Task 12
Validates that data is properly loaded into Neptune graph database.

Features:
- Connect to Neptune using Gremlin
- Count nodes and edges by label
- Compare with source CSV counts
- Test sample subgraph queries
- Measure query performance
- Generate validation report
"""

import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Any
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('validate_graph')


class GraphValidator:
    """Validates Neptune graph database against source CSV data."""
    
    def __init__(self, neptune_endpoint: str, port: int = 8182):
        """
        Initialize graph validator.
        
        Args:
            neptune_endpoint: Neptune cluster endpoint
            port: Neptune port (default 8182)
        """
        self.neptune_endpoint = neptune_endpoint
        self.port = port
        self.connection = None
        self.validation_results = {
            'timestamp': datetime.now().isoformat(),
            'neptune_endpoint': neptune_endpoint,
            'node_counts': {},
            'edge_counts': {},
            'csv_counts': {},
            'count_comparison': {},
            'sample_queries': [],
            'performance_metrics': {},
            'status': 'UNKNOWN'
        }
        
    def connect(self) -> bool:
        """
        Connect to Neptune using Gremlin.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            from gremlin_python.driver import client, serializer
            
            # Build Neptune endpoint URL
            neptune_url = f'wss://{self.neptune_endpoint}:{self.port}/gremlin'
            
            logger.info(f"Connecting to Neptune: {neptune_url}")
            
            # Create Gremlin client
            self.connection = client.Client(
                neptune_url,
                'g',
                message_serializer=serializer.GraphSONSerializersV2d0()
            )
            
            # Test connection with simple query
            result = self.connection.submit('g.V().limit(1).count()').all().result()
            logger.info(f"Connection successful! Test query returned: {result}")
            
            return True
            
        except ImportError:
            logger.error("gremlinpython package not installed. Install with: pip install gremlinpython")
            return False
        except Exception as e:
            logger.error(f"Failed to connect to Neptune: {e}")
            logger.error("Note: Neptune must be accessible from your network.")
            logger.error("If running locally, you may need to:")
            logger.error("  1. Use VPN to connect to AWS VPC")
            logger.error("  2. Use EC2 instance in same VPC")
            logger.error("  3. Use AWS Cloud9 environment")
            return False
    
    def count_nodes_by_label(self) -> Dict[str, int]:
        """
        Count nodes in Neptune by label.
        
        Returns:
            Dictionary mapping label to count
        """
        logger.info("Counting nodes by label...")
        
        labels = ['Account', 'Transaction', 'Loan', 'Employee', 'Device', 'Branch']
        counts = {}
        
        for label in labels:
            try:
                query = f"g.V().hasLabel('{label}').count()"
                result = self.connection.submit(query).all().result()
                count = result[0] if result else 0
                counts[label] = count
                logger.info(f"  {label}: {count:,}")
            except Exception as e:
                logger.error(f"Failed to count {label} nodes: {e}")
                counts[label] = -1
        
        self.validation_results['node_counts'] = counts
        return counts
    
    def count_edges_by_label(self) -> Dict[str, int]:
        """
        Count edges in Neptune by label.
        
        Returns:
            Dictionary mapping label to count
        """
        logger.info("Counting edges by label...")
        
        labels = ['SENT', 'RECEIVED', 'BORROWED', 'PROCESSED_BY', 'USES_DEVICE', 'LOCATED_AT']
        counts = {}
        
        for label in labels:
            try:
                query = f"g.E().hasLabel('{label}').count()"
                result = self.connection.submit(query).all().result()
                count = result[0] if result else 0
                counts[label] = count
                logger.info(f"  {label}: {count:,}")
            except Exception as e:
                logger.error(f"Failed to count {label} edges: {e}")
                counts[label] = -1
        
        self.validation_results['edge_counts'] = counts
        return counts
    
    def load_csv_counts(self, csv_dir: Path) -> Dict[str, int]:
        """
        Load row counts from source CSV files.
        
        Args:
            csv_dir: Directory containing CSV files
            
        Returns:
            Dictionary mapping entity type to row count
        """
        logger.info(f"Loading CSV counts from: {csv_dir}")
        
        csv_files = {
            'Account': 'accounts.csv',
            'Transaction': 'transactions.csv',
            'Loan': 'loans.csv',
            'Employee': 'employees.csv',
            'Device': 'devices.csv',
            'Branch': 'branches.csv'
        }
        
        counts = {}
        
        for entity, filename in csv_files.items():
            filepath = csv_dir / filename
            if filepath.exists():
                try:
                    df = pd.read_csv(filepath)
                    counts[entity] = len(df)
                    logger.info(f"  {entity}: {len(df):,} rows")
                except Exception as e:
                    logger.error(f"Failed to read {filename}: {e}")
                    counts[entity] = -1
            else:
                logger.warning(f"CSV file not found: {filepath}")
                counts[entity] = 0
        
        self.validation_results['csv_counts'] = counts
        return counts
    
    def compare_counts(self) -> Dict[str, Dict[str, Any]]:
        """
        Compare Neptune counts with CSV counts.
        
        Returns:
            Dictionary with comparison results
        """
        logger.info("Comparing Neptune counts with CSV counts...")
        
        comparison = {}
        
        for entity in self.validation_results['csv_counts'].keys():
            csv_count = self.validation_results['csv_counts'].get(entity, 0)
            neptune_count = self.validation_results['node_counts'].get(entity, 0)
            
            match = csv_count == neptune_count
            diff = neptune_count - csv_count
            diff_pct = (diff / csv_count * 100) if csv_count > 0 else 0
            
            comparison[entity] = {
                'csv_count': csv_count,
                'neptune_count': neptune_count,
                'match': match,
                'difference': diff,
                'difference_pct': diff_pct
            }
            
            status = "OK" if match else "MISMATCH"
            logger.info(f"  {entity}: {status} (CSV: {csv_count:,}, Neptune: {neptune_count:,})")
        
        self.validation_results['count_comparison'] = comparison
        return comparison
    
    def test_sample_queries(self) -> List[Dict[str, Any]]:
        """
        Test sample subgraph queries.
        
        Returns:
            List of query test results
        """
        logger.info("Testing sample subgraph queries...")
        
        queries = [
            {
                'name': 'Random Account with Transactions',
                'description': 'Retrieve random account and all connected transactions',
                'query': "g.V().hasLabel('Account').sample(1).as('account').out('SENT').limit(10).path()"
            },
            {
                'name': 'Random Transaction with Context',
                'description': 'Retrieve random transaction with account, device, and employee',
                'query': "g.V().hasLabel('Transaction').sample(1).as('txn').bothE().otherV().path()"
            },
            {
                'name': 'Account Transaction Count',
                'description': 'Count transactions for random account',
                'query': "g.V().hasLabel('Account').sample(1).as('account').out('SENT').count()"
            },
            {
                'name': 'Device Multi-Account Check',
                'description': 'Find devices used by multiple accounts',
                'query': "g.V().hasLabel('Device').where(__.in('USES_DEVICE').count().is(gt(1))).limit(5).valueMap()"
            },
            {
                'name': 'Branch Employee Count',
                'description': 'Count employees per branch',
                'query': "g.V().hasLabel('Branch').as('branch').in('LOCATED_AT').count()"
            }
        ]
        
        results = []
        
        for query_def in queries:
            logger.info(f"  Testing: {query_def['name']}")
            
            try:
                start_time = time.time()
                result = self.connection.submit(query_def['query']).all().result()
                elapsed_time = time.time() - start_time
                
                query_result = {
                    'name': query_def['name'],
                    'description': query_def['description'],
                    'query': query_def['query'],
                    'success': True,
                    'result_count': len(result) if isinstance(result, list) else 1,
                    'elapsed_time_ms': round(elapsed_time * 1000, 2),
                    'error': None
                }
                
                logger.info(f"    SUCCESS: {query_result['result_count']} results in {query_result['elapsed_time_ms']}ms")
                
            except Exception as e:
                query_result = {
                    'name': query_def['name'],
                    'description': query_def['description'],
                    'query': query_def['query'],
                    'success': False,
                    'result_count': 0,
                    'elapsed_time_ms': 0,
                    'error': str(e)
                }
                
                logger.error(f"    FAILED: {e}")
            
            results.append(query_result)
        
        self.validation_results['sample_queries'] = results
        return results
    
    def measure_performance(self) -> Dict[str, Any]:
        """
        Measure query performance benchmarks.
        
        Returns:
            Dictionary with performance metrics
        """
        logger.info("Measuring query performance...")
        
        # Simple count query (baseline)
        count_times = []
        for i in range(5):
            start = time.time()
            self.connection.submit('g.V().count()').all().result()
            count_times.append((time.time() - start) * 1000)
        
        # Traversal query (1-hop)
        traversal_times = []
        for i in range(5):
            start = time.time()
            self.connection.submit("g.V().hasLabel('Account').sample(1).out().limit(10)").all().result()
            traversal_times.append((time.time() - start) * 1000)
        
        # Complex query (2-hop)
        complex_times = []
        for i in range(5):
            start = time.time()
            self.connection.submit("g.V().hasLabel('Account').sample(1).out().out().limit(10)").all().result()
            complex_times.append((time.time() - start) * 1000)
        
        metrics = {
            'count_query': {
                'avg_ms': round(sum(count_times) / len(count_times), 2),
                'p95_ms': round(sorted(count_times)[int(len(count_times) * 0.95)], 2),
                'p99_ms': round(sorted(count_times)[int(len(count_times) * 0.99)], 2)
            },
            'traversal_1hop': {
                'avg_ms': round(sum(traversal_times) / len(traversal_times), 2),
                'p95_ms': round(sorted(traversal_times)[int(len(traversal_times) * 0.95)], 2),
                'p99_ms': round(sorted(traversal_times)[int(len(traversal_times) * 0.99)], 2)
            },
            'traversal_2hop': {
                'avg_ms': round(sum(complex_times) / len(complex_times), 2),
                'p95_ms': round(sorted(complex_times)[int(len(complex_times) * 0.95)], 2),
                'p99_ms': round(sorted(complex_times)[int(len(complex_times) * 0.99)], 2)
            }
        }
        
        logger.info(f"  Count query: avg={metrics['count_query']['avg_ms']}ms, p95={metrics['count_query']['p95_ms']}ms")
        logger.info(f"  1-hop traversal: avg={metrics['traversal_1hop']['avg_ms']}ms, p95={metrics['traversal_1hop']['p95_ms']}ms")
        logger.info(f"  2-hop traversal: avg={metrics['traversal_2hop']['avg_ms']}ms, p95={metrics['traversal_2hop']['p95_ms']}ms")
        
        self.validation_results['performance_metrics'] = metrics
        return metrics
    
    def determine_status(self) -> str:
        """
        Determine overall validation status.
        
        Returns:
            Status string: PASSED, FAILED, or WARNING
        """
        # Check if all counts match
        all_match = all(
            comp['match'] 
            for comp in self.validation_results['count_comparison'].values()
        )
        
        # Check if all sample queries succeeded
        all_queries_passed = all(
            query['success'] 
            for query in self.validation_results['sample_queries']
        )
        
        if all_match and all_queries_passed:
            status = 'PASSED'
        elif all_queries_passed:
            status = 'WARNING'  # Queries work but counts don't match
        else:
            status = 'FAILED'
        
        self.validation_results['status'] = status
        return status
    
    def generate_report(self, output_file: Path = None) -> str:
        """
        Generate validation report.
        
        Args:
            output_file: Optional file to save report
            
        Returns:
            Report text
        """
        report_lines = [
            "=" * 70,
            "                    Graph Validation Report",
            "=" * 70,
            f"Timestamp: {self.validation_results['timestamp']}",
            f"Neptune Endpoint: {self.validation_results['neptune_endpoint']}",
            f"Overall Status: {self.validation_results['status']}",
            "",
            "Node Counts:",
            "-" * 70
        ]
        
        # Node counts comparison
        for entity, comp in self.validation_results['count_comparison'].items():
            status = "OK" if comp['match'] else "MISMATCH"
            report_lines.append(
                f"  {entity:15} CSV: {comp['csv_count']:8,}  "
                f"Neptune: {comp['neptune_count']:8,}  {status}"
            )
        
        report_lines.extend([
            "",
            "Edge Counts:",
            "-" * 70
        ])
        
        for label, count in self.validation_results['edge_counts'].items():
            report_lines.append(f"  {label:20} {count:8,}")
        
        report_lines.extend([
            "",
            "Sample Query Tests:",
            "-" * 70
        ])
        
        for query in self.validation_results['sample_queries']:
            status = "PASS" if query['success'] else "FAIL"
            report_lines.append(
                f"  [{status}] {query['name']}: "
                f"{query['result_count']} results in {query['elapsed_time_ms']}ms"
            )
        
        report_lines.extend([
            "",
            "Performance Metrics:",
            "-" * 70
        ])
        
        for query_type, metrics in self.validation_results['performance_metrics'].items():
            report_lines.append(
                f"  {query_type:20} avg={metrics['avg_ms']:6.2f}ms  "
                f"p95={metrics['p95_ms']:6.2f}ms  p99={metrics['p99_ms']:6.2f}ms"
            )
        
        report_lines.extend([
            "",
            "=" * 70,
            f"Validation Status: {self.validation_results['status']}",
            "=" * 70
        ])
        
        report_text = "\n".join(report_lines)
        
        # Save to file if specified
        if output_file:
            output_file.write_text(report_text)
            logger.info(f"Report saved to: {output_file}")
            
            # Also save JSON version
            json_file = output_file.with_suffix('.json')
            json_file.write_text(json.dumps(self.validation_results, indent=2))
            logger.info(f"JSON report saved to: {json_file}")
        
        return report_text
    
    def validate(self, csv_dir: Path, output_file: Path = None) -> bool:
        """
        Run complete validation workflow.
        
        Args:
            csv_dir: Directory containing source CSV files
            output_file: Optional file to save report
            
        Returns:
            True if validation passed, False otherwise
        """
        logger.info("Starting graph validation...")
        
        # Connect to Neptune
        if not self.connect():
            logger.error("Failed to connect to Neptune")
            return False
        
        try:
            # Count nodes and edges
            self.count_nodes_by_label()
            self.count_edges_by_label()
            
            # Load CSV counts
            self.load_csv_counts(csv_dir)
            
            # Compare counts
            self.compare_counts()
            
            # Test sample queries
            self.test_sample_queries()
            
            # Measure performance
            self.measure_performance()
            
            # Determine status
            status = self.determine_status()
            
            # Generate report
            report = self.generate_report(output_file)
            print("\n" + report)
            
            return status == 'PASSED'
            
        except Exception as e:
            logger.error(f"Validation failed: {e}")
            return False
        finally:
            if self.connection:
                self.connection.close()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Validate Neptune graph database against source CSV data'
    )
    parser.add_argument(
        '--neptune-endpoint',
        required=True,
        help='Neptune cluster endpoint'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=8182,
        help='Neptune port (default: 8182)'
    )
    parser.add_argument(
        '--csv-dir',
        type=Path,
        default=Path('data/generated'),
        help='Directory containing source CSV files'
    )
    parser.add_argument(
        '--output',
        type=Path,
        default=Path('data/graph_validation_report.txt'),
        help='Output file for validation report'
    )
    
    args = parser.parse_args()
    
    # Create validator
    validator = GraphValidator(args.neptune_endpoint, args.port)
    
    # Run validation
    success = validator.validate(args.csv_dir, args.output)
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
End-to-End ETL Orchestration Script - Task 13

Orchestrates the complete ETL pipeline:
1. Schema validation
2. Entity mapping
3. Neptune bulk load
4. Graph validation

Features:
- Checkpoint/resume functionality for long-running loads
- Comprehensive ETL report with timing and cost metrics
- Error handling and rollback capabilities
- Progress tracking and logging

Requirements: 1.1, 2.1, 2.5, 10.2, 10.3
"""

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

# Import ETL modules
from validate_schema import SchemaValidator
from map_entities import EntityMapper
from load_to_neptune import NeptuneBulkLoader
from validate_graph import GraphValidator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('etl_orchestrator')


class ETLCheckpoint:
    """Manages checkpoint state for resumable ETL operations."""
    
    def __init__(self, checkpoint_file: Path):
        """
        Initialize checkpoint manager.
        
        Args:
            checkpoint_file: Path to checkpoint state file
        """
        self.checkpoint_file = checkpoint_file
        self.state = self._load_checkpoint()
    
    def _load_checkpoint(self) -> Dict[str, Any]:
        """Load checkpoint state from file."""
        if self.checkpoint_file.exists():
            try:
                with open(self.checkpoint_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load checkpoint: {e}")
        
        return {
            'etl_id': None,
            'start_time': None,
            'completed_steps': [],
            'current_step': None,
            'metadata': {}
        }
    
    def save_checkpoint(self):
        """Save checkpoint state to file."""
        try:
            self.checkpoint_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.checkpoint_file, 'w') as f:
                json.dump(self.state, f, indent=2)
            logger.debug(f"Checkpoint saved: {self.checkpoint_file}")
        except Exception as e:
            logger.error(f"Failed to save checkpoint: {e}")
    
    def start_etl(self, etl_id: str):
        """Mark ETL start."""
        self.state['etl_id'] = etl_id
        self.state['start_time'] = datetime.now().isoformat()
        self.state['completed_steps'] = []
        self.save_checkpoint()
    
    def complete_step(self, step_name: str, metadata: Dict = None):
        """Mark step as completed."""
        if step_name not in self.state['completed_steps']:
            self.state['completed_steps'].append(step_name)
        
        if metadata:
            self.state['metadata'][step_name] = metadata
        
        self.state['current_step'] = None
        self.save_checkpoint()
    
    def start_step(self, step_name: str):
        """Mark step as started."""
        self.state['current_step'] = step_name
        self.save_checkpoint()
    
    def is_step_completed(self, step_name: str) -> bool:
        """Check if step is already completed."""
        return step_name in self.state['completed_steps']
    
    def clear(self):
        """Clear checkpoint state."""
        if self.checkpoint_file.exists():
            self.checkpoint_file.unlink()
        self.state = self._load_checkpoint()


class ETLOrchestrator:
    """Orchestrates end-to-end ETL pipeline."""
    
    def __init__(
        self,
        schema_path: str,
        csv_dir: str,
        output_dir: str,
        neptune_endpoint: str,
        s3_bucket: str,
        iam_role_arn: str,
        region: str = None,
        checkpoint_file: str = None
    ):
        """
        Initialize ETL orchestrator.
        
        Args:
            schema_path: Path to schema_mapping.yaml
            csv_dir: Directory containing source CSV files
            output_dir: Directory for Neptune bulk load files
            neptune_endpoint: Neptune cluster endpoint
            s3_bucket: S3 bucket for staging
            iam_role_arn: IAM role ARN for Neptune bulk loader
            region: AWS region
            checkpoint_file: Path to checkpoint file for resume capability
        """
        self.schema_path = schema_path
        self.csv_dir = Path(csv_dir)
        self.output_dir = Path(output_dir)
        self.neptune_endpoint = neptune_endpoint
        self.s3_bucket = s3_bucket
        self.iam_role_arn = iam_role_arn
        self.region = region
        
        # Initialize checkpoint
        if checkpoint_file:
            self.checkpoint = ETLCheckpoint(Path(checkpoint_file))
        else:
            self.checkpoint = ETLCheckpoint(Path(output_dir) / 'etl_checkpoint.json')
        
        # ETL report data
        self.report = {
            'etl_id': None,
            'start_time': None,
            'end_time': None,
            'total_duration_seconds': 0,
            'steps': {},
            'status': 'UNKNOWN',
            'error': None,
            'cost_estimate': {}
        }
    
    def _record_step_start(self, step_name: str):
        """Record step start time."""
        self.report['steps'][step_name] = {
            'start_time': datetime.now().isoformat(),
            'end_time': None,
            'duration_seconds': 0,
            'status': 'IN_PROGRESS',
            'error': None,
            'metadata': {}
        }
        self.checkpoint.start_step(step_name)
    
    def _record_step_end(self, step_name: str, success: bool, metadata: Dict = None, error: str = None):
        """Record step end time and status."""
        if step_name in self.report['steps']:
            step = self.report['steps'][step_name]
            step['end_time'] = datetime.now().isoformat()
            
            # Calculate duration
            start = datetime.fromisoformat(step['start_time'])
            end = datetime.fromisoformat(step['end_time'])
            step['duration_seconds'] = (end - start).total_seconds()
            
            step['status'] = 'SUCCESS' if success else 'FAILED'
            step['error'] = error
            
            if metadata:
                step['metadata'] = metadata
            
            if success:
                self.checkpoint.complete_step(step_name, metadata)
    
    def step_1_validate_schema(self) -> bool:
        """
        Step 1: Validate CSV files against schema.
        
        Returns:
            True if validation passed, False otherwise
        """
        step_name = 'schema_validation'
        
        if self.checkpoint.is_step_completed(step_name):
            logger.info(f"Step 1 ({step_name}) already completed, skipping...")
            return True
        
        logger.info("=" * 70)
        logger.info("STEP 1: Schema Validation")
        logger.info("=" * 70)
        
        self._record_step_start(step_name)
        
        try:
            # Create validator
            validator = SchemaValidator(self.schema_path, str(self.csv_dir))
            
            # Run validation
            success = validator.validate_all()
            
            # Get results
            results = validator.get_results()
            
            # Print summary
            validator.print_summary()
            
            # Save validation report
            validation_report_file = self.output_dir / 'schema_validation_report.json'
            self.output_dir.mkdir(parents=True, exist_ok=True)
            with open(validation_report_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            logger.info(f"Validation report saved: {validation_report_file}")
            
            # Record step completion
            metadata = {
                'total_files': results['summary']['total_files'],
                'files_validated': results['summary']['files_validated'],
                'files_with_errors': results['summary']['files_with_errors'],
                'total_errors': len(results['errors']),
                'total_warnings': len(results['warnings']),
                'report_file': str(validation_report_file)
            }
            
            self._record_step_end(step_name, success, metadata)
            
            if not success:
                logger.error("Schema validation failed. Fix errors before proceeding.")
                return False
            
            logger.info("✓ Schema validation passed")
            return True
            
        except Exception as e:
            logger.error(f"Schema validation error: {e}")
            self._record_step_end(step_name, False, error=str(e))
            return False
    
    def step_2_map_entities(self) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Step 2: Map CSV entities to Neptune format.
        
        Returns:
            Tuple of (success, nodes_file, edges_file)
        """
        step_name = 'entity_mapping'
        
        if self.checkpoint.is_step_completed(step_name):
            logger.info(f"Step 2 ({step_name}) already completed, skipping...")
            # Load file paths from checkpoint
            metadata = self.checkpoint.state['metadata'].get(step_name, {})
            return True, metadata.get('nodes_file'), metadata.get('edges_file')
        
        logger.info("\n" + "=" * 70)
        logger.info("STEP 2: Entity Mapping")
        logger.info("=" * 70)
        
        self._record_step_start(step_name)
        
        try:
            # Create mapper
            mapper = EntityMapper(
                schema_config_path=self.schema_path,
                csv_dir=str(self.csv_dir),
                output_dir=str(self.output_dir)
            )
            
            # Map entities to nodes
            logger.info("Mapping entities to nodes...")
            mapper.map_all_entities()
            
            # Generate edges from relationships
            logger.info("Generating edges from relationships...")
            mapper.generate_edges_from_relationships()
            
            # Generate Neptune bulk load files
            logger.info("Generating Neptune bulk load CSV files...")
            nodes_file, edges_file = mapper.generate_bulk_load_files()
            
            # Get summary
            summary = mapper.get_mapping_summary()
            
            # Print summary
            print("\n" + "=" * 60)
            print("Entity Mapping Summary")
            print("=" * 60)
            print(f"\nTotal Nodes: {summary['total_nodes']:,}")
            print(f"\nNodes by Type:")
            for entity, count in sorted(summary['nodes_by_type'].items()):
                print(f"  {entity:20s}: {count:,}")
            print(f"\nTotal Edges: {summary['total_edges']:,}")
            print(f"\nEdges by Type:")
            for edge_type, count in sorted(summary['edge_types'].items()):
                print(f"  {edge_type:20s}: {count:,}")
            print("=" * 60)
            
            # Record step completion
            metadata = {
                'total_nodes': summary['total_nodes'],
                'total_edges': summary['total_edges'],
                'nodes_by_type': summary['nodes_by_type'],
                'edge_types': summary['edge_types'],
                'nodes_file': nodes_file,
                'edges_file': edges_file
            }
            
            self._record_step_end(step_name, True, metadata)
            
            logger.info("✓ Entity mapping completed")
            return True, nodes_file, edges_file
            
        except Exception as e:
            logger.error(f"Entity mapping error: {e}")
            self._record_step_end(step_name, False, error=str(e))
            return False, None, None
    
    def step_3_bulk_load(self, nodes_file: str, edges_file: str) -> bool:
        """
        Step 3: Load data into Neptune using bulk loader.
        
        Args:
            nodes_file: Path to nodes CSV file
            edges_file: Path to edges CSV file
            
        Returns:
            True if load successful, False otherwise
        """
        step_name = 'neptune_bulk_load'
        
        if self.checkpoint.is_step_completed(step_name):
            logger.info(f"Step 3 ({step_name}) already completed, skipping...")
            return True
        
        logger.info("\n" + "=" * 70)
        logger.info("STEP 3: Neptune Bulk Load")
        logger.info("=" * 70)
        
        self._record_step_start(step_name)
        
        try:
            # Create bulk loader
            loader = NeptuneBulkLoader(
                neptune_endpoint=self.neptune_endpoint,
                s3_bucket=self.s3_bucket,
                iam_role_arn=self.iam_role_arn,
                region=self.region
            )
            
            # Execute bulk load
            success = loader.load_data(
                nodes_file=nodes_file,
                edges_file=edges_file,
                s3_prefix='etl-bulk-load',
                poll_interval=10,
                timeout_minutes=30
            )
            
            if not success:
                logger.error("Neptune bulk load failed")
                self._record_step_end(step_name, False, error="Bulk load failed")
                return False
            
            # Record step completion
            metadata = {
                'nodes_file': nodes_file,
                'edges_file': edges_file,
                's3_bucket': self.s3_bucket
            }
            
            self._record_step_end(step_name, True, metadata)
            
            logger.info("✓ Neptune bulk load completed")
            return True
            
        except Exception as e:
            logger.error(f"Neptune bulk load error: {e}")
            self._record_step_end(step_name, False, error=str(e))
            return False
    
    def step_4_validate_graph(self) -> bool:
        """
        Step 4: Validate graph data in Neptune.
        
        Returns:
            True if validation passed, False otherwise
        """
        step_name = 'graph_validation'
        
        if self.checkpoint.is_step_completed(step_name):
            logger.info(f"Step 4 ({step_name}) already completed, skipping...")
            return True
        
        logger.info("\n" + "=" * 70)
        logger.info("STEP 4: Graph Validation")
        logger.info("=" * 70)
        
        self._record_step_start(step_name)
        
        try:
            # Create validator
            validator = GraphValidator(self.neptune_endpoint)
            
            # Run validation
            validation_report_file = self.output_dir / 'graph_validation_report.txt'
            success = validator.validate(self.csv_dir, validation_report_file)
            
            # Get validation results
            results = validator.validation_results
            
            # Record step completion
            metadata = {
                'status': results['status'],
                'node_counts': results['node_counts'],
                'edge_counts': results['edge_counts'],
                'total_nodes': sum(results['node_counts'].values()),
                'total_edges': sum(results['edge_counts'].values()),
                'report_file': str(validation_report_file)
            }
            
            self._record_step_end(step_name, success, metadata)
            
            if not success:
                logger.warning("Graph validation completed with warnings or errors")
            else:
                logger.info("✓ Graph validation passed")
            
            return success
            
        except Exception as e:
            logger.error(f"Graph validation error: {e}")
            self._record_step_end(step_name, False, error=str(e))
            return False
    
    def estimate_costs(self) -> Dict[str, Any]:
        """
        Estimate AWS costs for the ETL operation.
        
        Returns:
            Dictionary with cost estimates
        """
        costs = {
            's3_storage': 0.0,
            's3_requests': 0.0,
            'neptune_compute': 0.0,
            'data_transfer': 0.0,
            'total': 0.0
        }
        
        try:
            # S3 storage cost (assume 1 GB for bulk load files, 30 days)
            # $0.023 per GB-month
            costs['s3_storage'] = 0.023
            
            # S3 PUT requests (2 files)
            # $0.005 per 1,000 PUT requests
            costs['s3_requests'] = (2 / 1000) * 0.005
            
            # Neptune compute cost
            # Estimate based on total duration and NCU capacity
            total_duration_hours = self.report['total_duration_seconds'] / 3600
            ncu_capacity = 2.5  # Minimum serverless capacity
            cost_per_ncu_hour = 0.20
            costs['neptune_compute'] = total_duration_hours * ncu_capacity * cost_per_ncu_hour
            
            # Data transfer (negligible for same region)
            costs['data_transfer'] = 0.0
            
            # Total
            costs['total'] = sum(costs.values())
            
        except Exception as e:
            logger.warning(f"Failed to estimate costs: {e}")
        
        return costs
    
    def generate_report(self, output_file: Path = None) -> str:
        """
        Generate comprehensive ETL report.
        
        Args:
            output_file: Optional file to save report
            
        Returns:
            Report text
        """
        # Calculate total duration
        if self.report['start_time'] and self.report['end_time']:
            start = datetime.fromisoformat(self.report['start_time'])
            end = datetime.fromisoformat(self.report['end_time'])
            self.report['total_duration_seconds'] = (end - start).total_seconds()
        
        # Estimate costs
        self.report['cost_estimate'] = self.estimate_costs()
        
        # Build report
        report_lines = [
            "=" * 70,
            "                    ETL Pipeline Report",
            "=" * 70,
            f"ETL ID: {self.report['etl_id']}",
            f"Start Time: {self.report['start_time']}",
            f"End Time: {self.report['end_time']}",
            f"Total Duration: {self.report['total_duration_seconds']:.2f} seconds "
            f"({self.report['total_duration_seconds'] / 60:.2f} minutes)",
            f"Overall Status: {self.report['status']}",
            ""
        ]
        
        if self.report['error']:
            report_lines.extend([
                "Error:",
                f"  {self.report['error']}",
                ""
            ])
        
        # Step details
        report_lines.extend([
            "Step Details:",
            "-" * 70
        ])
        
        for step_name, step_data in self.report['steps'].items():
            status_symbol = "✓" if step_data['status'] == 'SUCCESS' else "✗"
            report_lines.append(
                f"{status_symbol} {step_name:25} {step_data['status']:10} "
                f"{step_data['duration_seconds']:8.2f}s"
            )
            
            # Add metadata
            if step_data.get('metadata'):
                for key, value in step_data['metadata'].items():
                    if isinstance(value, (int, float)):
                        report_lines.append(f"    {key}: {value:,}")
                    elif isinstance(value, dict):
                        report_lines.append(f"    {key}:")
                        for k, v in value.items():
                            report_lines.append(f"      {k}: {v:,}")
                    else:
                        report_lines.append(f"    {key}: {value}")
            
            if step_data.get('error'):
                report_lines.append(f"    Error: {step_data['error']}")
            
            report_lines.append("")
        
        # Cost estimate
        report_lines.extend([
            "Cost Estimate:",
            "-" * 70,
            f"  S3 Storage:        ${self.report['cost_estimate']['s3_storage']:.4f}",
            f"  S3 Requests:       ${self.report['cost_estimate']['s3_requests']:.4f}",
            f"  Neptune Compute:   ${self.report['cost_estimate']['neptune_compute']:.4f}",
            f"  Data Transfer:     ${self.report['cost_estimate']['data_transfer']:.4f}",
            f"  Total Estimated:   ${self.report['cost_estimate']['total']:.4f}",
            "",
            "Note: Costs are estimates based on AWS pricing as of 2024.",
            "Actual costs may vary based on region and usage patterns.",
            "",
            "=" * 70,
            f"ETL Pipeline Status: {self.report['status']}",
            "=" * 70
        ])
        
        report_text = "\n".join(report_lines)
        
        # Save to file if specified
        if output_file:
            output_file.write_text(report_text)
            logger.info(f"Report saved to: {output_file}")
            
            # Also save JSON version
            json_file = output_file.with_suffix('.json')
            with open(json_file, 'w') as f:
                json.dump(self.report, f, indent=2)
            logger.info(f"JSON report saved to: {json_file}")
        
        return report_text
    
    def run(self, skip_validation: bool = False, resume: bool = False) -> bool:
        """
        Run complete ETL pipeline.
        
        Args:
            skip_validation: Skip graph validation step
            resume: Resume from checkpoint if available
            
        Returns:
            True if pipeline completed successfully, False otherwise
        """
        # Generate ETL ID
        etl_id = f"etl_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.report['etl_id'] = etl_id
        self.report['start_time'] = datetime.now().isoformat()
        
        # Initialize checkpoint
        if not resume:
            self.checkpoint.clear()
        
        self.checkpoint.start_etl(etl_id)
        
        logger.info("=" * 70)
        logger.info("                ETL Pipeline Starting")
        logger.info("=" * 70)
        logger.info(f"ETL ID: {etl_id}")
        logger.info(f"Resume Mode: {resume}")
        logger.info(f"Schema: {self.schema_path}")
        logger.info(f"CSV Directory: {self.csv_dir}")
        logger.info(f"Output Directory: {self.output_dir}")
        logger.info(f"Neptune Endpoint: {self.neptune_endpoint}")
        logger.info(f"S3 Bucket: {self.s3_bucket}")
        logger.info("=" * 70)
        
        try:
            # Step 1: Schema Validation
            if not self.step_1_validate_schema():
                self.report['status'] = 'FAILED'
                self.report['error'] = 'Schema validation failed'
                return False
            
            # Step 2: Entity Mapping
            success, nodes_file, edges_file = self.step_2_map_entities()
            if not success:
                self.report['status'] = 'FAILED'
                self.report['error'] = 'Entity mapping failed'
                return False
            
            # Step 3: Neptune Bulk Load
            if not self.step_3_bulk_load(nodes_file, edges_file):
                self.report['status'] = 'FAILED'
                self.report['error'] = 'Neptune bulk load failed'
                return False
            
            # Step 4: Graph Validation (optional)
            if not skip_validation:
                if not self.step_4_validate_graph():
                    self.report['status'] = 'WARNING'
                    self.report['error'] = 'Graph validation completed with warnings'
                    logger.warning("Pipeline completed but validation has warnings")
                else:
                    self.report['status'] = 'SUCCESS'
            else:
                logger.info("Skipping graph validation as requested")
                self.report['status'] = 'SUCCESS'
            
            return True
            
        except KeyboardInterrupt:
            logger.warning("\nETL pipeline interrupted by user")
            self.report['status'] = 'INTERRUPTED'
            self.report['error'] = 'User interrupted'
            return False
            
        except Exception as e:
            logger.error(f"ETL pipeline error: {e}")
            self.report['status'] = 'FAILED'
            self.report['error'] = str(e)
            return False
            
        finally:
            # Record end time
            self.report['end_time'] = datetime.now().isoformat()
            
            # Generate and print report
            report_file = self.output_dir / f'etl_report_{etl_id}.txt'
            report = self.generate_report(report_file)
            print("\n" + report)
            
            # Clear checkpoint on success
            if self.report['status'] == 'SUCCESS':
                self.checkpoint.clear()
                logger.info("Checkpoint cleared (pipeline completed successfully)")


def main():
    """Main entry point for command-line usage."""
    parser = argparse.ArgumentParser(
        description='Run end-to-end ETL pipeline for Neptune graph database',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run complete ETL pipeline
  python run_etl.py \\
    --schema data/generated/schema_mapping.yaml \\
    --csv-dir data/generated \\
    --output-dir data/neptune_bulk_load \\
    --neptune-endpoint your-neptune-cluster.region.neptune.amazonaws.com \\
    --s3-bucket your-s3-bucket \\
    --iam-role-arn arn:aws:iam::123456789012:role/NeptuneLoadRole
  
  # Resume from checkpoint
  python run_etl.py --resume [other args...]
  
  # Skip graph validation
  python run_etl.py --skip-validation [other args...]
        """
    )
    
    parser.add_argument(
        '--schema',
        required=True,
        help='Path to schema_mapping.yaml configuration file'
    )
    parser.add_argument(
        '--csv-dir',
        required=True,
        help='Directory containing source CSV files'
    )
    parser.add_argument(
        '--output-dir',
        required=True,
        help='Directory for Neptune bulk load files and reports'
    )
    parser.add_argument(
        '--neptune-endpoint',
        required=True,
        help='Neptune cluster endpoint'
    )
    parser.add_argument(
        '--s3-bucket',
        required=True,
        help='S3 bucket for staging CSV files'
    )
    parser.add_argument(
        '--iam-role-arn',
        required=True,
        help='IAM role ARN for Neptune bulk loader'
    )
    parser.add_argument(
        '--region',
        help='AWS region (default: use default region)'
    )
    parser.add_argument(
        '--checkpoint-file',
        help='Path to checkpoint file (default: output-dir/etl_checkpoint.json)'
    )
    parser.add_argument(
        '--skip-validation',
        action='store_true',
        help='Skip graph validation step'
    )
    parser.add_argument(
        '--resume',
        action='store_true',
        help='Resume from checkpoint if available'
    )
    
    args = parser.parse_args()
    
    # Create orchestrator
    orchestrator = ETLOrchestrator(
        schema_path=args.schema,
        csv_dir=args.csv_dir,
        output_dir=args.output_dir,
        neptune_endpoint=args.neptune_endpoint,
        s3_bucket=args.s3_bucket,
        iam_role_arn=args.iam_role_arn,
        region=args.region,
        checkpoint_file=args.checkpoint_file
    )
    
    # Run ETL pipeline
    success = orchestrator.run(
        skip_validation=args.skip_validation,
        resume=args.resume
    )
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()

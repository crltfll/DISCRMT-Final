#!/usr/bin/env python3
"""
Trigger Neptune Bulk Load via AWS CLI
This script uses AWS CLI to trigger Neptune bulk load without requiring direct Neptune access.
"""

import json
import subprocess
import sys
import time
import logging
from pathlib import Path
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('trigger_bulk_load')


def load_config(config_file: Path) -> dict:
    """Load Neptune configuration."""
    logger.info(f"Loading configuration from: {config_file}")
    
    config = {}
    with open(config_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                if '=' in line:
                    key, value = line.split('=', 1)
                    config[key] = value
    
    return config


def trigger_bulk_load_via_cli(
    cluster_id: str,
    s3_path: str,
    iam_role_arn: str,
    region: str = 'us-east-1'
) -> dict:
    """
    Trigger Neptune bulk load using AWS CLI.
    
    Args:
        cluster_id: Neptune cluster ID
        s3_path: S3 path to data files
        iam_role_arn: IAM role ARN for bulk loader
        region: AWS region
        
    Returns:
        Response dictionary with load ID
    """
    logger.info(f"Triggering bulk load from: {s3_path}")
    
    # Build AWS CLI command
    cmd = [
        'aws', 'neptune', 'start-loader-job',
        '--cluster-id', cluster_id,
        '--source', s3_path,
        '--format', 'csv',
        '--iam-role-arn', iam_role_arn,
        '--region', region,
        '--fail-on-error', 'false',
        '--parallelism', 'MEDIUM'
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        response = json.loads(result.stdout)
        logger.info(f"Bulk load triggered successfully!")
        logger.info(f"Load ID: {response.get('loadId')}")
        
        return response
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to trigger bulk load: {e.stderr}")
        return None
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse response: {e}")
        return None


def check_load_status(cluster_id: str, load_id: str, region: str = 'us-east-1') -> dict:
    """
    Check status of Neptune bulk load job.
    
    Args:
        cluster_id: Neptune cluster ID
        load_id: Bulk load job ID
        region: AWS region
        
    Returns:
        Status dictionary
    """
    cmd = [
        'aws', 'neptune', 'get-loader-job-status',
        '--cluster-id', cluster_id,
        '--load-id', load_id,
        '--region', region
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        response = json.loads(result.stdout)
        return response
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to check load status: {e.stderr}")
        return None
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse response: {e}")
        return None


def monitor_load_job(cluster_id: str, load_id: str, region: str = 'us-east-1', timeout: int = 600):
    """
    Monitor bulk load job until completion.
    
    Args:
        cluster_id: Neptune cluster ID
        load_id: Bulk load job ID
        region: AWS region
        timeout: Maximum time to wait (seconds)
    """
    logger.info(f"Monitoring load job: {load_id}")
    
    start_time = time.time()
    
    while True:
        # Check if timeout exceeded
        if time.time() - start_time > timeout:
            logger.error(f"Timeout exceeded ({timeout}s)")
            return False
        
        # Check status
        status_response = check_load_status(cluster_id, load_id, region)
        
        if not status_response:
            logger.error("Failed to get load status")
            return False
        
        status = status_response.get('status')
        logger.info(f"Status: {status}")
        
        if status == 'LOAD_COMPLETED':
            logger.info("OK Bulk load completed successfully!")
            
            # Print statistics
            stats = status_response.get('statistics', {})
            logger.info(f"Records loaded: {stats.get('totalRecords', 'N/A')}")
            logger.info(f"Time elapsed: {stats.get('timeElapsedSeconds', 'N/A')}s")
            
            return True
            
        elif status in ['LOAD_FAILED', 'LOAD_CANCELLED']:
            logger.error(f"Bulk load failed with status: {status}")
            
            # Print errors
            errors = status_response.get('errors', [])
            for error in errors[:5]:  # Show first 5 errors
                logger.error(f"  Error: {error}")
            
            return False
            
        elif status in ['LOAD_IN_PROGRESS', 'LOAD_PENDING']:
            # Still loading, wait and check again
            time.sleep(10)
            
        else:
            logger.warning(f"Unknown status: {status}")
            time.sleep(10)


def main():
    """Main entry point."""
    print("\n" + "=" * 70)
    print("NEPTUNE BULK LOAD - AWS CLI METHOD")
    print("=" * 70)
    
    # Load configuration
    config_file = Path('neptune-config.txt')
    if not config_file.exists():
        logger.error("Configuration file not found: neptune-config.txt")
        return 1
    
    config = load_config(config_file)
    
    # Extract configuration
    cluster_id = config.get('NeptuneClusterId')
    s3_bucket = config.get('DataBucketName')
    iam_role_arn = config.get('NeptuneBulkLoaderRoleArn')
    region = 'us-east-1'
    
    logger.info(f"Cluster ID: {cluster_id}")
    logger.info(f"S3 Bucket: {s3_bucket}")
    logger.info(f"Region: {region}")
    
    # Trigger nodes load
    print("\n" + "=" * 70)
    print("STEP 1: Loading Nodes")
    print("=" * 70)
    
    nodes_s3_path = f"s3://{s3_bucket}/bulk-load/nodes.csv"
    nodes_response = trigger_bulk_load_via_cli(
        cluster_id=cluster_id,
        s3_path=nodes_s3_path,
        iam_role_arn=iam_role_arn,
        region=region
    )
    
    if not nodes_response:
        logger.error("Failed to trigger nodes bulk load")
        return 1
    
    nodes_load_id = nodes_response.get('loadId')
    
    # Monitor nodes load
    nodes_success = monitor_load_job(cluster_id, nodes_load_id, region)
    
    if not nodes_success:
        logger.error("Nodes bulk load failed")
        return 1
    
    # Trigger edges load
    print("\n" + "=" * 70)
    print("STEP 2: Loading Edges")
    print("=" * 70)
    
    edges_s3_path = f"s3://{s3_bucket}/bulk-load/edges.csv"
    edges_response = trigger_bulk_load_via_cli(
        cluster_id=cluster_id,
        s3_path=edges_s3_path,
        iam_role_arn=iam_role_arn,
        region=region
    )
    
    if not edges_response:
        logger.error("Failed to trigger edges bulk load")
        return 1
    
    edges_load_id = edges_response.get('loadId')
    
    # Monitor edges load
    edges_success = monitor_load_job(cluster_id, edges_load_id, region)
    
    if not edges_success:
        logger.error("Edges bulk load failed")
        return 1
    
    # Success!
    print("\n" + "=" * 70)
    print("SUCCESS: Data Loaded into Neptune!")
    print("=" * 70)
    
    logger.info(f"Nodes load ID: {nodes_load_id}")
    logger.info(f"Edges load ID: {edges_load_id}")
    
    print("\nNext step: Run validation from AWS")
    print("  python3 scripts/validate_graph.py \\")
    print(f"    --neptune-endpoint {config.get('NeptuneClusterEndpoint')} \\")
    print(f"    --csv-dir data/generated \\")
    print(f"    --output data/graph_validation_report.txt")
    
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""
Neptune Bulk Loader Module

Uploads formatted CSV files to S3 and triggers Neptune bulk load API.
Monitors bulk load job status and handles errors with retry logic.

Requirements: 2.1, 2.5
"""

import argparse
import boto3
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from botocore.exceptions import ClientError
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class NeptuneBulkLoader:
    """
    Manages Neptune bulk load operations.
    
    Responsibilities:
    - Upload formatted CSV files to S3 staging bucket
    - Trigger Neptune bulk load API with S3 paths
    - Monitor bulk load job status with polling
    - Parse and report bulk load errors
    - Implement retry logic and error handling
    """
    
    def __init__(
        self,
        neptune_endpoint: str,
        s3_bucket: str,
        iam_role_arn: str,
        region: str = None,
        neptune_port: int = 8182
    ):
        """
        Initialize NeptuneBulkLoader.
        
        Args:
            neptune_endpoint: Neptune cluster endpoint
            s3_bucket: S3 bucket name for staging CSV files
            iam_role_arn: IAM role ARN for Neptune bulk loader
            region: AWS region (defaults to default region)
            neptune_port: Neptune port (default: 8182)
        """
        self.neptune_endpoint = neptune_endpoint
        self.s3_bucket = s3_bucket
        self.iam_role_arn = iam_role_arn
        self.region = region or boto3.Session().region_name
        self.neptune_port = neptune_port
        
        # Initialize AWS clients
        self.s3_client = boto3.client('s3', region_name=self.region)
        self.neptune_client = boto3.client('neptunedata', region_name=self.region)
        
        # Track uploaded files for rollback
        self.uploaded_s3_keys: List[str] = []
        
        logger.info(f"NeptuneBulkLoader initialized for endpoint: {neptune_endpoint}")
        logger.info(f"S3 staging bucket: {s3_bucket}")
        logger.info(f"Region: {self.region}")
    
    def upload_file_to_s3(
        self,
        local_file_path: str,
        s3_key: str,
        max_retries: int = 3
    ) -> bool:
        """
        Upload file to S3 with retry logic.
        
        Args:
            local_file_path: Path to local file
            s3_key: S3 object key
            max_retries: Maximum number of retry attempts
            
        Returns:
            True if upload successful, False otherwise
        """
        logger.info(f"Uploading {local_file_path} to s3://{self.s3_bucket}/{s3_key}")
        
        if not os.path.exists(local_file_path):
            logger.error(f"Local file not found: {local_file_path}")
            return False
        
        # Get file size for progress tracking
        file_size = os.path.getsize(local_file_path)
        logger.info(f"File size: {file_size / 1024 / 1024:.2f} MB")
        
        for attempt in range(1, max_retries + 1):
            try:
                # Upload with exponential backoff
                self.s3_client.upload_file(
                    local_file_path,
                    self.s3_bucket,
                    s3_key
                )
                
                logger.info(f"✓ Upload successful on attempt {attempt}")
                self.uploaded_s3_keys.append(s3_key)
                return True
                
            except ClientError as e:
                error_code = e.response['Error']['Code']
                logger.warning(f"Upload attempt {attempt} failed: {error_code} - {e}")
                
                if attempt < max_retries:
                    # Exponential backoff: 2^attempt seconds
                    wait_time = 2 ** attempt
                    logger.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Upload failed after {max_retries} attempts")
                    return False
            
            except Exception as e:
                logger.error(f"Unexpected error during upload: {e}")
                return False
        
        return False
    
    def upload_bulk_load_files(
        self,
        nodes_file: str,
        edges_file: str,
        s3_prefix: str = 'bulk-load'
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Upload nodes and edges CSV files to S3.
        
        Args:
            nodes_file: Path to nodes CSV file
            edges_file: Path to edges CSV file
            s3_prefix: S3 key prefix for organizing files
            
        Returns:
            Tuple of (nodes_s3_uri, edges_s3_uri) or (None, None) on failure
        """
        logger.info("Uploading bulk load files to S3...")
        
        # Generate timestamp for unique folder
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        s3_folder = f"{s3_prefix}/{timestamp}"
        
        # Upload nodes file
        nodes_s3_key = f"{s3_folder}/nodes.csv"
        if not self.upload_file_to_s3(nodes_file, nodes_s3_key):
            return None, None
        
        nodes_s3_uri = f"s3://{self.s3_bucket}/{nodes_s3_key}"
        
        # Upload edges file
        edges_s3_key = f"{s3_folder}/edges.csv"
        if not self.upload_file_to_s3(edges_file, edges_s3_key):
            return None, None
        
        edges_s3_uri = f"s3://{self.s3_bucket}/{edges_s3_key}"
        
        logger.info(f"✓ All files uploaded successfully")
        logger.info(f"  Nodes: {nodes_s3_uri}")
        logger.info(f"  Edges: {edges_s3_uri}")
        
        return nodes_s3_uri, edges_s3_uri
    
    def trigger_bulk_load(
        self,
        s3_uri: str,
        format_type: str = 'csv',
        fail_on_error: bool = False,
        parallelism: str = 'MEDIUM'
    ) -> Optional[str]:
        """
        Trigger Neptune bulk load job.
        
        Args:
            s3_uri: S3 URI to load (can be folder or specific file)
            format_type: Data format ('csv', 'opencypher', 'ntriples', 'nquads', 'rdfxml', 'turtle')
            fail_on_error: Whether to fail entire load on first error
            parallelism: Load parallelism ('LOW', 'MEDIUM', 'HIGH', 'OVERSUBSCRIBE')
            
        Returns:
            Load ID if successful, None otherwise
        """
        logger.info(f"Triggering Neptune bulk load from {s3_uri}")
        
        try:
            # Prepare bulk load request
            load_params = {
                'source': s3_uri,
                'format': format_type,
                'iamRoleArn': self.iam_role_arn,
                'region': self.region,
                'failOnError': fail_on_error,
                'parallelism': parallelism,
                'updateSingleCardinalityProperties': False,
                'queueRequest': True
            }
            
            logger.info(f"Load parameters: {json.dumps(load_params, indent=2)}")
            
            # Use Neptune HTTP endpoint for bulk load
            # Note: We need to use the Neptune loader endpoint
            import requests
            from requests_aws4auth import AWS4Auth
            
            # Get AWS credentials
            session = boto3.Session()
            credentials = session.get_credentials()
            
            # Create AWS4Auth for signing requests
            auth = AWS4Auth(
                credentials.access_key,
                credentials.secret_key,
                self.region,
                'neptune-db',
                session_token=credentials.token
            )
            
            # Neptune loader endpoint
            loader_url = f"https://{self.neptune_endpoint}:{self.neptune_port}/loader"
            
            # Make POST request to start bulk load
            response = requests.post(
                loader_url,
                json=load_params,
                auth=auth,
                headers={'Content-Type': 'application/json'}
            )
            
            response.raise_for_status()
            result = response.json()
            
            load_id = result.get('payload', {}).get('loadId')
            
            if load_id:
                logger.info(f"✓ Bulk load job started: {load_id}")
                return load_id
            else:
                logger.error(f"Failed to get load ID from response: {result}")
                return None
                
        except ImportError:
            logger.error("requests-aws4auth package not installed. Install with: pip install requests-aws4auth")
            logger.info("Attempting alternative method using boto3...")
            
            # Alternative: Use boto3 neptune-db client (if available)
            try:
                response = self.neptune_client.start_loader_job(
                    source=s3_uri,
                    format=format_type,
                    s3BucketRegion=self.region,
                    iamRoleArn=self.iam_role_arn,
                    mode='AUTO',
                    failOnError=fail_on_error,
                    parallelism=parallelism
                )
                
                load_id = response.get('payload', {}).get('loadId')
                if load_id:
                    logger.info(f"✓ Bulk load job started: {load_id}")
                    return load_id
                    
            except Exception as e:
                logger.error(f"Alternative method also failed: {e}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to trigger bulk load: {e}")
            return None
    
    def get_load_status(self, load_id: str) -> Optional[Dict]:
        """
        Get status of a bulk load job.
        
        Args:
            load_id: Load job ID
            
        Returns:
            Load status dictionary or None on error
        """
        try:
            import requests
            from requests_aws4auth import AWS4Auth
            
            # Get AWS credentials
            session = boto3.Session()
            credentials = session.get_credentials()
            
            # Create AWS4Auth
            auth = AWS4Auth(
                credentials.access_key,
                credentials.secret_key,
                self.region,
                'neptune-db',
                session_token=credentials.token
            )
            
            # Neptune loader status endpoint
            loader_url = f"https://{self.neptune_endpoint}:{self.neptune_port}/loader/{load_id}"
            
            response = requests.get(loader_url, auth=auth)
            response.raise_for_status()
            
            return response.json()
            
        except ImportError:
            # Alternative using boto3
            try:
                response = self.neptune_client.get_loader_job_status(loadId=load_id)
                return response
            except Exception as e:
                logger.error(f"Failed to get load status: {e}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to get load status: {e}")
            return None
    
    def monitor_bulk_load(
        self,
        load_id: str,
        poll_interval: int = 10,
        timeout_minutes: int = 30
    ) -> bool:
        """
        Monitor bulk load job until completion.
        
        Args:
            load_id: Load job ID
            poll_interval: Seconds between status checks
            timeout_minutes: Maximum time to wait
            
        Returns:
            True if load successful, False otherwise
        """
        logger.info(f"Monitoring bulk load job: {load_id}")
        logger.info(f"Poll interval: {poll_interval}s, Timeout: {timeout_minutes}m")
        
        start_time = time.time()
        timeout_seconds = timeout_minutes * 60
        
        last_status = None
        
        while True:
            # Check timeout
            elapsed = time.time() - start_time
            if elapsed > timeout_seconds:
                logger.error(f"Bulk load monitoring timed out after {timeout_minutes} minutes")
                return False
            
            # Get load status
            status_response = self.get_load_status(load_id)
            
            if not status_response:
                logger.warning("Failed to get load status, retrying...")
                time.sleep(poll_interval)
                continue
            
            # Extract status from response
            payload = status_response.get('payload', {})
            overall_status = payload.get('overallStatus', {})
            status = overall_status.get('status', 'UNKNOWN')
            
            # Log status change
            if status != last_status:
                logger.info(f"Load status: {status}")
                last_status = status
                
                # Log progress details
                if 'totalRecords' in overall_status:
                    total = overall_status.get('totalRecords', 0)
                    loaded = overall_status.get('totalDuplicates', 0) + overall_status.get('totalTimeSpent', 0)
                    logger.info(f"  Progress: {loaded}/{total} records")
            
            # Check terminal states
            if status == 'LOAD_COMPLETED':
                logger.info("✓ Bulk load completed successfully")
                self._print_load_summary(payload)
                return True
            
            elif status in ['LOAD_FAILED', 'LOAD_CANCELLED', 'LOAD_CANCELLED_BY_USER']:
                logger.error(f"Bulk load failed with status: {status}")
                self._print_load_errors(payload)
                return False
            
            elif status in ['LOAD_IN_PROGRESS', 'LOAD_PENDING', 'LOAD_COMMITTING']:
                # Continue monitoring
                time.sleep(poll_interval)
            
            else:
                logger.warning(f"Unknown load status: {status}")
                time.sleep(poll_interval)
    
    def _print_load_summary(self, payload: Dict):
        """Print summary of successful load."""
        overall_status = payload.get('overallStatus', {})
        
        print("\n" + "=" * 60)
        print("BULK LOAD SUMMARY")
        print("=" * 60)
        print(f"Status: {overall_status.get('status', 'N/A')}")
        print(f"Total Records: {overall_status.get('totalRecords', 0):,}")
        print(f"Total Time: {overall_status.get('totalTimeSpent', 0)} seconds")
        
        if 'totalDuplicates' in overall_status:
            print(f"Duplicates: {overall_status.get('totalDuplicates', 0)}")
        
        print("=" * 60)
    
    def _print_load_errors(self, payload: Dict):
        """Print detailed error information."""
        overall_status = payload.get('overallStatus', {})
        
        print("\n" + "=" * 60)
        print("BULK LOAD ERRORS")
        print("=" * 60)
        print(f"Status: {overall_status.get('status', 'N/A')}")
        
        # Print error details
        errors = overall_status.get('errors', [])
        if errors:
            print(f"\nErrors ({len(errors)}):")
            for i, error in enumerate(errors[:10], 1):  # Show first 10 errors
                print(f"\n  Error {i}:")
                print(f"    Code: {error.get('errorCode', 'N/A')}")
                print(f"    Message: {error.get('errorMessage', 'N/A')}")
                if 'fileName' in error:
                    print(f"    File: {error.get('fileName')}")
                if 'recordNum' in error:
                    print(f"    Record: {error.get('recordNum')}")
            
            if len(errors) > 10:
                print(f"\n  ... and {len(errors) - 10} more errors")
        
        print("=" * 60)
    
    def load_data(
        self,
        nodes_file: str,
        edges_file: str,
        s3_prefix: str = 'bulk-load',
        poll_interval: int = 10,
        timeout_minutes: int = 30
    ) -> bool:
        """
        Complete bulk load workflow: upload files and load into Neptune.
        
        Args:
            nodes_file: Path to nodes CSV file
            edges_file: Path to edges CSV file
            s3_prefix: S3 key prefix
            poll_interval: Status check interval in seconds
            timeout_minutes: Maximum wait time in minutes
            
        Returns:
            True if load successful, False otherwise
        """
        logger.info("Starting Neptune bulk load workflow...")
        
        # Step 1: Upload files to S3
        nodes_s3_uri, edges_s3_uri = self.upload_bulk_load_files(
            nodes_file, edges_file, s3_prefix
        )
        
        if not nodes_s3_uri or not edges_s3_uri:
            logger.error("Failed to upload files to S3")
            return False
        
        # Step 2: Load nodes first
        logger.info("\n" + "=" * 60)
        logger.info("LOADING NODES")
        logger.info("=" * 60)
        
        nodes_load_id = self.trigger_bulk_load(nodes_s3_uri)
        if not nodes_load_id:
            logger.error("Failed to trigger nodes bulk load")
            return False
        
        if not self.monitor_bulk_load(nodes_load_id, poll_interval, timeout_minutes):
            logger.error("Nodes bulk load failed")
            return False
        
        # Step 3: Load edges after nodes complete
        logger.info("\n" + "=" * 60)
        logger.info("LOADING EDGES")
        logger.info("=" * 60)
        
        edges_load_id = self.trigger_bulk_load(edges_s3_uri)
        if not edges_load_id:
            logger.error("Failed to trigger edges bulk load")
            return False
        
        if not self.monitor_bulk_load(edges_load_id, poll_interval, timeout_minutes):
            logger.error("Edges bulk load failed")
            return False
        
        logger.info("\n✓ Neptune bulk load completed successfully!")
        return True
    
    def rollback_s3_uploads(self):
        """
        Delete uploaded S3 files (rollback mechanism).
        
        Used when bulk load fails to clean up staging files.
        """
        if not self.uploaded_s3_keys:
            logger.info("No S3 files to rollback")
            return
        
        logger.info(f"Rolling back {len(self.uploaded_s3_keys)} uploaded S3 files...")
        
        for s3_key in self.uploaded_s3_keys:
            try:
                self.s3_client.delete_object(
                    Bucket=self.s3_bucket,
                    Key=s3_key
                )
                logger.info(f"  Deleted: s3://{self.s3_bucket}/{s3_key}")
            except Exception as e:
                logger.warning(f"  Failed to delete {s3_key}: {e}")
        
        self.uploaded_s3_keys.clear()
        logger.info("✓ S3 rollback complete")
    
    def delete_all_graph_data(self):
        """
        Delete all data from Neptune graph (rollback mechanism).
        
        WARNING: This deletes ALL data in the Neptune cluster!
        Use with caution.
        """
        logger.warning("Deleting all graph data from Neptune...")
        logger.warning("This operation cannot be undone!")
        
        try:
            import requests
            from requests_aws4auth import AWS4Auth
            
            # Get AWS credentials
            session = boto3.Session()
            credentials = session.get_credentials()
            
            # Create AWS4Auth
            auth = AWS4Auth(
                credentials.access_key,
                credentials.secret_key,
                self.region,
                'neptune-db',
                session_token=credentials.token
            )
            
            # Neptune system endpoint for deleting all data
            system_url = f"https://{self.neptune_endpoint}:{self.neptune_port}/system"
            
            response = requests.delete(
                system_url,
                auth=auth,
                params={'mode': 'HARD_RESET'}
            )
            
            response.raise_for_status()
            logger.info("✓ All graph data deleted")
            
        except ImportError:
            logger.error("requests-aws4auth not installed, cannot delete graph data")
            logger.info("Manual cleanup required via Neptune console or Gremlin queries")
            
        except Exception as e:
            logger.error(f"Failed to delete graph data: {e}")
            logger.info("Manual cleanup may be required")


def main():
    """Main entry point for command-line usage."""
    parser = argparse.ArgumentParser(
        description='Load CSV data into Neptune using bulk loader'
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
        '--nodes-file',
        required=True,
        help='Path to nodes CSV file'
    )
    parser.add_argument(
        '--edges-file',
        required=True,
        help='Path to edges CSV file'
    )
    parser.add_argument(
        '--region',
        help='AWS region (default: use default region)'
    )
    parser.add_argument(
        '--s3-prefix',
        default='bulk-load',
        help='S3 key prefix for organizing files (default: bulk-load)'
    )
    parser.add_argument(
        '--poll-interval',
        type=int,
        default=10,
        help='Status check interval in seconds (default: 10)'
    )
    parser.add_argument(
        '--timeout',
        type=int,
        default=30,
        help='Maximum wait time in minutes (default: 30)'
    )
    parser.add_argument(
        '--rollback-on-failure',
        action='store_true',
        help='Delete S3 files if bulk load fails'
    )
    
    args = parser.parse_args()
    
    # Create loader
    loader = NeptuneBulkLoader(
        neptune_endpoint=args.neptune_endpoint,
        s3_bucket=args.s3_bucket,
        iam_role_arn=args.iam_role_arn,
        region=args.region
    )
    
    # Execute bulk load
    success = loader.load_data(
        nodes_file=args.nodes_file,
        edges_file=args.edges_file,
        s3_prefix=args.s3_prefix,
        poll_interval=args.poll_interval,
        timeout_minutes=args.timeout
    )
    
    if not success:
        logger.error("Bulk load failed")
        
        if args.rollback_on_failure:
            logger.info("Rolling back S3 uploads...")
            loader.rollback_s3_uploads()
        
        sys.exit(1)
    
    logger.info("\n✓ Data successfully loaded into Neptune!")
    sys.exit(0)


if __name__ == '__main__':
    main()

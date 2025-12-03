#!/usr/bin/env python3
"""
Deploy Neptune infrastructure using CloudFormation.

This script deploys the Neptune Serverless cluster with VPC, security groups,
S3 bucket, and IAM roles for the Rural Bank Fraud Detection SDK.

Usage:
    python scripts/deploy_neptune_stack.py [--stack-name STACK_NAME] [--region REGION]
"""

import argparse
import sys
import time
from pathlib import Path

import boto3
from botocore.exceptions import ClientError, WaiterError


class NeptuneStackDeployer:
    """Deploys Neptune infrastructure using CloudFormation."""

    def __init__(self, stack_name: str, region: str = None):
        """
        Initialize the deployer.

        Args:
            stack_name: Name of the CloudFormation stack
            region: AWS region (defaults to default region)
        """
        self.stack_name = stack_name
        self.region = region or boto3.Session().region_name
        self.cf_client = boto3.client('cloudformation', region_name=self.region)
        self.template_path = Path(__file__).parent.parent / 'cloudformation' / 'neptune-stack.yaml'

    def validate_template(self) -> bool:
        """
        Validate the CloudFormation template.

        Returns:
            True if template is valid, False otherwise
        """
        print(f"Validating CloudFormation template: {self.template_path}")
        
        if not self.template_path.exists():
            print(f"ERROR: Template file not found: {self.template_path}")
            return False

        try:
            with open(self.template_path, 'r') as f:
                template_body = f.read()

            response = self.cf_client.validate_template(TemplateBody=template_body)
            print("OK Template is valid")
            print(f"  Description: {response.get('Description', 'N/A')}")
            print(f"  Parameters: {len(response.get('Parameters', []))}")
            return True

        except ClientError as e:
            print(f"ERROR: Template validation failed: {e}")
            return False

    def check_stack_exists(self) -> bool:
        """
        Check if the stack already exists.

        Returns:
            True if stack exists, False otherwise
        """
        try:
            response = self.cf_client.describe_stacks(StackName=self.stack_name)
            stacks = response.get('Stacks', [])
            if stacks:
                status = stacks[0]['StackStatus']
                print(f"Stack '{self.stack_name}' already exists with status: {status}")
                
                # Handle ROLLBACK_COMPLETE state
                if status == 'ROLLBACK_COMPLETE':
                    print("Stack is in ROLLBACK_COMPLETE state and must be deleted first")
                    print("Deleting stack...")
                    self.cf_client.delete_stack(StackName=self.stack_name)
                    
                    # Wait for deletion
                    print("Waiting for stack deletion...")
                    waiter = self.cf_client.get_waiter('stack_delete_complete')
                    waiter.wait(StackName=self.stack_name, WaiterConfig={'Delay': 10, 'MaxAttempts': 60})
                    print("OK Stack deleted successfully")
                    return False
                
                return True
            return False
        except ClientError as e:
            if 'does not exist' in str(e):
                return False
            raise

    def deploy_stack(self, parameters: dict = None) -> bool:
        """
        Deploy the CloudFormation stack.

        Args:
            parameters: Optional parameters for the stack

        Returns:
            True if deployment successful, False otherwise
        """
        print(f"\nDeploying stack '{self.stack_name}' in region '{self.region}'...")

        with open(self.template_path, 'r') as f:
            template_body = f.read()

        # Prepare parameters
        stack_parameters = []
        if parameters:
            for key, value in parameters.items():
                stack_parameters.append({
                    'ParameterKey': key,
                    'ParameterValue': str(value)
                })

        try:
            # Check if stack exists
            stack_exists = self.check_stack_exists()

            if stack_exists:
                print("Updating existing stack...")
                response = self.cf_client.update_stack(
                    StackName=self.stack_name,
                    TemplateBody=template_body,
                    Parameters=stack_parameters,
                    Capabilities=['CAPABILITY_NAMED_IAM']
                )
                operation = 'update'
            else:
                print("Creating new stack...")
                response = self.cf_client.create_stack(
                    StackName=self.stack_name,
                    TemplateBody=template_body,
                    Parameters=stack_parameters,
                    Capabilities=['CAPABILITY_NAMED_IAM'],
                    OnFailure='ROLLBACK',
                    Tags=[
                        {'Key': 'Project', 'Value': 'rural-bank-fraud-detection'},
                        {'Key': 'ManagedBy', 'Value': 'CloudFormation'}
                    ]
                )
                operation = 'create'

            stack_id = response['StackId']
            print(f"OK Stack {operation} initiated: {stack_id}")
            return True

        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'ValidationError' and 'No updates are to be performed' in str(e):
                print("OK Stack is already up to date")
                return True
            print(f"ERROR: Failed to {operation} stack: {e}")
            return False

    def wait_for_stack(self, timeout_minutes: int = 30) -> bool:
        """
        Wait for stack creation/update to complete.

        Args:
            timeout_minutes: Maximum time to wait in minutes

        Returns:
            True if stack operation successful, False otherwise
        """
        print(f"\nWaiting for stack operation to complete (timeout: {timeout_minutes} minutes)...")
        print("This may take 10-15 minutes for Neptune cluster initialization...")

        try:
            # Determine which waiter to use
            try:
                stack_info = self.cf_client.describe_stacks(StackName=self.stack_name)
                status = stack_info['Stacks'][0]['StackStatus']
                
                if 'CREATE' in status:
                    waiter = self.cf_client.get_waiter('stack_create_complete')
                elif 'UPDATE' in status:
                    waiter = self.cf_client.get_waiter('stack_update_complete')
                else:
                    print(f"Stack status: {status}")
                    return True
            except Exception:
                waiter = self.cf_client.get_waiter('stack_create_complete')

            # Wait with progress updates
            start_time = time.time()
            max_attempts = timeout_minutes * 2  # Check every 30 seconds
            
            waiter.wait(
                StackName=self.stack_name,
                WaiterConfig={
                    'Delay': 30,
                    'MaxAttempts': max_attempts
                }
            )

            elapsed = int(time.time() - start_time)
            print(f"OK Stack operation completed successfully in {elapsed // 60}m {elapsed % 60}s")
            return True

        except WaiterError as e:
            print(f"ERROR: Stack operation failed or timed out: {e}")
            self._print_stack_events()
            return False

    def _print_stack_events(self, limit: int = 10):
        """Print recent stack events for debugging."""
        try:
            response = self.cf_client.describe_stack_events(StackName=self.stack_name)
            events = response.get('StackEvents', [])[:limit]
            
            print("\nRecent stack events:")
            for event in events:
                timestamp = event['Timestamp'].strftime('%Y-%m-%d %H:%M:%S')
                resource = event.get('LogicalResourceId', 'N/A')
                status = event.get('ResourceStatus', 'N/A')
                reason = event.get('ResourceStatusReason', '')
                print(f"  [{timestamp}] {resource}: {status} {reason}")
        except Exception as e:
            print(f"Could not retrieve stack events: {e}")

    def get_stack_outputs(self) -> dict:
        """
        Get stack outputs.

        Returns:
            Dictionary of output key-value pairs
        """
        try:
            response = self.cf_client.describe_stacks(StackName=self.stack_name)
            stacks = response.get('Stacks', [])
            
            if not stacks:
                return {}

            outputs = {}
            for output in stacks[0].get('Outputs', []):
                outputs[output['OutputKey']] = output['OutputValue']
            
            return outputs

        except ClientError as e:
            print(f"ERROR: Failed to get stack outputs: {e}")
            return {}

    def print_stack_outputs(self):
        """Print stack outputs in a readable format."""
        outputs = self.get_stack_outputs()
        
        if not outputs:
            print("\nNo stack outputs available")
            return

        print("\n" + "=" * 80)
        print("STACK OUTPUTS")
        print("=" * 80)
        
        # Group outputs by category
        neptune_outputs = {}
        s3_outputs = {}
        iam_outputs = {}
        network_outputs = {}
        
        for key, value in outputs.items():
            if 'Neptune' in key:
                neptune_outputs[key] = value
            elif 'Bucket' in key:
                s3_outputs[key] = value
            elif 'Role' in key:
                iam_outputs[key] = value
            else:
                network_outputs[key] = value

        if neptune_outputs:
            print("\nNeptune Configuration:")
            for key, value in neptune_outputs.items():
                print(f"  {key}: {value}")

        if s3_outputs:
            print("\nS3 Configuration:")
            for key, value in s3_outputs.items():
                print(f"  {key}: {value}")

        if iam_outputs:
            print("\nIAM Configuration:")
            for key, value in iam_outputs.items():
                print(f"  {key}: {value}")

        if network_outputs:
            print("\nNetwork Configuration:")
            for key, value in network_outputs.items():
                print(f"  {key}: {value}")

        print("\n" + "=" * 80)

    def save_outputs_to_file(self, output_file: str = 'neptune-config.txt'):
        """
        Save stack outputs to a configuration file.

        Args:
            output_file: Path to output file
        """
        outputs = self.get_stack_outputs()
        
        if not outputs:
            print("No outputs to save")
            return

        output_path = Path(output_file)
        with open(output_path, 'w') as f:
            f.write("# Neptune Stack Configuration\n")
            f.write(f"# Stack Name: {self.stack_name}\n")
            f.write(f"# Region: {self.region}\n\n")
            
            for key, value in sorted(outputs.items()):
                f.write(f"{key}={value}\n")

        print(f"\nOK Configuration saved to: {output_path.absolute()}")

    def estimate_costs(self):
        """Print estimated monthly costs for the deployed infrastructure."""
        print("\n" + "=" * 80)
        print("ESTIMATED MONTHLY COSTS (Testing Phase)")
        print("=" * 80)
        print("\nNeptune Serverless (2.5 NCUs, 5 hours/month):     ~$1.00")
        print("S3 Storage (1 GB):                                ~$0.02")
        print("NAT Gateway (minimal usage):                      ~$0.05")
        print("Data Transfer (minimal):                          ~$0.01")
        print("-" * 80)
        print("TOTAL ESTIMATED:                                  ~$1.08/month")
        print("\nNote: Costs will be lower with Neptune auto-pause (10 min inactivity)")
        print("      Production costs will be higher with 24/7 operation")
        print("=" * 80)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Deploy Neptune infrastructure for Rural Bank Fraud Detection SDK'
    )
    parser.add_argument(
        '--stack-name',
        default='rural-bank-fraud-detection',
        help='CloudFormation stack name (default: rural-bank-fraud-detection)'
    )
    parser.add_argument(
        '--region',
        help='AWS region (default: use default region from AWS config)'
    )
    parser.add_argument(
        '--instance-class',
        default='db.t3.medium',
        choices=['db.t3.medium', 'db.r5.large', 'db.r5.xlarge'],
        help='Neptune DB instance class (default: db.t3.medium)'
    )
    parser.add_argument(
        '--validate-only',
        action='store_true',
        help='Only validate template without deploying'
    )
    parser.add_argument(
        '--output-file',
        default='neptune-config.txt',
        help='File to save stack outputs (default: neptune-config.txt)'
    )

    args = parser.parse_args()

    # Create deployer
    deployer = NeptuneStackDeployer(
        stack_name=args.stack_name,
        region=args.region
    )

    # Validate template
    if not deployer.validate_template():
        sys.exit(1)

    if args.validate_only:
        print("\nOK Template validation successful (--validate-only mode)")
        sys.exit(0)

    # Prepare parameters
    parameters = {
        'ProjectName': args.stack_name,
        'DBInstanceClass': 'db.t3.medium'
    }

    # Deploy stack
    if not deployer.deploy_stack(parameters):
        sys.exit(1)

    # Wait for completion
    if not deployer.wait_for_stack(timeout_minutes=30):
        sys.exit(1)

    # Print outputs
    deployer.print_stack_outputs()
    deployer.save_outputs_to_file(args.output_file)
    deployer.estimate_costs()

    print("\nOK Neptune infrastructure deployment complete!")
    print("\nNext steps:")
    print("  1. Review the configuration in neptune-config.txt")
    print("  2. Run ETL scripts to load data into Neptune")
    print("  3. Deploy Lambda functions for fraud detection")


if __name__ == '__main__':
    main()

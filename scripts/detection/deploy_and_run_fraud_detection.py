#!/usr/bin/env python3
"""
Deploy and Run Fraud Detection on EC2

This script:
1. Launches an EC2 instance in the Neptune VPC
2. Uploads fraud detection scripts
3. Executes the orchestrator
4. Downloads results
5. Terminates the instance

Usage:
    python deploy_and_run_fraud_detection.py
"""

import boto3
import time
import json
import sys
from pathlib import Path
from datetime import datetime

# Configuration
REGION = 'us-east-1'
INSTANCE_TYPE = 't3.medium'
AMI_ID = 'ami-087b3cfeefdb81643'  # Amazon Linux 2023 in us-east-1
SUBNET_ID = 'subnet-00d531c2fc500ed5e'  # Private subnet from Neptune config
NEPTUNE_ENDPOINT = 'rural-bank-fraud-detection-cluster.cluster-cwp08gqschr0.us-east-1.neptune.amazonaws.com'
S3_BUCKET = 'rural-bank-fraud-detection-data-084828580866'

# Initialize AWS clients
ec2 = boto3.client('ec2', region_name=REGION)
s3 = boto3.client('s3', region_name=REGION)
ssm = boto3.client('ssm', region_name=REGION)

def get_lambda_security_group():
    """Get the Lambda security group ID that has access to Neptune."""
    # The Lambda security group (sg-0fc95a6ef0e272b9c) has access to Neptune
    # We'll use this for the EC2 instance
    lambda_sg_id = 'sg-0fc95a6ef0e272b9c'
    
    try:
        response = ec2.describe_security_groups(GroupIds=[lambda_sg_id])
        if response['SecurityGroups']:
            print(f"✓ Using Lambda security group: {lambda_sg_id}")
            print(f"  This security group has access to Neptune")
            return lambda_sg_id
        else:
            print(f"⚠ Lambda security group not found: {lambda_sg_id}")
            return None
    except Exception as e:
        print(f"✗ Error finding security group: {e}")
        return None

def create_iam_instance_profile():
    """Create or get IAM instance profile for EC2."""
    iam = boto3.client('iam', region_name=REGION)
    
    profile_name = 'fraud-detection-ec2-profile'
    role_name = 'fraud-detection-ec2-role'
    
    try:
        # Check if profile exists
        iam.get_instance_profile(InstanceProfileName=profile_name)
        print(f"✓ Instance profile exists: {profile_name}")
        return profile_name
    except iam.exceptions.NoSuchEntityException:
        print(f"Creating instance profile: {profile_name}")
        
        # Create role
        trust_policy = {
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Principal": {"Service": "ec2.amazonaws.com"},
                "Action": "sts:AssumeRole"
            }]
        }
        
        try:
            iam.create_role(
                RoleName=role_name,
                AssumeRolePolicyDocument=json.dumps(trust_policy),
                Description='Role for fraud detection EC2 instance'
            )
            print(f"✓ Created role: {role_name}")
        except iam.exceptions.EntityAlreadyExistsException:
            print(f"✓ Role already exists: {role_name}")
        
        # Attach policies
        policies = [
            'arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore',
            'arn:aws:iam::aws:policy/AmazonS3FullAccess'
        ]
        
        for policy_arn in policies:
            try:
                iam.attach_role_policy(RoleName=role_name, PolicyArn=policy_arn)
                print(f"✓ Attached policy: {policy_arn}")
            except Exception as e:
                print(f"⚠ Policy may already be attached: {e}")
        
        # Create instance profile
        try:
            iam.create_instance_profile(InstanceProfileName=profile_name)
            print(f"✓ Created instance profile: {profile_name}")
        except iam.exceptions.EntityAlreadyExistsException:
            print(f"✓ Instance profile already exists: {profile_name}")
        
        # Add role to profile
        try:
            iam.add_role_to_instance_profile(
                InstanceProfileName=profile_name,
                RoleName=role_name
            )
            print(f"✓ Added role to instance profile")
        except Exception as e:
            print(f"⚠ Role may already be in profile: {e}")
        
        # Wait for profile to be ready
        time.sleep(10)
        
        return profile_name

def upload_scripts_to_s3():
    """Upload fraud detection scripts to S3."""
    print("\n" + "="*60)
    print("UPLOADING SCRIPTS TO S3")
    print("="*60)
    
    scripts_dir = Path('scripts')
    uploaded_files = []
    
    # Upload all Python files and config
    files_to_upload = [
        'run_fraud_detection.py',
        'fraud_detection/base_detector.py',
        'fraud_detection/detect_structuring.py',
        'fraud_detection/detect_dormant_reactivation.py',
        'fraud_detection/detect_device_anomaly.py',
        'fraud_detection/detect_ofw_pattern.py',
        'fraud_detection/risk_scorer.py',
        'fraud_detection/config.yaml',
        'fraud_detection/__init__.py'
    ]
    
    for file_path in files_to_upload:
        local_path = scripts_dir / file_path
        if local_path.exists():
            s3_key = f'fraud_detection_scripts/{file_path}'
            try:
                s3.upload_file(str(local_path), S3_BUCKET, s3_key)
                uploaded_files.append(s3_key)
                print(f"✓ Uploaded: {file_path}")
            except Exception as e:
                print(f"✗ Failed to upload {file_path}: {e}")
        else:
            print(f"⚠ File not found: {local_path}")
    
    print(f"\n✓ Uploaded {len(uploaded_files)} files to S3")
    return uploaded_files

def launch_ec2_instance(security_group_id, instance_profile_name):
    """Launch EC2 instance in Neptune VPC."""
    print("\n" + "="*60)
    print("LAUNCHING EC2 INSTANCE")
    print("="*60)
    
    user_data_script = """#!/bin/bash
# Install Python 3.11 and dependencies
yum update -y
yum install -y python3.11 python3.11-pip

# Install required Python packages
pip3.11 install boto3 gremlinpython pyyaml

# Create directories
mkdir -p /home/ec2-user/scripts/fraud_detection
mkdir -p /home/ec2-user/data/fraud_detection_results

# Set permissions
chown -R ec2-user:ec2-user /home/ec2-user/scripts
chown -R ec2-user:ec2-user /home/ec2-user/data

echo "EC2 instance setup complete" > /tmp/setup_complete.txt
"""
    
    try:
        response = ec2.run_instances(
            ImageId=AMI_ID,
            InstanceType=INSTANCE_TYPE,
            MinCount=1,
            MaxCount=1,
            SubnetId=SUBNET_ID,
            SecurityGroupIds=[security_group_id] if security_group_id else [],
            IamInstanceProfile={'Name': instance_profile_name},
            UserData=user_data_script,
            TagSpecifications=[{
                'ResourceType': 'instance',
                'Tags': [
                    {'Key': 'Name', 'Value': 'fraud-detection-runner'},
                    {'Key': 'Purpose', 'Value': 'Task20-FraudDetection'},
                    {'Key': 'AutoTerminate', 'Value': 'true'}
                ]
            }]
        )
        
        instance_id = response['Instances'][0]['InstanceId']
        print(f"✓ Launched instance: {instance_id}")
        print(f"  Instance type: {INSTANCE_TYPE}")
        print(f"  Subnet: {SUBNET_ID}")
        
        return instance_id
        
    except Exception as e:
        print(f"✗ Failed to launch instance: {e}")
        return None

def wait_for_instance_ready(instance_id):
    """Wait for instance to be running and SSM ready."""
    print("\n" + "="*60)
    print("WAITING FOR INSTANCE TO BE READY")
    print("="*60)
    
    # Wait for instance to be running
    print("Waiting for instance to be running...")
    waiter = ec2.get_waiter('instance_running')
    waiter.wait(InstanceIds=[instance_id])
    print("✓ Instance is running")
    
    # Wait for SSM to be ready
    print("Waiting for SSM agent to be ready...")
    max_attempts = 30
    for attempt in range(max_attempts):
        try:
            response = ssm.describe_instance_information(
                Filters=[{'Key': 'InstanceIds', 'Values': [instance_id]}]
            )
            if response['InstanceInformationList']:
                print("✓ SSM agent is ready")
                return True
        except Exception:
            pass
        
        if attempt < max_attempts - 1:
            print(f"  Attempt {attempt + 1}/{max_attempts}...")
            time.sleep(10)
    
    print("⚠ SSM agent may not be ready, but continuing...")
    return True

def download_scripts_from_s3(instance_id):
    """Download scripts from S3 to EC2 instance."""
    print("\n" + "="*60)
    print("DOWNLOADING SCRIPTS TO EC2")
    print("="*60)
    
    commands = [
        f'aws s3 cp s3://{S3_BUCKET}/fraud_detection_scripts/ /home/ec2-user/scripts/ --recursive',
        'chmod +x /home/ec2-user/scripts/run_fraud_detection.py',
        'ls -la /home/ec2-user/scripts/',
        'ls -la /home/ec2-user/scripts/fraud_detection/'
    ]
    
    for cmd in commands:
        try:
            response = ssm.send_command(
                InstanceIds=[instance_id],
                DocumentName='AWS-RunShellScript',
                Parameters={'commands': [cmd]}
            )
            
            command_id = response['Command']['CommandId']
            
            # Wait for command to complete
            time.sleep(5)
            
            output = ssm.get_command_invocation(
                CommandId=command_id,
                InstanceId=instance_id
            )
            
            if output['Status'] == 'Success':
                print(f"✓ Command succeeded: {cmd[:50]}...")
                if output['StandardOutputContent']:
                    print(f"  Output: {output['StandardOutputContent'][:200]}")
            else:
                print(f"⚠ Command status: {output['Status']}")
                
        except Exception as e:
            print(f"✗ Command failed: {e}")

def run_fraud_detection(instance_id, historical_mode=False):
    """Execute fraud detection orchestrator on EC2."""
    print("\n" + "="*60)
    print("RUNNING FRAUD DETECTION ORCHESTRATOR")
    print("="*60)
    
    historical_flag = "--historical-mode" if historical_mode else ""
    command = f"""
cd /home/ec2-user/scripts
export PYTHONPATH=/home/ec2-user/scripts/fraud_detection:$PYTHONPATH
python3.11 run_fraud_detection.py --neptune-endpoint {NEPTUNE_ENDPOINT} {historical_flag}
"""
    
    try:
        response = ssm.send_command(
            InstanceIds=[instance_id],
            DocumentName='AWS-RunShellScript',
            Parameters={'commands': [command]},
            TimeoutSeconds=3600  # 1 hour timeout
        )
        
        command_id = response['Command']['CommandId']
        print(f"✓ Started fraud detection (Command ID: {command_id})")
        print("  This may take 10-25 minutes...")
        
        # Poll for completion
        while True:
            time.sleep(30)
            
            try:
                output = ssm.get_command_invocation(
                    CommandId=command_id,
                    InstanceId=instance_id
                )
                
                status = output['Status']
                print(f"  Status: {status}")
                
                if status in ['Success', 'Failed', 'Cancelled', 'TimedOut']:
                    print(f"\n✓ Execution completed with status: {status}")
                    
                    if output['StandardOutputContent']:
                        print("\nOutput:")
                        print(output['StandardOutputContent'])
                    
                    if output['StandardErrorContent']:
                        print("\nErrors:")
                        print(output['StandardErrorContent'])
                    
                    return status == 'Success'
                    
            except Exception as e:
                print(f"  Checking status: {e}")
        
    except Exception as e:
        print(f"✗ Failed to run fraud detection: {e}")
        return False

def download_results(instance_id):
    """Download results from EC2 to S3."""
    print("\n" + "="*60)
    print("DOWNLOADING RESULTS")
    print("="*60)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    s3_prefix = f'fraud_detection_results/{timestamp}'
    
    command = f"""
cd /home/ec2-user/scripts/data/fraud_detection_results
aws s3 cp . s3://{S3_BUCKET}/{s3_prefix}/ --recursive
echo "Files uploaded:"
ls -lh
"""
    
    try:
        response = ssm.send_command(
            InstanceIds=[instance_id],
            DocumentName='AWS-RunShellScript',
            Parameters={'commands': [command]}
        )
        
        command_id = response['Command']['CommandId']
        time.sleep(10)
        
        output = ssm.get_command_invocation(
            CommandId=command_id,
            InstanceId=instance_id
        )
        
        if output['Status'] == 'Success':
            print(f"✓ Results uploaded to S3: s3://{S3_BUCKET}/{s3_prefix}/")
            print(f"\nFiles:")
            print(output['StandardOutputContent'])
            return s3_prefix
        else:
            print(f"⚠ Upload status: {output['Status']}")
            return None
            
    except Exception as e:
        print(f"✗ Failed to download results: {e}")
        return None

def terminate_instance(instance_id):
    """Terminate the EC2 instance."""
    print("\n" + "="*60)
    print("TERMINATING EC2 INSTANCE")
    print("="*60)
    
    try:
        ec2.terminate_instances(InstanceIds=[instance_id])
        print(f"✓ Terminated instance: {instance_id}")
        return True
    except Exception as e:
        print(f"✗ Failed to terminate instance: {e}")
        return False

def main():
    """Main execution flow."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Deploy and run fraud detection on EC2')
    parser.add_argument(
        '--historical-mode',
        action='store_true',
        help='Analyze all historical data (2020-2025) instead of recent windows'
    )
    args = parser.parse_args()
    
    print("\n" + "="*70)
    print("FRAUD DETECTION DEPLOYMENT AND EXECUTION")
    print("="*70)
    print(f"Region: {REGION}")
    print(f"Neptune Endpoint: {NEPTUNE_ENDPOINT}")
    print(f"S3 Bucket: {S3_BUCKET}")
    print(f"Historical Mode: {'ENABLED' if args.historical_mode else 'DISABLED'}")
    print("="*70)
    
    instance_id = None
    
    try:
        # Step 1: Get Lambda security group (has Neptune access)
        security_group_id = get_lambda_security_group()
        
        # Step 2: Create IAM instance profile
        instance_profile_name = create_iam_instance_profile()
        
        # Step 3: Upload scripts to S3
        upload_scripts_to_s3()
        
        # Step 4: Launch EC2 instance
        instance_id = launch_ec2_instance(security_group_id, instance_profile_name)
        if not instance_id:
            print("✗ Failed to launch instance")
            return 1
        
        # Step 5: Wait for instance to be ready
        wait_for_instance_ready(instance_id)
        
        # Wait additional time for user data script to complete
        print("\nWaiting for user data script to complete...")
        time.sleep(60)
        
        # Step 6: Download scripts from S3
        download_scripts_from_s3(instance_id)
        
        # Step 7: Run fraud detection
        success = run_fraud_detection(instance_id, historical_mode=args.historical_mode)
        
        if success:
            # Step 8: Download results
            s3_prefix = download_results(instance_id)
            
            print("\n" + "="*70)
            print("EXECUTION COMPLETED SUCCESSFULLY")
            print("="*70)
            print(f"Results available at: s3://{S3_BUCKET}/{s3_prefix}/")
            print("="*70)
        else:
            print("\n" + "="*70)
            print("EXECUTION FAILED")
            print("="*70)
        
        # Step 9: Terminate instance
        terminate_instance(instance_id)
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n\n⚠ Interrupted by user")
        if instance_id:
            print(f"Instance {instance_id} is still running")
            response = input("Terminate instance? (y/n): ")
            if response.lower() == 'y':
                terminate_instance(instance_id)
        return 1
        
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        if instance_id:
            print(f"Instance {instance_id} may still be running")
        return 1

if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""
Deploy and run Neptune augmentation script on EC2
"""

import boto3
import time
import sys

REGION = 'us-east-1'
SUBNET_ID = 'subnet-00d531c2fc500ed5e'
SECURITY_GROUP_ID = 'sg-0fc95a6ef0e272b9c'
AMI_ID = 'ami-087b3cfeefdb81643'
S3_BUCKET = 'rural-bank-fraud-detection-data-084828580866'

ec2 = boto3.client('ec2', region_name=REGION)
ssm = boto3.client('ssm', region_name=REGION)
s3 = boto3.client('s3', region_name=REGION)

print("="*70)
print("NEPTUNE FRAUD PATTERN AUGMENTATION DEPLOYMENT")
print("="*70)

# Upload script
print("\n1. Uploading augmentation script to S3...")
s3.upload_file('scripts/augment_fraud_patterns_v2.py', S3_BUCKET, 'augment_fraud_patterns_v2.py')
print("✓ Script uploaded")

# Launch instance
print("\n2. Launching EC2 instance...")
response = ec2.run_instances(
    ImageId=AMI_ID,
    InstanceType='t3.medium',
    MinCount=1,
    MaxCount=1,
    SubnetId=SUBNET_ID,
    SecurityGroupIds=[SECURITY_GROUP_ID],
    IamInstanceProfile={'Name': 'fraud-detection-ec2-profile'},
    UserData="""#!/bin/bash
yum update -y
yum install -y python3.11 python3.11-pip
pip3.11 install gremlinpython
""",
    TagSpecifications=[{
        'ResourceType': 'instance',
        'Tags': [{'Key': 'Name', 'Value': 'neptune-augmentation'}]
    }]
)

instance_id = response['Instances'][0]['InstanceId']
print(f"✓ Instance launched: {instance_id}")

# Wait for running
print("\n3. Waiting for instance to be ready...")
ec2.get_waiter('instance_running').wait(InstanceIds=[instance_id])
print("✓ Instance running")

# Wait for SSM
print("   Waiting for SSM agent...")
for i in range(30):
    try:
        response = ssm.describe_instance_information(
            Filters=[{'Key': 'InstanceIds', 'Values': [instance_id]}]
        )
        if response['InstanceInformationList']:
            break
    except:
        pass
    time.sleep(10)

print("✓ SSM ready")
time.sleep(30)  # Extra wait for user data

# Download and run
print("\n4. Running augmentation script...")
cmd = f"""
aws s3 cp s3://{S3_BUCKET}/augment_fraud_patterns_v2.py /tmp/
python3.11 /tmp/augment_fraud_patterns_v2.py
"""

response = ssm.send_command(
    InstanceIds=[instance_id],
    DocumentName='AWS-RunShellScript',
    Parameters={'commands': [cmd]},
    TimeoutSeconds=1800  # 30 minutes
)

command_id = response['Command']['CommandId']
print(f"✓ Command started: {command_id}")
print("   This will take 5-10 minutes...")

# Poll for completion
while True:
    time.sleep(15)
    try:
        output = ssm.get_command_invocation(CommandId=command_id, InstanceId=instance_id)
        status = output['Status']
        
        if status in ['Success', 'Failed', 'Cancelled', 'TimedOut']:
            print(f"\n✓ Execution completed with status: {status}")
            print("\n" + "="*70)
            print("OUTPUT:")
            print("="*70)
            print(output['StandardOutputContent'])
            
            if output['StandardErrorContent']:
                print("\n" + "="*70)
                print("ERRORS:")
                print("="*70)
                print(output['StandardErrorContent'])
            
            break
        else:
            print(f"   Status: {status}...")
    except Exception as e:
        print(f"   Checking status...")

# Terminate
print(f"\n5. Terminating instance {instance_id}...")
ec2.terminate_instances(InstanceIds=[instance_id])
print("✓ Instance terminated")

print("\n" + "="*70)
print("AUGMENTATION DEPLOYMENT COMPLETE")
print("="*70)
print("\nNext step: Run fraud detection with --historical-mode")
print("  python scripts/deploy_and_run_fraud_detection.py --historical-mode")
print("="*70)

#!/usr/bin/env python3
"""
Download fraud detection results from EC2 instance.

This script connects to the EC2 instance and downloads results to S3.
Useful when the main deployment script fails to download results.
"""

import boto3
import time
from datetime import datetime

REGION = 'us-east-1'
S3_BUCKET = 'rural-bank-fraud-detection-data-084828580866'

def find_fraud_detection_instance():
    """Find the fraud detection EC2 instance."""
    ec2 = boto3.client('ec2', region_name=REGION)
    
    response = ec2.describe_instances(
        Filters=[
            {'Name': 'tag:Name', 'Values': ['fraud-detection-runner']},
            {'Name': 'instance-state-name', 'Values': ['running', 'stopped']}
        ]
    )
    
    instances = []
    for reservation in response['Reservations']:
        for instance in reservation['Instances']:
            instances.append({
                'id': instance['InstanceId'],
                'state': instance['State']['Name'],
                'launch_time': instance['LaunchTime']
            })
    
    if not instances:
        return None
    
    # Return most recent instance
    instances.sort(key=lambda x: x['launch_time'], reverse=True)
    return instances[0]

def download_results(instance_id):
    """Download results from EC2 to S3."""
    ssm = boto3.client('ssm', region_name=REGION)
    
    print(f"Downloading results from instance: {instance_id}")
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    s3_prefix = f'fraud_detection_results/{timestamp}'
    
    # Try multiple possible locations
    locations = [
        '/home/ec2-user/scripts/data/fraud_detection_results',
        '/home/ec2-user/data/fraud_detection_results',
        '/home/ec2-user/fraud_detection_results'
    ]
    
    for location in locations:
        print(f"\nTrying location: {location}")
        
        command = f"""
if [ -d "{location}" ]; then
    echo "Found directory: {location}"
    cd {location}
    echo "Files in directory:"
    ls -lh
    echo "Uploading to S3..."
    aws s3 cp . s3://{S3_BUCKET}/{s3_prefix}/ --recursive
    echo "Upload complete"
else
    echo "Directory not found: {location}"
fi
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
            
            print(output['StandardOutputContent'])
            
            if 'Upload complete' in output['StandardOutputContent']:
                print(f"\n✓ Results uploaded to: s3://{S3_BUCKET}/{s3_prefix}/")
                return s3_prefix
                
        except Exception as e:
            print(f"Error: {e}")
    
    return None

def main():
    print("="*60)
    print("DOWNLOAD FRAUD DETECTION RESULTS FROM EC2")
    print("="*60)
    
    # Find instance
    instance = find_fraud_detection_instance()
    
    if not instance:
        print("✗ No fraud detection instance found")
        print("  Looking for instances with tag Name=fraud-detection-runner")
        return 1
    
    print(f"✓ Found instance: {instance['id']}")
    print(f"  State: {instance['state']}")
    print(f"  Launch time: {instance['launch_time']}")
    
    if instance['state'] != 'running':
        print(f"\n⚠ Instance is {instance['state']}, not running")
        print("  Cannot download results from non-running instance")
        return 1
    
    # Download results
    s3_prefix = download_results(instance['id'])
    
    if s3_prefix:
        print("\n" + "="*60)
        print("DOWNLOAD COMPLETED")
        print("="*60)
        print(f"Results: s3://{S3_BUCKET}/{s3_prefix}/")
        print("\nTo download locally:")
        print(f"aws s3 cp s3://{S3_BUCKET}/{s3_prefix}/ ./results/ --recursive")
        return 0
    else:
        print("\n✗ Failed to download results")
        return 1

if __name__ == '__main__':
    import sys
    sys.exit(main())

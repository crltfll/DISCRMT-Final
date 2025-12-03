#!/usr/bin/env python3
"""Deploy V2 cleanup to EC2"""
import boto3
import time

REGION = 'us-east-1'
SUBNET_ID = 'subnet-00d531c2fc500ed5e'
SECURITY_GROUP_ID = 'sg-0fc95a6ef0e272b9c'
AMI_ID = 'ami-087b3cfeefdb81643'
S3_BUCKET = 'rural-bank-fraud-detection-data-084828580866'

ec2 = boto3.client('ec2', region_name=REGION)
ssm = boto3.client('ssm', region_name=REGION)
s3 = boto3.client('s3', region_name=REGION)

print("Uploading cleanup script...")
s3.upload_file('scripts/cleanup_v2_patterns.py', S3_BUCKET, 'cleanup_v2_patterns.py')

print("Launching EC2...")
response = ec2.run_instances(
    ImageId=AMI_ID, InstanceType='t3.medium', MinCount=1, MaxCount=1,
    SubnetId=SUBNET_ID, SecurityGroupIds=[SECURITY_GROUP_ID],
    IamInstanceProfile={'Name': 'fraud-detection-ec2-profile'},
    UserData="#!/bin/bash\nyum install -y python3.11 python3.11-pip\npip3.11 install gremlinpython",
    TagSpecifications=[{'ResourceType': 'instance', 'Tags': [{'Key': 'Name', 'Value': 'v2-cleanup'}]}]
)

instance_id = response['Instances'][0]['InstanceId']
print(f"Instance: {instance_id}")

ec2.get_waiter('instance_running').wait(InstanceIds=[instance_id])
print("Waiting for SSM...")
for _ in range(30):
    try:
        if ssm.describe_instance_information(Filters=[{'Key': 'InstanceIds', 'Values': [instance_id]}])['InstanceInformationList']:
            break
    except:
        pass
    time.sleep(10)

time.sleep(30)

print("Running cleanup...")
response = ssm.send_command(
    InstanceIds=[instance_id],
    DocumentName='AWS-RunShellScript',
    Parameters={'commands': [f"aws s3 cp s3://{S3_BUCKET}/cleanup_v2_patterns.py /tmp/ && python3.11 /tmp/cleanup_v2_patterns.py"]},
    TimeoutSeconds=300
)

command_id = response['Command']['CommandId']
while True:
    time.sleep(10)
    try:
        output = ssm.get_command_invocation(CommandId=command_id, InstanceId=instance_id)
        if output['Status'] in ['Success', 'Failed', 'Cancelled', 'TimedOut']:
            print(f"\nStatus: {output['Status']}")
            print(output['StandardOutputContent'])
            break
    except:
        pass

ec2.terminate_instances(InstanceIds=[instance_id])
print("Done")

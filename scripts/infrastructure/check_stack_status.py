#!/usr/bin/env python3
import boto3
import sys

cf = boto3.client('cloudformation', region_name='us-east-1')

try:
    response = cf.describe_stack_resources(StackName='rural-bank-fraud-detection')
    print("\nStack Resources Status:")
    print("=" * 80)
    for resource in response['StackResources']:
        status = resource['ResourceStatus']
        logical_id = resource['LogicalResourceId']
        resource_type = resource['ResourceType']
        reason = resource.get('ResourceStatusReason', '')
        
        print(f"{logical_id:40s} {status:25s} {resource_type}")
        if reason and 'FAILED' in status:
            print(f"  Reason: {reason}")
    
    print("\n" + "=" * 80)
    print("\nRecent Events:")
    print("=" * 80)
    events = cf.describe_stack_events(StackName='rural-bank-fraud-detection')['StackEvents'][:10]
    for event in events:
        timestamp = event['Timestamp'].strftime('%H:%M:%S')
        logical_id = event['LogicalResourceId']
        status = event['ResourceStatus']
        reason = event.get('ResourceStatusReason', '')
        print(f"{timestamp} - {logical_id:40s} {status}")
        if reason:
            print(f"         {reason}")
            
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)

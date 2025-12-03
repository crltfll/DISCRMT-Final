#!/usr/bin/env python3
"""Delete CloudFormation stack and wait for completion."""

import boto3
import time
import sys

def delete_and_wait(stack_name, region='us-east-1'):
    """Delete stack and wait for completion."""
    cf = boto3.client('cloudformation', region_name=region)
    
    try:
        # Check if stack exists
        stacks = cf.describe_stacks(StackName=stack_name)['Stacks']
        status = stacks[0]['StackStatus']
        
        print(f"Current stack status: {status}")
        
        if status == 'DELETE_IN_PROGRESS':
            print("Stack deletion already in progress...")
        elif status == 'DELETE_COMPLETE':
            print("Stack already deleted!")
            return True
        else:
            print(f"Deleting stack '{stack_name}'...")
            cf.delete_stack(StackName=stack_name)
        
        # Wait for deletion
        print("Waiting for deletion to complete (this may take a few minutes)...")
        waiter = cf.get_waiter('stack_delete_complete')
        waiter.wait(
            StackName=stack_name,
            WaiterConfig={'Delay': 10, 'MaxAttempts': 60}
        )
        
        print(f"✓ Stack '{stack_name}' deleted successfully!")
        return True
        
    except cf.exceptions.ClientError as e:
        if 'does not exist' in str(e):
            print(f"✓ Stack '{stack_name}' does not exist (already deleted)")
            return True
        else:
            print(f"✗ Error: {e}")
            return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

if __name__ == '__main__':
    stack_name = sys.argv[1] if len(sys.argv) > 1 else 'rural-bank-fraud-detection'
    region = sys.argv[2] if len(sys.argv) > 2 else 'us-east-1'
    
    success = delete_and_wait(stack_name, region)
    sys.exit(0 if success else 1)

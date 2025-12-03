#!/usr/bin/env python3
"""
Verify AWS Configuration using boto3 (doesn't require AWS CLI in PATH)

This script verifies AWS credentials are configured by using boto3 directly,
which reads from the same config files as AWS CLI.
"""

import boto3
import sys
from botocore.exceptions import NoCredentialsError, ClientError


def verify_aws_config():
    """Verify AWS configuration using boto3."""
    print("\n" + "=" * 70)
    print("AWS Configuration Verification (using boto3)")
    print("=" * 70 + "\n")
    
    try:
        # Try to get caller identity
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        
        print("✓ AWS Credentials: CONFIGURED")
        print(f"  Account ID: {identity['Account']}")
        print(f"  User ARN: {identity['Arn']}")
        print(f"  User ID: {identity['UserId']}")
        
        # Check region
        session = boto3.Session()
        region = session.region_name
        
        if region:
            print(f"\n✓ AWS Region: {region}")
            if region != 'us-east-1':
                print(f"  ⚠ Warning: Region is {region}, but us-east-1 is recommended")
        else:
            print("\n✗ AWS Region: NOT SET")
            print("  Please set region to us-east-1")
            return False
        
        # Check Bedrock access (optional)
        print("\nChecking Bedrock access...")
        try:
            bedrock = boto3.client('bedrock', region_name='us-east-1')
            models = bedrock.list_foundation_models()
            claude_models = [m for m in models.get('modelSummaries', []) if 'claude' in m.get('modelId', '').lower()]
            
            if claude_models:
                print(f"✓ Bedrock Access: ENABLED ({len(claude_models)} Claude models available)")
            else:
                print("⚠ Bedrock Access: No Claude models found")
                print("  You may need to enable model access in Bedrock console")
        except Exception as e:
            print(f"⚠ Bedrock Access: Could not verify ({str(e)[:50]}...)")
            print("  This is optional for Milestone 2")
        
        print("\n" + "=" * 70)
        print("✓ AWS Configuration is READY for deployment!")
        print("=" * 70)
        print("\nYou can proceed with deployment:")
        print("  python scripts/deploy_milestone2.py")
        
        return True
        
    except NoCredentialsError:
        print("✗ AWS Credentials: NOT CONFIGURED")
        print("\nPlease configure AWS credentials:")
        print("  aws configure")
        print("\nOr set environment variables:")
        print("  AWS_ACCESS_KEY_ID")
        print("  AWS_SECRET_ACCESS_KEY")
        print("  AWS_DEFAULT_REGION")
        return False
        
    except ClientError as e:
        print(f"✗ AWS Configuration Error: {e}")
        print("\nPlease check your AWS credentials and permissions")
        return False
        
    except Exception as e:
        print(f"✗ Unexpected Error: {e}")
        return False


if __name__ == '__main__':
    success = verify_aws_config()
    sys.exit(0 if success else 1)

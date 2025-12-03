# Infrastructure & Deployment Guide

## Overview
This directory contains the Infrastructure-as-Code (IaC) templates and scripts required to provision the AWS environment for the Fraud Detection System.

## Key Files
*   **`neptune-stack.yaml`**: The master CloudFormation template. It provisions:
    *   **VPC**: A secure, isolated network (10.0.0.0/16).
    *   **Neptune Cluster**: The Graph Database engine (db.t3.medium).
    *   **S3 Bucket**: Storage for bulk loading and script staging.
    *   **IAM Roles**: Permissions for Neptune to read S3 and for EC2 to access both.
    *   **Security Groups**: Firewall rules allowing traffic on port 8182.

## Deployment Instructions

### 1. Prerequisites
*   AWS CLI installed and configured.
*   Python 3.11+ with `boto3`.

### 2. Deploy the Stack
Use the provided script in `scripts/infrastructure/`:
```bash
python scripts/infrastructure/deploy_neptune_stack.py --stack-name rural-bank-fraud-stack
```

### 3. Verify Deployment
Check the status of the stack:
```bash
python scripts/infrastructure/check_stack_status.py
```

### 4. Clean Up
To destroy all resources and stop billing:
```bash
python scripts/infrastructure/delete_stack.py
```

## Architecture Diagram
```text
[Local Machine] --(HTTPS)--> [AWS API Gateway / SSM]
                                     |
                                     v
[VPC 10.0.0.0/16] --------------------------------------------
|                                                            |
|   [Public Subnet]              [Private Subnet]            |
|          |                            |                    |
|   (Ephemeral EC2) --(8182)--> (Neptune Cluster)            |
|          ^                            ^                    |
|          |                            |                    |
-----------|----------------------------|---------------------
           |                            |
      (S3 Bucket) <----------------------
```

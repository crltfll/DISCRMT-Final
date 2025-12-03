# Phase 4: Infrastructure & Scripting Architecture

## 1. Overview
This document details the **Infrastructure-as-Code (IaC)** and **Scripting Architecture** that powers the project. Unlike a local database, AWS Neptune resides in a Virtual Private Cloud (VPC) and is **not directly accessible** from the public internet.

This constraint dictates the entire scripting architecture: **To talk to Neptune, we must be inside the VPC.**

## 2. The "Jump Box" Pattern
Because we cannot connect to Neptune directly from a local laptop, we use an **Ephemeral EC2 Instance** (Jump Box) as a bridge.

### The Problem
*   **Neptune Endpoint:** `rural-bank...cluster...us-east-1.neptune.amazonaws.com`
*   **Access:** Only allowed from within the specific VPC Security Group.
*   **Local Machine:** Outside the VPC. Connection refused.

### The Solution: Ephemeral EC2
For every major operation (Augmentation, Detection), the scripts follow this sequence:
1.  **Launch:** Spin up a temporary EC2 instance *inside* the same VPC as Neptune.
2.  **Upload:** Push the necessary Python scripts to the EC2 instance via S3.
3.  **Execute:** Run the scripts on the EC2 instance (which *can* talk to Neptune).
4.  **Download:** Pull the results back to the local machine.
5.  **Terminate:** Destroy the EC2 instance to save costs.

## 3. Chronological Process Flow

### Step 1: Infrastructure Setup (CloudFormation)
Before any scripts run, the AWS environment is provisioned using CloudFormation.
*   **Template:** `infrastructure/neptune-stack.yaml` (Conceptual)
*   **Resources Created:**
    *   **VPC & Subnets:** The isolated network.
    *   **Neptune Cluster:** The Graph Database.
    *   **S3 Bucket:** `rural-bank-fraud-detection-data...` for staging scripts and data.
    *   **IAM Roles:**
        *   `NeptuneLoadRole`: Allows Neptune to read from S3.
        *   `EC2Role`: Allows the Jump Box to read S3 and talk to Neptune.
    *   **Security Groups:** Firewall rules allowing EC2 -> Neptune traffic on port 8182.

### Step 2: The Deployment Orchestrator
*   **Script:** `scripts/detection/deploy_complete_fraud_detection_pipeline.py`
*   **Role:** The "General" that commands the entire operation.
*   **Logic:**
    1.  Calls `deploy_cleanup_v2.py` (Launch EC2 -> Clean Graph -> Terminate).
    2.  Calls `deploy_and_augment_neptune.py` (Launch EC2 -> Inject Needles -> Terminate).
    3.  Calls `deploy_fraud_detection_final.py` (Launch EC2 -> Run Detection -> Terminate).

### Step 3: The "Deploy & Run" Pattern (Technical Deep Dive)
Let's look at `scripts/detection/deploy_and_run_fraud_detection.py` as the prime example of this architecture.

#### 3.1. Provisioning (`launch_ec2_instance`)
*   **Action:** Uses `boto3` to request an `t3.medium` instance.
*   **Key Config:**
    *   `ImageId`: Amazon Linux 2023 AMI.
    *   `SecurityGroupIds`: Must match the Neptune VPC security group.
    *   `IamInstanceProfile`: Must have S3 read/write permissions.
    *   `UserData`: A bash script that runs on startup to install dependencies:
        ```bash
        #!/bin/bash
        pip3 install gremlinpython boto3 pandas pyyaml
        ```

#### 3.2. Staging (`upload_to_s3`)
*   **Action:** Zips the local `scripts/` folder and uploads it to S3.
*   **Why:** The EC2 instance starts empty. It needs the code.
*   **S3 Path:** `s3://rural-bank.../scripts/fraud_detection_bundle.zip`

#### 3.3. Remote Execution (SSM / UserData)
*   **Action:** The script waits for the EC2 instance to be "Running".
*   **Command:** It uses **AWS Systems Manager (SSM)** or SSH (depending on config) to run:
    ```bash
    aws s3 cp s3://.../bundle.zip .
    unzip bundle.zip
    python3 scripts/detection/run_fraud_detection.py --neptune-endpoint ...
    ```

#### 3.4. Result Retrieval
*   **Action:** The remote script saves results to a local JSON file on the EC2 instance, then uploads it to S3.
*   **Local Action:** The orchestrator downloads this JSON from S3 to `data/fraud_detection_results/`.

#### 3.5. Cleanup (`terminate_instance`)
*   **Action:** Calls `ec2.terminate_instances()`.
*   **Justification:** Prevents "zombie" instances from running up the AWS bill.

## 4. Key Files & Dependencies

| File | Role | Dependencies |
| :--- | :--- | :--- |
| `scripts/detection/deploy_*.py` | **Local Orchestrators**. They run on your laptop. | `boto3` (AWS SDK) |
| `scripts/detection/run_*.py` | **Remote Executors**. They run on the EC2 instance. | `gremlinpython`, `pandas` |
| `scripts/utils/verify_aws_config.py` | **Helper Library**. Contains shared logic for S3 uploads and EC2 management. | `boto3` |

## 5. Technical Justification Summary
*   **Why EC2?** Neptune is VPC-bound. We need a bridge.
*   **Why Ephemeral?** We only need the compute power for the duration of the scan (minutes). Keeping a server running 24/7 is wasteful.
*   **Why S3?** It acts as the "Drop Box" to transfer code *into* the VPC and results *out* of the VPC.
*   **Why Python?** Unified language for both Infrastructure automation (`boto3`) and Graph Logic (`gremlinpython`).

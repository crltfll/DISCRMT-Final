# Graph-Based Fraud Detection System - Final Demo Package

## Overview
This package contains the complete source code, documentation, infrastructure templates, and data for the Graph-Based Fraud Detection System. This project demonstrates the use of AWS Neptune and Gremlin to detect complex financial crime patterns (Structuring, Dormant Reactivation, Device Anomalies, and OFW Patterns).

## Directory Structure

### 1. Documentation (`/documentation`)
Detailed guides for every phase of the project:
*   `01_project_overview.md`: High-level summary and architecture.
*   `02_data_generation.md`: Explanation of the synthetic data generation.
*   `03_etl_pipeline.md`: Guide to the ETL process (CSV -> Neptune).
*   `04_fraud_detection_poc.md`: Deep dive into the fraud heuristics and augmentation.
*   `05_scripting_architecture.md`: Explanation of the EC2/S3 infrastructure automation.

### 2. Scripts (`/scripts`)
Organized by function:
*   **`etl/`**: Scripts for transforming CSVs and loading them into Neptune (`run_etl.py`, `map_entities.py`).
*   **`generation/`**: Scripts for generating synthetic data (`generate_all_data.py`).
*   **`detection/`**: Orchestrators for the fraud detection pipeline (`deploy_complete_fraud_detection_pipeline.py`).
    *   **`heuristics/`**: The core logic for the 4 detection algorithms (`detect_structuring.py`, etc.).
*   **`infrastructure/`**: CloudFormation and stack management scripts (`deploy_neptune_stack.py`).
*   **`utils/`**: Helper scripts for AWS configuration and verification.

### 3. Data (`/data`)
*   `generated/`: The "Haystack" - Raw CSV files representing legitimate banking data.
*   `schema_mapping.yaml`: The contract defining how CSVs map to Graph Nodes/Edges.

### 4. Results (`/results`)
*   `fraud_detection_results/`: The final output of the detection pipeline.
    *   `comprehensive_report.txt`: Summary of all findings.
    *   `*.json`: Detailed lists of flagged transactions for each heuristic.

### 5. Notebooks (`/notebooks`)
*   `data_generator.ipynb`: The interactive notebook for data generation.
*   `core_modules/`: Python modules used by the generator (`add_*.py`).
*   `demos/`: Prototype scripts (`demo_*.py`).
*   `tests/`: Unit tests for the generator logic.

### 6. Infrastructure (`/infrastructure`)
*   `neptune-stack.yaml`: CloudFormation templates for provisioning the AWS environment.

## How to Run

### Prerequisites
*   AWS Credentials configured (`~/.aws/credentials`).
*   Python 3.11+ installed.
*   Dependencies: `boto3`, `gremlinpython`, `pandas`, `pyyaml`.

### Step 1: Generate Data (Optional)
If you want to regenerate the "Haystack":
```bash
python scripts/generation/generate_all_data.py
```

### Step 2: Run ETL Pipeline
To load the data into Neptune:
```bash
python scripts/etl/run_etl.py --schema data/generated/schema_mapping.yaml ...
```
*(See `documentation/03_etl_pipeline.md` for full arguments)*

### Step 3: Run Fraud Detection PoC
To inject fraud patterns and run detection:
```bash
python scripts/detection/deploy_complete_fraud_detection_pipeline.py
```
This will:
1.  Launch an EC2 instance.
2.  Inject "Needle" fraud patterns.
3.  Run the detection algorithms.
4.  Download results to `results/fraud_detection_results`.

## Key Findings
The system successfully identifies:
*   **Structuring:** Accounts splitting large sums into <500k transactions.
*   **Dormant Reactivation:** Inactive accounts suddenly receiving large deposits.
*   **Device Anomalies:** Devices used by >110 distinct accounts.
*   **OFW Patterns:** Legitimate overseas transfers (marked for false positive reduction).

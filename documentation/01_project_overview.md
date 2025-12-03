# Project Overview: Graph-Based Fraud Detection System

## 1. Executive Summary
This project implements a sophisticated **Graph-Based Fraud Detection System** designed to identify complex financial crime patterns that traditional rule-based systems often miss. By leveraging **AWS Neptune** (Graph Database) and **Gremlin** traversal queries, the system can detect structural anomalies such as "smurfing" (structuring), dormant account reactivation, and organized fraud rings sharing devices.

The core philosophy of this Proof of Concept (PoC) is the **"Needle in a Haystack"** strategy:
1.  **The Haystack:** A massive volume of synthetic, legitimate banking data (16,000+ accounts, millions of transactions) to simulate a real-world environment.
2.  **The Needles:** Specific, logically constructed fraud patterns injected into the graph to test detection capabilities.
3.  **The Magnet:** A suite of graph algorithms tuned to find these specific topological patterns amidst the noise.

## 2. System Architecture

### 2.1 Technology Stack
*   **Language:** Python 3.11
*   **Database:** AWS Neptune (Graph Database)
*   **Query Language:** Gremlin (Apache TinkerPop)
*   **Infrastructure:** AWS EC2 (Compute), S3 (Storage), IAM (Security)
*   **Data Processing:** Pandas, PyYAML

### 2.2 The 3-Phase Pipeline
The project is structured into three distinct, sequential phases. Each phase is handled by a dedicated orchestration script.

| Phase | Name | Orchestrator Script | Description |
| :--- | :--- | :--- | :--- |
| **1** | **Data Generation** | `notebooks/generate_all_data.py` | Generates raw CSV data representing legitimate banking activity (The Haystack). |
| **2** | **ETL Pipeline** | `scripts/run_etl.py` | Transforms relational CSV data into Graph Nodes/Edges and bulk loads them into Neptune. |
| **3** | **Fraud Detection** | `scripts/deploy_complete_fraud_detection_pipeline.py` | Injects specific fraud patterns (The Needles) and runs detection algorithms (The Magnet). |

## 3. The "Mix and Match" Data Strategy
A critical design decision in this project is the separation of "Volume" and "Logic".

*   **Base Data (Volume):** The initial generation phase creates the volume required to test performance and scalability. However, this data is largely random and "clean".
*   **Augmentation (Logic):** The fraud detection phase begins by **injecting** specific, highly detailed fraud scenarios (`scripts/augment_fraud_patterns_v2.py`). This ensures that the detectors have valid, deterministic targets to find.

## 4. Key Fraud Heuristics
The system is designed to detect four specific typologies:

1.  **Structuring (Smurfing):** Breaking large transfers into multiple small transactions to evade reporting thresholds.
2.  **Dormant Account Reactivation:** Sudden, large activity in accounts that have been inactive for 90+ days.
3.  **Device Anomalies:** A single device being used to access an impossible number of distinct accounts (e.g., >10) in a short window.
4.  **OFW Remittance (False Positive Reduction):** Identifying legitimate regular overseas transfers to prevent them from being flagged as money laundering.

## 5. Directory Structure
*   `data/generated/`: Raw CSV outputs from Phase 1.
*   `data/neptune_bulk_load/`: Formatted Node/Edge files from Phase 2.
*   `notebooks/`: Jupyter notebooks for data generation logic.
*   `scripts/`: Python scripts for ETL, deployment, and detection.
    *   `fraud_detection/`: Core logic for the 4 heuristics.
*   `documentation/`: Technical documentation (You are here).

# Phase 2: ETL Pipeline (The Conversion)

## 1. Overview
The ETL (Extract, Transform, Load) pipeline is responsible for converting the relational CSV data from Phase 1 into a Property Graph format suitable for AWS Neptune.

*   **Primary Orchestrator:** `scripts/etl/run_etl.py`
*   **Input:** `data/generated/*.csv` and `schema_mapping.yaml`
*   **Output:** `data/neptune_bulk_load/nodes.csv` and `edges.csv`
*   **Destination:** AWS Neptune Graph Database

## 2. Pipeline Steps

### Step 1: Schema Validation
*   **Script:** `scripts/etl/validate_schema.py`
*   **Function:** Checks that the generated CSVs match the definitions in `schema_mapping.yaml`.
*   **Checks:**
    *   File existence.
    *   Column presence.
    *   Data type correctness (e.g., ensuring `amount` is a float).
    *   Foreign key integrity (optional but recommended).

### Step 2: Entity Mapping (Transformation)
*   **Script:** `scripts/etl/map_entities.py`
*   **Function:** Converts rows to vertices and relationships to edges.
*   **Logic:**
    *   **Nodes:** Each row in `accounts.csv` becomes a Vertex with label `Account`.
    *   **Direct Edges:** Uses Foreign Keys.
        *   `transactions.account_id` -> Creates `SENT` edge from Account to Transaction.
    *   **Aggregated Edges:** Derives edges from patterns.
        *   **`USES_DEVICE`**: Aggregates all transactions where Account A used Device D. Creates a single edge with properties like `frequency` and `last_used`.

### Step 3: Bulk Load Formatting
The mapper outputs two specific files optimized for the Neptune Bulk Loader:
1.  **`nodes.csv`**: Contains all vertices.
    *   Headers: `~id`, `~label`, `property_1`, `property_2`...
2.  **`edges.csv`**: Contains all relationships.
    *   Headers: `~id`, `~from`, `~to`, `~label`, `property_1`...

### Step 4: Loading to Neptune
*   **Script:** `scripts/etl/load_to_neptune.py`
*   **Process:**
    1.  **S3 Upload:** Uploads `nodes.csv` and `edges.csv` to the configured S3 bucket (`rural-bank-fraud-detection-data...`).
    2.  **Loader Trigger:** Sends a POST request to the Neptune Loader Endpoint to instruct it to pull data from S3.
    3.  **Monitoring:** Polls the loader status until completion.

### Step 5: Graph Validation
*   **Script:** `scripts/etl/validate_graph.py`
*   **Function:** Queries Neptune to verify the counts match the source CSVs.
    *   *Example:* If `accounts.csv` has 16,000 rows, Neptune must have 16,000 `Account` vertices.

## 3. Execution
To run the full ETL pipeline:
```bash
python scripts/etl/run_etl.py \
  --schema data/generated/schema_mapping.yaml \
  --csv-dir data/generated \
  --output-dir data/neptune_bulk_load \
  --neptune-endpoint <your-endpoint> \
  --s3-bucket <your-bucket> \
  --iam-role-arn <your-role-arn>
```

## 4. Key Graph Topology
The resulting graph has the following structure:
*   `(:Account) -[:SENT]-> (:Transaction)`
*   `(:Transaction) -[:RECEIVED]-> (:Account)`
*   `(:Account) -[:USES_DEVICE]-> (:Device)`
*   `(:Transaction) -[:PROCESSED_BY]-> (:Employee)`
*   `(:Account) -[:LOCATED_AT]-> (:Branch)`
*   `(:Account) -[:HAS_LOAN]-> (:Loan)`

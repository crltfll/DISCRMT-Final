# Phase 1: Data Generation (The Haystack)

## 1. Overview
The Data Generation phase is responsible for creating the "background noise" or "Haystack" of the banking system. It generates a large volume of synthetic data representing legitimate customers, accounts, and transactions.

*   **Primary Script:** `scripts/generation/generate_all_data.py`
*   **Output Location:** `data/generated/`
*   **Output Format:** CSV Files

## 2. Generation Logic
The script uses the `Faker` library and `numpy` to generate realistic-looking data with consistent relationships.

### 2.1 Entities Generated
| Entity | Source File | Key Attributes | Count (Approx) |
| :--- | :--- | :--- | :--- |
| **Branches** | `branches.csv` | `branch_code`, `location`, `lat/long` | 20 |
| **Employees** | `employees.csv` | `emp_id`, `role` (Teller, Manager), `branch_code` | 100 |
| **Accounts** | `accounts.csv` | `account_id`, `balance`, `opening_date`, `type` | 16,000 |
| **Devices** | `devices.csv` | `device_id`, `type` (Mobile/Desktop) | 20,000 |
| **Transactions** | `transactions.csv` | `txn_id`, `amount`, `timestamp`, `type` | ~100,000+ |
| **Loans** | `loans.csv` | `loan_id`, `amount`, `status`, `sector` | ~5,000 |

### 2.2 Relationship Logic
The generator ensures referential integrity:
*   Every **Account** belongs to a valid **Branch**.
*   Every **Transaction** references a valid **Account**.
*   **Employees** are assigned to specific **Branches**.
*   **Loans** are linked to valid **Accounts**.

### 2.3 The "Haystack" Limitation
While `generate_all_data.py` creates volume, it has a specific limitation regarding fraud:
*   **Random Labeling:** It randomly selects ~20 transactions and sets `is_fraud=True`.
*   **Lack of Topology:** It **does not** generate the complex graph structures (e.g., splitting 100k into four 25k transfers) required for logic-based detection.
*   **Result:** This data serves as the *background* against which fraud must be detected, but it does not contain the *test cases* for the graph algorithms. Those are added in Phase 3.

## 3. Schema Definition
The schema is defined in `data/generated/schema_mapping.yaml`. This file serves as the contract between the Generation phase and the ETL phase.

### Example Schema Entry (Transaction)
```yaml
transactions:
  source_file: transactions.csv
  node_label: Transaction
  primary_key: txn_id
  fields:
    txn_id: {type: string, required: true}
    account_id: {type: string, required: true}
    amount: {type: float, required: true}
    timestamp: {type: datetime, format: '%Y-%m-%dT%H:%M:%S'}
    device_id: {type: string, required: false}
    ip_address: {type: string, required: false, default: null} # Note: Often null in base data
```

## 4. Execution
To run the data generation:
```bash
python scripts/generation/generate_all_data.py
```
This will overwrite any existing CSV files in `data/generated/`.

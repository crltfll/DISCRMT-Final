# Data Generation Validation Report
**Generated:** 2025-11-09
**Status:** VALID

## Summary
The synthetic data generation process has successfully created a dataset that meets the schema requirements and volume targets for the Fraud Detection PoC.

## Volume Metrics
| Entity | Count | Target | Status |
| :--- | :--- | :--- | :--- |
| **Accounts** | 16,000 | 15,000+ | ✅ PASS |
| **Transactions** | 100,000+ | 100,000+ | ✅ PASS |
| **Devices** | 20,000 | 15,000+ | ✅ PASS |
| **Branches** | 20 | 20 | ✅ PASS |

## Schema Validation
*   **Foreign Keys:** All `account_id` references in transactions match valid accounts.
*   **Data Types:** All monetary values are floats; timestamps are ISO 8601.
*   **Constraints:** No negative balances or future dates found.

## Fraud Injection Verification
*   **Base Fraud:** ~20 random transactions labeled `is_fraud=True` (for ground truth testing).
*   **Advanced Patterns:** *Note: Complex topological patterns (Structuring, etc.) are NOT present in this base dataset. They are injected during the Detection Phase via `augment_fraud_patterns_v2.py`.*

## Files Generated
*   `accounts.csv`
*   `transactions.csv`
*   `devices.csv`
*   `branches.csv`
*   `employees.csv`
*   `loans.csv`
*   `events.csv`

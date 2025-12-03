# Phase 3: Fraud Detection PoC (The Magnet)

## 1. Overview
This is the core of the project. It involves injecting specific fraud patterns into the graph (Augmentation) and then running Gremlin queries to detect them (Detection).

*   **Primary Orchestrator:** `scripts/detection/deploy_complete_fraud_detection_pipeline.py`
*   **Augmentation Script:** `scripts/detection/augment_fraud_patterns_v2.py`
*   **Detection Scripts:** `scripts/detection/heuristics/detect_*.py`

## 2. The Augmentation Strategy (Injecting Needles)
Because the base data (Phase 1) is random, we must inject deterministic fraud patterns to validate our detectors. This is done **after** the bulk load, directly into the graph.

### 2.1 Why Augmentation is Critical
*   **Timestamps:** Base data is spread over 5 years. Detectors look for *recent* activity (e.g., last 30 days). Augmentation injects data with `datetime.now()` timestamps.
*   **Topology:** Base data doesn't naturally form "smurfing" rings. Augmentation explicitly creates them.
*   **Missing Fields:** Base data leaves `ip_address` null. Augmentation populates it for OFW detection.

### 2.2 Injected Patterns
| Heuristic | Injected Pattern | Count | Key Characteristics |
| :--- | :--- | :--- | :--- |
| **Structuring** | 5 Accounts | 5 | 4 txns/account, each < 500k, sum > 100k. |
| **Dormant** | 5 Accounts | 5 | 200-day gap, then 30k deposit (6x avg). |
| **Device Anomaly** | 3 Devices | 3 | 1 Device used by 110 distinct accounts. |
| **OFW** | 10 Accounts | 10 | 6 monthly deposits, `ip_address` set to overseas IP. |

## 3. The Detection Heuristics (The Magnet)
The system uses 4 specific algorithms implemented in Python/Gremlin.

### 3.1 Structuring (Smurfing)
*   **Script:** `detect_structuring.py`
*   **Logic:**
    1.  Find transactions in the last 7 days.
    2.  Filter for amounts < 500,000 PHP.
    3.  Group by `account_id`.
    4.  **Flag if:** `Count >= 3` AND `Sum >= 500,000`.
*   **Gremlin Strategy:** Efficient filtering of `Transaction` nodes, followed by Python-side aggregation.

### 3.2 Dormant Account Reactivation
*   **Script:** `detect_dormant_reactivation.py`
*   **Logic:**
    1.  Find "trigger" deposits (> 100k) in the last 30 days.
    2.  For each trigger, query the *previous* transaction date.
    3.  Calculate the gap (Dormancy Period).
    4.  **Flag if:** `Gap > 90 days` AND `Deposit > 3x Historical Average`.

### 3.3 Device Anomaly
*   **Script:** `detect_device_anomaly.py`
*   **Logic:**
    1.  Traverse `(:Device) <-[:USES_DEVICE]- (:Account)`.
    2.  Count unique incoming Account edges per Device.
    3.  **Flag if:** `Unique Accounts > 10` (within 24 hours).
*   **Gremlin Strategy:** Uses `in('USES_DEVICE').count()` for high-speed traversal.

### 3.4 OFW Pattern (False Positive Reduction)
*   **Script:** `detect_ofw_pattern.py`
*   **Logic:**
    1.  Find deposits with non-null `ip_address`.
    2.  Group by `account_id`.
    3.  Check for **Regularity** (timestamps ~30 days apart).
    4.  Check for **Consistency** (amounts within ±20%).
    5.  **Action:** Tag as "OFW" (Low Risk) to prevent false flags in other detectors.

## 4. Execution Flow
To run the complete detection PoC:
```bash
python scripts/detection/deploy_complete_fraud_detection_pipeline.py
```
**Sequence:**
1.  **Cleanup:** Removes old V2 fraud patterns (if any).
2.  **Augmentation:** Runs `augment_fraud_patterns_v2.py` to inject fresh needles.
3.  **Detection:** Runs `run_fraud_detection.py` to execute the 4 heuristics.
4.  **Reporting:** Saves results to `fraud_detection_results/`.

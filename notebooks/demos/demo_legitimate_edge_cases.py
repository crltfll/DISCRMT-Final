#!/usr/bin/env python3
"""Demo script to test legitimate edge case generators"""
import json
from pathlib import Path

notebook_path = Path(__file__).parent / 'data_generator.ipynb'
with open(notebook_path, 'r', encoding='utf-8') as f:
    notebook = json.load(f)

new_cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "## Demo: Legitimate Edge Case Generators\n",
            "\n",
            "Test the OFW remittance, remote worker, and business seasonal generators."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Demo legitimate edge case generators\n",
            "print(\"=\"*80)\n",
            "print(\"DEMO: Legitimate Edge Case Generators\")\n",
            "print(\"=\"*80)\n",
            "\n",
            "# Create sample data for testing\n",
            "print(\"\\n1. Creating sample accounts, employees, devices, and branches...\")\n",
            "\n",
            "# Create sample accounts\n",
            "sample_accounts = pd.DataFrame([\n",
            "    {'account_id': 'A00001', 'member_id': 'M00001', 'account_type': 'SAVINGS', 'branch_code': 'ARGAO', 'opening_date': '2015-01-15', 'balance': 25000},\n",
            "    {'account_id': 'A00002', 'member_id': 'M00002', 'account_type': 'SAVINGS', 'branch_code': 'MINGLANILIA', 'opening_date': '2016-03-20', 'balance': 35000},\n",
            "    {'account_id': 'A00003', 'member_id': 'M00003', 'account_type': 'SAVINGS', 'branch_code': 'DALAGUETE', 'opening_date': '2017-06-10', 'balance': 18000},\n",
            "    {'account_id': 'A00004', 'member_id': 'M00004', 'account_type': 'SAVINGS', 'branch_code': 'ARGAO', 'opening_date': '2018-02-14', 'balance': 42000},\n",
            "    {'account_id': 'A00005', 'member_id': 'M00005', 'account_type': 'SAVINGS', 'branch_code': 'MINGLANILIA', 'opening_date': '2019-08-22', 'balance': 28000},\n",
            "])\n",
            "\n",
            "# Create sample employees\n",
            "sample_employees = pd.DataFrame([\n",
            "    {'emp_id': 'E001', 'name': 'Maria Santos', 'role': 'TELLER', 'branch_code': 'ARGAO', 'hire_date': '2015-01-10'},\n",
            "    {'emp_id': 'E002', 'name': 'Juan Cruz', 'role': 'TELLER', 'branch_code': 'MINGLANILIA', 'hire_date': '2016-02-15'},\n",
            "    {'emp_id': 'E003', 'name': 'Ana Reyes', 'role': 'TELLER', 'branch_code': 'DALAGUETE', 'hire_date': '2017-03-20'},\n",
            "])\n",
            "\n",
            "# Create sample devices\n",
            "sample_devices = pd.DataFrame([\n",
            "    {'device_id': 'D001', 'device_type': 'MOBILE_ANDROID', 'first_seen': '2020-01-01', 'last_seen': '2025-12-31'},\n",
            "    {'device_id': 'D002', 'device_type': 'MOBILE_IOS', 'first_seen': '2020-01-01', 'last_seen': '2025-12-31'},\n",
            "])\n",
            "\n",
            "# Create sample branches\n",
            "sample_branches = [\n",
            "    {'branch_code': 'ARGAO', 'name': 'Argao Head Office', 'location': 'Argao, Cebu', 'latitude': 9.8833, 'longitude': 123.6000},\n",
            "    {'branch_code': 'MINGLANILIA', 'name': 'Minglanilia Branch', 'location': 'Minglanilia, Cebu', 'latitude': 9.9167, 'longitude': 123.6167},\n",
            "    {'branch_code': 'DALAGUETE', 'name': 'Dalaguete Branch', 'location': 'Dalaguete, Cebu', 'latitude': 9.7667, 'longitude': 123.5333},\n",
            "]\n",
            "\n",
            "# Create empty transactions DataFrame\n",
            "sample_transactions = pd.DataFrame(columns=['txn_id', 'account_id', 'type', 'amount', 'timestamp', 'device_id', 'ip_address', 'branch_code', 'employee_id'])\n",
            "\n",
            "print(f\"  ✓ Created {len(sample_accounts)} accounts\")\n",
            "print(f\"  ✓ Created {len(sample_employees)} employees\")\n",
            "print(f\"  ✓ Created {len(sample_devices)} devices\")\n",
            "print(f\"  ✓ Created {len(sample_branches)} branches\")"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Test OFWRemittanceGenerator\n",
            "print(\"\\n\" + \"=\"*80)\n",
            "print(\"2. Testing OFWRemittanceGenerator\")\n",
            "print(\"=\"*80)\n",
            "\n",
            "ofw_generator = OFWRemittanceGenerator(\n",
            "    sample_accounts,\n",
            "    sample_employees,\n",
            "    sample_devices,\n",
            "    sample_branches\n",
            ")\n",
            "\n",
            "# Inject 2 OFW accounts with remittances from 2020-2021 (2 years)\n",
            "transactions_with_ofw, ofw_labels = ofw_generator.inject(\n",
            "    sample_transactions,\n",
            "    num_accounts=2,\n",
            "    start_txn_id=1,\n",
            "    start_date=datetime(2020, 1, 1),\n",
            "    end_date=datetime(2021, 12, 31)\n",
            ")\n",
            "\n",
            "print(\"\\nSample OFW transactions:\")\n",
            "print(transactions_with_ofw.head(3))\n",
            "print(\"\\nSample OFW labels:\")\n",
            "print(ofw_labels.head(3))"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Test RemoteWorkerGenerator\n",
            "print(\"\\n\" + \"=\"*80)\n",
            "print(\"3. Testing RemoteWorkerGenerator\")\n",
            "print(\"=\"*80)\n",
            "\n",
            "remote_generator = RemoteWorkerGenerator(\n",
            "    sample_accounts,\n",
            "    sample_employees,\n",
            "    sample_devices,\n",
            "    sample_branches\n",
            ")\n",
            "\n",
            "# Inject 2 remote worker accounts from 2020-2021\n",
            "transactions_with_remote, remote_labels = remote_generator.inject(\n",
            "    transactions_with_ofw,\n",
            "    num_accounts=2,\n",
            "    start_date=datetime(2020, 1, 1),\n",
            "    end_date=datetime(2021, 12, 31)\n",
            ")\n",
            "\n",
            "print(\"\\nSample remote worker transactions:\")\n",
            "print(transactions_with_remote.tail(3))\n",
            "print(\"\\nSample remote worker labels:\")\n",
            "print(remote_labels.head(3))"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Test BusinessSeasonalGenerator\n",
            "print(\"\\n\" + \"=\"*80)\n",
            "print(\"4. Testing BusinessSeasonalGenerator\")\n",
            "print(\"=\"*80)\n",
            "\n",
            "business_generator = BusinessSeasonalGenerator(\n",
            "    sample_accounts,\n",
            "    sample_employees,\n",
            "    sample_devices,\n",
            "    sample_branches\n",
            ")\n",
            "\n",
            "# Inject 1 business account from 2020-2021\n",
            "transactions_with_business, business_labels = business_generator.inject(\n",
            "    transactions_with_remote,\n",
            "    num_accounts=1,\n",
            "    start_date=datetime(2020, 1, 1),\n",
            "    end_date=datetime(2021, 12, 31)\n",
            ")\n",
            "\n",
            "print(\"\\nSample business seasonal transactions:\")\n",
            "print(transactions_with_business.tail(3))\n",
            "print(\"\\nSample business seasonal labels:\")\n",
            "print(business_labels.head(3))"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Summary statistics\n",
            "print(\"\\n\" + \"=\"*80)\n",
            "print(\"5. Summary Statistics\")\n",
            "print(\"=\"*80)\n",
            "\n",
            "# Combine all labels\n",
            "all_labels = pd.concat([ofw_labels, remote_labels, business_labels], ignore_index=True)\n",
            "\n",
            "print(f\"\\nTotal legitimate edge case transactions: {len(transactions_with_business)}\")\n",
            "print(f\"Total labels: {len(all_labels)}\")\n",
            "\n",
            "print(\"\\nLabel distribution:\")\n",
            "for fraud_type, count in all_labels['fraud_type'].value_counts().items():\n",
            "    pct = (count / len(all_labels)) * 100\n",
            "    print(f\"  - {fraud_type}: {count} ({pct:.1f}%)\")\n",
            "\n",
            "print(\"\\nAmount statistics by type:\")\n",
            "for fraud_type in all_labels['fraud_type'].unique():\n",
            "    type_txns = transactions_with_business[transactions_with_business['txn_id'].isin(\n",
            "        all_labels[all_labels['fraud_type'] == fraud_type]['txn_id']\n",
            "    )]\n",
            "    print(f\"  - {fraud_type}:\")\n",
            "    print(f\"      Mean: PHP {type_txns['amount'].mean():,.2f}\")\n",
            "    print(f\"      Min: PHP {type_txns['amount'].min():,.2f}\")\n",
            "    print(f\"      Max: PHP {type_txns['amount'].max():,.2f}\")\n",
            "\n",
            "print(\"\\n\" + \"=\"*80)\n",
            "print(\"✓ All legitimate edge case generators tested successfully!\")\n",
            "print(\"=\"*80)"
        ]
    }
]

notebook['cells'].extend(new_cells)

with open(notebook_path, 'w', encoding='utf-8') as f:
    json.dump(notebook, f, indent=1)

print("✓ Added demo cells for legitimate edge case generators")

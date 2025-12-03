#!/usr/bin/env python3
"""Add transaction generation execution code"""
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
            "### 6.5 Generate Complete Transaction Dataset"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Initialize transaction generator\n",
            "print(\"Initializing BaseTransactionGenerator...\")\n",
            "print(f\"Date range: {START_DATE.date()} to {END_DATE.date()}\")\n",
            "print(f\"Total days: {(END_DATE - START_DATE).days + 1}\")\n",
            "print(f\"Branches: {len(BRANCHES)}\")\n",
            "print(f\"Accounts: {len(accounts_df):,}\")\n",
            "print(f\"Employees: {len(employees_df)}\")\n",
            "print(f\"Devices: {len(devices_df):,}\")\n",
            "print()\n",
            "\n",
            "transaction_generator = BaseTransactionGenerator(\n",
            "    accounts_df=accounts_df,\n",
            "    employees_df=employees_df,\n",
            "    devices_df=devices_df,\n",
            "    branches=BRANCHES,\n",
            "    start_date=START_DATE,\n",
            "    end_date=END_DATE\n",
            ")\n",
            "\n",
            "print(\"✓ Transaction generator initialized\")\n",
            "print(f\"\\nAccount-device mapping: {len(transaction_generator.account_device_map)} accounts with devices\")"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Generate transactions with event modulation\n",
            "print(\"\\n\" + \"=\" * 70)\n",
            "print(\"GENERATING TRANSACTIONS WITH EVENT MODULATION\")\n",
            "print(\"=\" * 70)\n",
            "print()\n",
            "\n",
            "# This will take several minutes for 60 months of data\n",
            "transactions_df = transaction_generator.generate(\n",
            "    event_modulator=event_modulator\n",
            ")\n",
            "\n",
            "print(\"\\n\" + \"=\" * 70)\n",
            "print(\"TRANSACTION GENERATION COMPLETE\")\n",
            "print(\"=\" * 70)"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Display transaction statistics\n",
            "print(\"\\nTransaction Dataset Statistics:\")\n",
            "print(\"=\" * 70)\n",
            "\n",
            "print(f\"\\nTotal transactions: {len(transactions_df):,}\")\n",
            "\n",
            "print(f\"\\nDate range:\")\n",
            "print(f\"  - First transaction: {transactions_df['timestamp'].min()}\")\n",
            "print(f\"  - Last transaction: {transactions_df['timestamp'].max()}\")\n",
            "\n",
            "print(f\"\\nAmount statistics:\")\n",
            "print(f\"  - Mean: PHP {transactions_df['amount'].mean():,.2f}\")\n",
            "print(f\"  - Median: PHP {transactions_df['amount'].median():,.2f}\")\n",
            "print(f\"  - Min: PHP {transactions_df['amount'].min():,.2f}\")\n",
            "print(f\"  - Max: PHP {transactions_df['amount'].max():,.2f}\")\n",
            "print(f\"  - Total volume: PHP {transactions_df['amount'].sum():,.2f}\")\n",
            "\n",
            "print(f\"\\nTransaction type distribution:\")\n",
            "for txn_type in transactions_df['type'].value_counts().index:\n",
            "    count = transactions_df[transactions_df['type'] == txn_type].shape[0]\n",
            "    pct = (count / len(transactions_df)) * 100\n",
            "    avg_amount = transactions_df[transactions_df['type'] == txn_type]['amount'].mean()\n",
            "    print(f\"  - {txn_type}: {count:,} ({pct:.1f}%) - Avg: PHP {avg_amount:,.2f}\")\n",
            "\n",
            "print(f\"\\nBranch distribution:\")\n",
            "for branch in transactions_df['branch_code'].value_counts().index:\n",
            "    count = transactions_df[transactions_df['branch_code'] == branch].shape[0]\n",
            "    pct = (count / len(transactions_df)) * 100\n",
            "    print(f\"  - {branch}: {count:,} ({pct:.1f}%)\")\n",
            "\n",
            "print(f\"\\nDigital vs Branch transactions:\")\n",
            "digital_count = transactions_df['device_id'].notna().sum()\n",
            "branch_count = transactions_df['device_id'].isna().sum()\n",
            "print(f\"  - Digital (with device): {digital_count:,} ({(digital_count/len(transactions_df)*100):.1f}%)\")\n",
            "print(f\"  - Branch (no device): {branch_count:,} ({(branch_count/len(transactions_df)*100):.1f}%)\")\n",
            "\n",
            "print(f\"\\nEmployee processing:\")\n",
            "txns_with_employee = transactions_df['employee_id'].notna().sum()\n",
            "print(f\"  - Transactions with employee: {txns_with_employee:,} ({(txns_with_employee/len(transactions_df)*100):.1f}%)\")"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Analyze transaction volume over time\n",
            "print(\"\\nTransaction Volume Analysis:\")\n",
            "print(\"=\" * 70)\n",
            "\n",
            "# Convert timestamp to datetime\n",
            "transactions_df['timestamp_dt'] = pd.to_datetime(transactions_df['timestamp'])\n",
            "transactions_df['year_month'] = transactions_df['timestamp_dt'].dt.to_period('M')\n",
            "\n",
            "# Monthly transaction counts\n",
            "monthly_counts = transactions_df.groupby('year_month').size()\n",
            "\n",
            "print(f\"\\nMonthly transaction volume (first 12 months):\")\n",
            "for period, count in monthly_counts.head(12).items():\n",
            "    print(f\"  - {period}: {count:,} transactions\")\n",
            "\n",
            "print(f\"\\nMonthly statistics:\")\n",
            "print(f\"  - Mean: {monthly_counts.mean():,.0f} transactions/month\")\n",
            "print(f\"  - Min: {monthly_counts.min():,} transactions/month ({monthly_counts.idxmin()})\")\n",
            "print(f\"  - Max: {monthly_counts.max():,} transactions/month ({monthly_counts.idxmax()})\")"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Visualize transaction volume over time\n",
            "print(\"\\nGenerating transaction volume visualization...\")\n",
            "\n",
            "fig, axes = plt.subplots(2, 1, figsize=(14, 10))\n",
            "\n",
            "# Plot 1: Monthly transaction volume\n",
            "monthly_counts.plot(kind='bar', ax=axes[0], color='steelblue')\n",
            "axes[0].set_title('Monthly Transaction Volume (2020-2025)', fontsize=14, fontweight='bold')\n",
            "axes[0].set_xlabel('Month', fontsize=12)\n",
            "axes[0].set_ylabel('Number of Transactions', fontsize=12)\n",
            "axes[0].grid(axis='y', alpha=0.3)\n",
            "axes[0].tick_params(axis='x', rotation=45)\n",
            "\n",
            "# Add event markers\n",
            "# COVID-19 lockdown\n",
            "axes[0].axvspan(2, 4, alpha=0.2, color='red', label='COVID-19 Lockdown')\n",
            "# Typhoon Odette\n",
            "axes[0].axvspan(23, 24, alpha=0.2, color='orange', label='Typhoon Odette')\n",
            "axes[0].legend()\n",
            "\n",
            "# Plot 2: Transaction amount distribution\n",
            "transactions_df['amount'].hist(bins=50, ax=axes[1], color='green', alpha=0.7, edgecolor='black')\n",
            "axes[1].set_title('Transaction Amount Distribution', fontsize=14, fontweight='bold')\n",
            "axes[1].set_xlabel('Amount (PHP)', fontsize=12)\n",
            "axes[1].set_ylabel('Frequency', fontsize=12)\n",
            "axes[1].grid(axis='y', alpha=0.3)\n",
            "axes[1].set_xlim(0, 100000)  # Focus on 0-100K range\n",
            "\n",
            "plt.tight_layout()\n",
            "plt.savefig(OUTPUT_DIR / 'transaction_volume_analysis.png', dpi=150, bbox_inches='tight')\n",
            "print(f\"✓ Saved visualization to {OUTPUT_DIR / 'transaction_volume_analysis.png'}\")\n",
            "plt.show()"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Display sample transactions\n",
            "print(\"\\nSample Transactions (first 20):\")\n",
            "print(\"=\" * 70)\n",
            "sample_cols = ['txn_id', 'account_id', 'type', 'amount', 'timestamp', 'branch_code', 'device_id']\n",
            "print(transactions_df[sample_cols].head(20).to_string(index=False))"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Save transactions to CSV\n",
            "print(\"\\nSaving transactions to CSV...\")\n",
            "print(f\"File size estimate: ~{len(transactions_df) * 150 / 1024 / 1024:.1f} MB\")\n",
            "\n",
            "# Drop temporary columns before saving\n",
            "transactions_to_save = transactions_df.drop(['timestamp_dt', 'year_month'], axis=1, errors='ignore')\n",
            "\n",
            "transaction_generator.save(transactions_to_save, OUTPUT_FILES['transactions'])\n",
            "\n",
            "print(\"\\n\" + \"=\" * 70)\n",
            "print(\"TRANSACTION DATASET GENERATION COMPLETE ✓\")\n",
            "print(\"=\" * 70)\n",
            "print(f\"\\nGenerated {len(transactions_df):,} transactions\")\n",
            "print(f\"Saved to: {OUTPUT_FILES['transactions']}\")\n",
            "print(f\"\\nNext steps:\")\n",
            "print(\"  - Task 4: Generate loan data\")\n",
            "print(\"  - Task 5: Inject fraud patterns\")\n",
            "print(\"  - Task 6: Inject legitimate edge cases\")"
        ]
    }
]

notebook['cells'].extend(new_cells)

with open(notebook_path, 'w', encoding='utf-8') as f:
    json.dump(notebook, f, indent=1)

print("✓ Added transaction generation execution code")

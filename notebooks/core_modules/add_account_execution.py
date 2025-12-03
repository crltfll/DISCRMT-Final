#!/usr/bin/env python3
"""Add account generation execution cells"""
import json
from pathlib import Path

notebook_path = Path(__file__).parent / 'data_generator.ipynb'
with open(notebook_path, 'r', encoding='utf-8') as f:
    notebook = json.load(f)

new_cells = [
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Generate accounts\n",
            "account_generator = AccountGenerator(\n",
            "    num_accounts=NUM_ACCOUNTS,\n",
            "    account_type_dist=ACCOUNT_TYPE_DIST,\n",
            "    branches=BRANCHES,\n",
            "    start_date=datetime(2005, 1, 1),\n",
            "    end_date=END_DATE\n",
            ")\n",
            "accounts_df = account_generator.generate()\n",
            "\n",
            "# Display sample\n",
            "print(\"\\nAccount Data Sample (first 10):\")\n",
            "print(accounts_df.head(10).to_string(index=False))\n",
            "\n",
            "# Save to CSV\n",
            "account_generator.save(accounts_df, OUTPUT_FILES['accounts'])"
        ]
    }
]

notebook['cells'].extend(new_cells)

with open(notebook_path, 'w', encoding='utf-8') as f:
    json.dump(notebook, f, indent=1)

print("✓ Added account execution cells")

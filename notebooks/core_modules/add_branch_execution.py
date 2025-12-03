#!/usr/bin/env python3
"""Add branch generation execution cells"""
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
            "# Generate branches\n",
            "branch_generator = BranchGenerator(BRANCHES)\n",
            "branches_df = branch_generator.generate()\n",
            "\n",
            "# Display sample\n",
            "print(\"\\nBranch Data Sample:\")\n",
            "print(branches_df.to_string(index=False))\n",
            "\n",
            "# Save to CSV\n",
            "branch_generator.save(branches_df, OUTPUT_FILES['branches'])"
        ]
    }
]

notebook['cells'].extend(new_cells)

with open(notebook_path, 'w', encoding='utf-8') as f:
    json.dump(notebook, f, indent=1)

print("✓ Added branch execution cells")

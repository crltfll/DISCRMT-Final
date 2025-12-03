#!/usr/bin/env python3
"""
Script to add entity generator cells to the data_generator.ipynb notebook
"""
import json
from pathlib import Path

# Read the existing notebook
notebook_path = Path(__file__).parent / 'data_generator.ipynb'
with open(notebook_path, 'r', encoding='utf-8') as f:
    notebook = json.load(f)

# Define new cells to add
new_cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "## 5. Entity Generators\n",
            "\n",
            "Classes for generating bank infrastructure entities."
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 5.1 BranchGenerator"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "class BranchGenerator:\n",
            "    \"\"\"Generate branch data for Southern Cebu Rural Bank.\"\"\"\n",
            "    \n",
            "    def __init__(self, branches_config):\n",
            "        \"\"\"\n",
            "        Initialize BranchGenerator.\n",
            "        \n",
            "        Args:\n",
            "            branches_config: List of branch dictionaries with metadata\n",
            "        \"\"\"\n",
            "        self.branches_config = branches_config\n",
            "    \n",
            "    def generate(self):\n",
            "        \"\"\"\n",
            "        Generate branch data.\n",
            "        \n",
            "        Returns:\n",
            "            pd.DataFrame: Branch data with columns:\n",
            "                - branch_code: Unique branch identifier\n",
            "                - name: Branch name\n",
            "                - location: Branch location\n",
            "                - latitude: Geographic latitude\n",
            "                - longitude: Geographic longitude\n",
            "        \"\"\"\n",
            "        branches_df = pd.DataFrame(self.branches_config)\n",
            "        \n",
            "        print(f\"Generated {len(branches_df)} branches:\")\n",
            "        for _, branch in branches_df.iterrows():\n",
            "            print(f\"  - {branch['branch_code']}: {branch['name']} ({branch['location']})\")\n",
            "        \n",
            "        return branches_df\n",
            "    \n",
            "    def save(self, df, output_path):\n",
            "        \"\"\"\n",
            "        Save branch data to CSV.\n",
            "        \n",
            "        Args:\n",
            "            df: Branch DataFrame\n",
            "            output_path: Path to output CSV file\n",
            "        \"\"\"\n",
            "        df.to_csv(output_path, index=False)\n",
            "        print(f\"\\n✓ Saved branches to {output_path}\")\n",
            "\n",
            "# Test BranchGenerator\n",
            "print(\"BranchGenerator class loaded successfully!\")"
        ]
    }
]

# Add the new cells to the notebook
notebook['cells'].extend(new_cells)

# Write back to the notebook
with open(notebook_path, 'w', encoding='utf-8') as f:
    json.dump(notebook, f, indent=1)

print(f"✓ Added BranchGenerator to {notebook_path}")

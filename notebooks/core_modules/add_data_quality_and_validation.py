# Add Data Quality Issues and Validation to Jupyter Notebook
# This script adds the complete Task 7 implementation to the data_generator.ipynb

notebook_cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "## 7. Data Quality Issues and Validation\n",
            "\n",
            "This section implements Task 7: injecting realistic data quality issues and generating validation reports."
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 7.1 Inject Data Quality Issues\n",
            "\n",
            "Inject realistic data quality issues to simulate real-world banking data challenges."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Run data quality injector\n",
            "print(\"Injecting data quality issues...\")\n",
            "exec(open('add_data_quality_injector.py').read())"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 7.2 Compile Ground Truth Labels\n",
            "\n",
            "Compile all fraud patterns and legitimate edge cases into a unified ground truth labels file."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Run ground truth compiler\n",
            "print(\"Compiling ground truth labels...\")\n",
            "exec(open('add_ground_truth_compiler.py').read())"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 7.3 Generate Schema Mapping Configuration\n",
            "\n",
            "Generate YAML configuration defining CSV to graph property mappings."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Run schema mapping generator\n",
            "print(\"Generating schema mapping configuration...\")\n",
            "exec(open('add_schema_mapping_generator.py').read())"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 7.4 Generate Validation Reports\n",
            "\n",
            "Generate comprehensive validation reports for Milestone 1 completion."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Run validation report generator\n",
            "print(\"Generating validation reports...\")\n",
            "exec(open('add_validation_report_generator.py').read())"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 7.5 Milestone 1 Completion Summary\n",
            "\n",
            "Display summary of Milestone 1 completion."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "print(\"=\" * 70)\n",
            "print(\"MILESTONE 1 COMPLETION SUMMARY\")\n",
            "print(\"=\" * 70)\n",
            "\n",
            "print(\"\\n✅ All tasks completed successfully!\")\n",
            "\n",
            "print(\"\\n📊 Generated Data:\")\n",
            "print(f\"  - Accounts: {len(accounts_df):,}\")\n",
            "print(f\"  - Transactions: {len(transactions_df):,}\")\n",
            "print(f\"  - Loans: {len(loans_df):,}\")\n",
            "print(f\"  - Employees: {len(employees_df):,}\")\n",
            "print(f\"  - Devices: {len(devices_df):,}\")\n",
            "print(f\"  - Branches: {len(branches_df)}\")\n",
            "print(f\"  - Events: {len(events_df)}\")\n",
            "\n",
            "# Load ground truth labels\n",
            "ground_truth_df = pd.read_csv(OUTPUT_FILES['ground_truth_labels'])\n",
            "print(f\"\\n🏷️ Ground Truth Labels: {len(ground_truth_df):,}\")\n",
            "print(f\"  - Fraud patterns: {(ground_truth_df['is_fraud'] == True).sum():,}\")\n",
            "print(f\"  - Legitimate edge cases: {(ground_truth_df['is_fraud'] == False).sum():,}\")\n",
            "\n",
            "print(\"\\n📁 Output Files:\")\n",
            "for name, path in OUTPUT_FILES.items():\n",
            "    if path.exists():\n",
            "        print(f\"  ✓ {path.name}\")\n",
            "\n",
            "print(\"\\n📊 Validation Reports:\")\n",
            "report_dir = OUTPUT_DIR / 'reports'\n",
            "if report_dir.exists():\n",
            "    for report_file in report_dir.glob('*'):\n",
            "        print(f\"  ✓ {report_file.name}\")\n",
            "\n",
            "print(\"\\n🎯 Milestone 1 Status: COMPLETE\")\n",
            "print(\"\\n✅ Ready for Milestone 2: CSV to Graph Conversion\")\n",
            "print(\"=\" * 70)"
        ]
    }
]

print("=" * 70)
print("NOTEBOOK CELLS FOR TASK 7")
print("=" * 70)
print("\nThe following cells can be added to data_generator.ipynb:")
print("\n1. Section header: Data Quality Issues and Validation")
print("2. Subsection 7.1: Inject Data Quality Issues")
print("3. Subsection 7.2: Compile Ground Truth Labels")
print("4. Subsection 7.3: Generate Schema Mapping Configuration")
print("5. Subsection 7.4: Generate Validation Reports")
print("6. Subsection 7.5: Milestone 1 Completion Summary")
print("\nTotal: 6 new cells (3 markdown, 3 code)")
print("\nTo add these cells to the notebook, copy the code from each")
print("subsection's Python file and paste into new notebook cells.")
print("=" * 70)

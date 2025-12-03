# Demo: Data Quality Issues and Validation Report Generation
# This script demonstrates the complete workflow for Task 7

import sys
from pathlib import Path

print("=" * 70)
print("DEMO: DATA QUALITY ISSUES AND VALIDATION")
print("=" * 70)
print("\nThis demo shows the complete workflow for Task 7:")
print("  1. Inject realistic data quality issues")
print("  2. Compile ground truth labels")
print("  3. Generate schema mapping configuration")
print("  4. Create validation reports")
print("\n" + "=" * 70)

# Check if data files exist
OUTPUT_DIR = Path('../data/generated')
required_files = ['transactions.csv', 'employees.csv', 'accounts.csv']

print("\nChecking for required data files...")
all_exist = True
for filename in required_files:
    filepath = OUTPUT_DIR / filename
    if filepath.exists():
        print(f"  ✓ Found {filename}")
    else:
        print(f"  ❌ Missing {filename}")
        all_exist = False

if not all_exist:
    print("\n⚠ Warning: Some required files are missing.")
    print("   Please run the data generation notebooks first:")
    print("   - notebooks/add_entity_generators.py")
    print("   - notebooks/add_transaction_execution.py")
    print("   - notebooks/add_fraud_execution.py")
    print("   - notebooks/add_fraud_injectors.py (for fraud patterns)")
    print("   - notebooks/add_ofw_remittance_generator.py (for edge cases)")
    print("   - notebooks/add_remote_worker_generator.py")
    print("   - notebooks/add_business_seasonal_generator.py")
    print("\n" + "=" * 70)
    sys.exit(1)

print("\n✓ All required files found!")

# Step 1: Inject data quality issues
print("\n" + "=" * 70)
print("STEP 1: INJECT DATA QUALITY ISSUES")
print("=" * 70)
print("\nRunning add_data_quality_injector.py...")
print("This will:")
print("  - Remove device_id from 5% of transactions")
print("  - Remove branch_code from 2% of transactions")
print("  - Add accented characters to Filipino names")
print("  - Create timestamp format variations")

try:
    exec(open('add_data_quality_injector.py').read())
    print("\n✓ Data quality issues injected successfully!")
except Exception as e:
    print(f"\n❌ Error injecting data quality issues: {e}")
    sys.exit(1)

# Step 2: Compile ground truth labels
print("\n" + "=" * 70)
print("STEP 2: COMPILE GROUND TRUTH LABELS")
print("=" * 70)
print("\nRunning add_ground_truth_compiler.py...")
print("This will compile all fraud patterns and edge cases into")
print("ground_truth_labels.csv for validation.")

try:
    exec(open('add_ground_truth_compiler.py').read())
    print("\n✓ Ground truth labels compiled successfully!")
except Exception as e:
    print(f"\n❌ Error compiling ground truth labels: {e}")
    sys.exit(1)

# Step 3: Generate schema mapping
print("\n" + "=" * 70)
print("STEP 3: GENERATE SCHEMA MAPPING CONFIGURATION")
print("=" * 70)
print("\nRunning add_schema_mapping_generator.py...")
print("This will create schema_mapping.yaml that defines:")
print("  - CSV column to graph property mappings")
print("  - Field types and validation rules")

try:
    exec(open('add_schema_mapping_generator.py').read())
    print("\n✓ Schema mapping configuration generated successfully!")
except Exception as e:
    print(f"\n❌ Error generating schema mapping: {e}")
    sys.exit(1)

# Step 4: Generate validation reports
print("\n" + "=" * 70)
print("STEP 4: GENERATE VALIDATION REPORTS")
print("=" * 70)
print("\nRunning add_validation_report_generator.py...")
print("This will create:")
print("  - Summary statistics")
print("  - Event timeline visualization")
print("  - Fraud pattern distribution chart")
print("  - Data quality report")
print("  - HTML validation report")

try:
    exec(open('add_validation_report_generator.py').read())
    print("\n✓ Validation reports generated successfully!")
except Exception as e:
    print(f"\n❌ Error generating validation reports: {e}")
    sys.exit(1)

# Summary
print("\n" + "=" * 70)
print("✅ DEMO COMPLETE - TASK 7 WORKFLOW")
print("=" * 70)
print("\nAll components of Task 7 have been executed successfully:")
print("\n1. Data Quality Issues:")
print("   ✓ Missing device_id values (5% of transactions)")
print("   ✓ Missing branch_code values (2% of transactions)")
print("   ✓ Encoding issues in Filipino names")
print("   ✓ Timestamp format variations")

print("\n2. Ground Truth Labels:")
print("   ✓ Compiled fraud patterns and edge cases")
print("   ✓ Created ground_truth_labels.csv")

print("\n3. Schema Mapping:")
print("   ✓ Generated schema_mapping.yaml")
print("   ✓ Defined CSV to graph mappings")
print("   ✓ Specified validation rules")

print("\n4. Validation Reports:")
print("   ✓ Summary statistics")
print("   ✓ Event timeline visualization")
print("   ✓ Fraud pattern distribution")
print("   ✓ Data quality assessment")
print("   ✓ HTML validation report")

print("\n📁 OUTPUT FILES:")
print(f"   - {OUTPUT_DIR / 'transactions.csv'} (modified)")
print(f"   - {OUTPUT_DIR / 'employees.csv'} (modified)")
print(f"   - {OUTPUT_DIR / 'ground_truth_labels.csv'}")
print(f"   - {OUTPUT_DIR / 'schema_mapping.yaml'}")
print(f"   - {OUTPUT_DIR / 'reports' / 'milestone1_validation_report.html'}")

print("\n🎯 MILESTONE 1 STATUS:")
print("   All data generation and validation tasks complete!")
print("   Ready to proceed to Milestone 2: CSV to Graph Conversion")

print("\n" + "=" * 70)

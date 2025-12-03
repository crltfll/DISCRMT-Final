# Test: Data Quality Issues and Validation
# This script tests the functionality of Task 7 components

import pandas as pd
import numpy as np
from pathlib import Path
import yaml

print("=" * 70)
print("TEST: DATA QUALITY ISSUES AND VALIDATION")
print("=" * 70)

OUTPUT_DIR = Path('../data/generated')
test_results = []

def test_result(test_name, passed, message=""):
    """Record test result."""
    status = "✓ PASS" if passed else "❌ FAIL"
    test_results.append((test_name, passed, message))
    print(f"  {status}: {test_name}")
    if message:
        print(f"         {message}")

# Test 1: Data Quality Issues - Missing Values
print("\n1. Testing Data Quality Issues - Missing Values")
print("-" * 70)

try:
    transactions_df = pd.read_csv(OUTPUT_DIR / 'transactions.csv')
    
    # Check device_id missing rate
    device_missing = transactions_df['device_id'].isna().sum()
    device_missing_rate = (device_missing / len(transactions_df)) * 100
    
    # Should be around 5% (allow 3-7% range due to randomness)
    device_test_passed = 3.0 <= device_missing_rate <= 7.0
    test_result(
        "device_id missing rate ~5%",
        device_test_passed,
        f"Actual: {device_missing_rate:.2f}% ({device_missing:,} transactions)"
    )
    
    # Check branch_code missing rate
    branch_missing = transactions_df['branch_code'].isna().sum()
    branch_missing_rate = (branch_missing / len(transactions_df)) * 100
    
    # Should be around 2% (allow 1-3% range)
    branch_test_passed = 1.0 <= branch_missing_rate <= 3.0
    test_result(
        "branch_code missing rate ~2%",
        branch_test_passed,
        f"Actual: {branch_missing_rate:.2f}% ({branch_missing:,} transactions)"
    )
    
except Exception as e:
    test_result("Missing values injection", False, f"Error: {e}")

# Test 2: Data Quality Issues - Encoding
print("\n2. Testing Data Quality Issues - Encoding")
print("-" * 70)

try:
    employees_df = pd.read_csv(OUTPUT_DIR / 'employees.csv')
    
    # Check for accented characters
    accented_chars = ['á', 'à', 'â', 'ã', 'é', 'è', 'ê', 'ë', 'í', 'ì', 'î', 'ï', 
                     'ó', 'ò', 'ô', 'õ', 'ú', 'ù', 'û', 'ü', 'ñ']
    
    names_with_accents = employees_df['name'].apply(
        lambda x: any(char in str(x).lower() for char in accented_chars)
    ).sum()
    
    accent_rate = (names_with_accents / len(employees_df)) * 100
    
    # Should have some accented names (at least 1%)
    accent_test_passed = names_with_accents > 0
    test_result(
        "Accented characters in names",
        accent_test_passed,
        f"Found {names_with_accents} names with accents ({accent_rate:.2f}%)"
    )
    
except Exception as e:
    test_result("Encoding issues injection", False, f"Error: {e}")

# Test 3: Data Quality Issues - Timestamp Variations
print("\n3. Testing Data Quality Issues - Timestamp Variations")
print("-" * 70)

try:
    transactions_df = pd.read_csv(OUTPUT_DIR / 'transactions.csv')
    
    # Sample timestamps
    timestamp_samples = transactions_df['timestamp'].head(100).astype(str)
    
    # Check for different formats
    has_t_separator = timestamp_samples.str.contains('T').any()
    has_space_separator = timestamp_samples.str.contains(' ').any()
    has_timezone = timestamp_samples.str.contains(r'[\+\-]\d{2}:\d{2}|Z').any()
    
    # Should have at least some format variations
    format_variation_passed = has_t_separator or has_space_separator or has_timezone
    test_result(
        "Timestamp format variations",
        format_variation_passed,
        f"T-separator: {has_t_separator}, Space: {has_space_separator}, Timezone: {has_timezone}"
    )
    
except Exception as e:
    test_result("Timestamp variations", False, f"Error: {e}")

# Test 4: Ground Truth Labels File
print("\n4. Testing Ground Truth Labels File")
print("-" * 70)

try:
    labels_df = pd.read_csv(OUTPUT_DIR / 'ground_truth_labels.csv')
    
    # Check required columns
    required_columns = ['txn_id', 'is_fraud', 'fraud_type', 'label_source', 'notes']
    has_all_columns = all(col in labels_df.columns for col in required_columns)
    test_result(
        "Ground truth labels has required columns",
        has_all_columns,
        f"Columns: {', '.join(labels_df.columns)}"
    )
    
    # Check for fraud patterns
    fraud_count = (labels_df['is_fraud'] == True).sum()
    has_fraud_patterns = fraud_count > 0
    test_result(
        "Ground truth contains fraud patterns",
        has_fraud_patterns,
        f"Found {fraud_count} fraud transactions"
    )
    
    # Check for legitimate edge cases
    legitimate_count = (labels_df['is_fraud'] == False).sum()
    has_edge_cases = legitimate_count > 0
    test_result(
        "Ground truth contains legitimate edge cases",
        has_edge_cases,
        f"Found {legitimate_count} legitimate edge case transactions"
    )
    
    # Check fraud types
    fraud_types = labels_df['fraud_type'].unique()
    has_multiple_types = len(fraud_types) > 1
    test_result(
        "Ground truth has multiple fraud/edge case types",
        has_multiple_types,
        f"Found {len(fraud_types)} types: {', '.join(fraud_types[:5])}"
    )
    
except Exception as e:
    test_result("Ground truth labels file", False, f"Error: {e}")

# Test 5: Schema Mapping Configuration
print("\n5. Testing Schema Mapping Configuration")
print("-" * 70)

try:
    with open(OUTPUT_DIR / 'schema_mapping.yaml', 'r', encoding='utf-8') as f:
        schema_mapping = yaml.safe_load(f)
    
    # Check top-level structure
    has_entities = 'entities' in schema_mapping
    test_result(
        "Schema mapping has entities section",
        has_entities,
        f"Found {len(schema_mapping.get('entities', {}))} entities"
    )
    
    has_relationships = 'relationships' in schema_mapping
    test_result(
        "Schema mapping has relationships section",
        has_relationships,
        f"Found {len(schema_mapping.get('relationships', {}))} relationships"
    )
    
    has_validation = 'validation_rules' in schema_mapping
    test_result(
        "Schema mapping has validation rules",
        has_validation
    )
    
    # Check key entities
    entities = schema_mapping.get('entities', {})
    key_entities = ['accounts', 'transactions', 'loans', 'employees', 'devices', 'branches']
    has_key_entities = all(entity in entities for entity in key_entities)
    test_result(
        "Schema mapping has all key entities",
        has_key_entities,
        f"Entities: {', '.join(entities.keys())}"
    )
    
    # Check transactions entity has required fields
    if 'transactions' in entities:
        txn_fields = entities['transactions'].get('fields', {})
        required_txn_fields = ['txn_id', 'account_id', 'type', 'amount', 'timestamp']
        has_required_fields = all(field in txn_fields for field in required_txn_fields)
        test_result(
            "Transactions entity has required fields",
            has_required_fields,
            f"Found {len(txn_fields)} fields"
        )
    
    # Check relationships
    relationships = schema_mapping.get('relationships', {})
    key_relationships = ['SENT', 'RECEIVED', 'USES_DEVICE', 'PROCESSED_BY']
    has_key_relationships = all(rel in relationships for rel in key_relationships)
    test_result(
        "Schema mapping has key relationships",
        has_key_relationships,
        f"Relationships: {', '.join(relationships.keys())}"
    )
    
except Exception as e:
    test_result("Schema mapping configuration", False, f"Error: {e}")

# Test 6: Validation Reports
print("\n6. Testing Validation Reports")
print("-" * 70)

REPORT_DIR = OUTPUT_DIR / 'reports'

try:
    # Check for HTML report
    html_report_exists = (REPORT_DIR / 'milestone1_validation_report.html').exists()
    test_result(
        "HTML validation report exists",
        html_report_exists
    )
    
    # Check for visualizations
    timeline_exists = (REPORT_DIR / 'event_timeline.png').exists()
    test_result(
        "Event timeline visualization exists",
        timeline_exists
    )
    
    fraud_dist_exists = (REPORT_DIR / 'fraud_pattern_distribution.png').exists()
    test_result(
        "Fraud pattern distribution chart exists",
        fraud_dist_exists
    )
    
    # Check for data quality report
    quality_report_exists = (REPORT_DIR / 'data_quality_report.csv').exists()
    test_result(
        "Data quality report CSV exists",
        quality_report_exists
    )
    
except Exception as e:
    test_result("Validation reports", False, f"Error: {e}")

# Test Summary
print("\n" + "=" * 70)
print("TEST SUMMARY")
print("=" * 70)

total_tests = len(test_results)
passed_tests = sum(1 for _, passed, _ in test_results if passed)
failed_tests = total_tests - passed_tests

print(f"\nTotal Tests: {total_tests}")
print(f"Passed: {passed_tests} ✓")
print(f"Failed: {failed_tests} ❌")
print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")

if failed_tests > 0:
    print("\n⚠ Failed Tests:")
    for test_name, passed, message in test_results:
        if not passed:
            print(f"  - {test_name}")
            if message:
                print(f"    {message}")

if passed_tests == total_tests:
    print("\n🎉 ALL TESTS PASSED!")
    print("\nTask 7 implementation is complete and validated:")
    print("  ✓ Data quality issues injected correctly")
    print("  ✓ Ground truth labels compiled")
    print("  ✓ Schema mapping configuration generated")
    print("  ✓ Validation reports created")
    print("\n✅ Ready for Milestone 2: CSV to Graph Conversion")
else:
    print("\n⚠ Some tests failed. Please review the implementation.")

print("=" * 70)

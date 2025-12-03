# Ground Truth Labels Compiler
# This script compiles all fraud patterns and edge cases into a single ground truth labels file

import pandas as pd
from pathlib import Path

# Configuration
OUTPUT_DIR = Path('../data/generated')

print("=" * 70)
print("GROUND TRUTH LABELS COMPILER")
print("=" * 70)
print("\nThis script compiles all fraud patterns and legitimate edge cases")
print("into a single ground_truth_labels.csv file for validation.")
print("\n" + "=" * 70)


class GroundTruthCompiler:
    """Compile all fraud patterns and edge cases into ground truth labels file."""
    
    def __init__(self, output_dir):
        """
        Initialize GroundTruthCompiler.
        
        Args:
            output_dir: Path to directory containing generated CSV files
        """
        self.output_dir = Path(output_dir)
        self.all_labels = []
    
    def load_fraud_patterns(self):
        """
        Load fraud pattern labels from transaction data.
        
        Returns:
            pd.DataFrame: Fraud pattern labels
        """
        print("\n1. Loading fraud pattern labels...")
        
        transactions_path = self.output_dir / 'transactions.csv'
        
        if not transactions_path.exists():
            print(f"   ❌ Error: {transactions_path} not found!")
            return pd.DataFrame()
        
        # Load transactions
        transactions_df = pd.read_csv(transactions_path)
        
        # Filter for fraud patterns
        # Fraud patterns have is_fraud=True
        fraud_mask = transactions_df['is_fraud'] == True
        fraud_transactions = transactions_df[fraud_mask].copy()
        
        if len(fraud_transactions) == 0:
            print("   ⚠ Warning: No fraud patterns found in transactions.csv")
            print("   Make sure fraud injectors have been run.")
            return pd.DataFrame()
        
        # Create labels DataFrame
        fraud_labels = pd.DataFrame({
            'txn_id': fraud_transactions['txn_id'],
            'is_fraud': True,
            'fraud_type': fraud_transactions['fraud_type'],
            'label_source': 'SYNTHETIC_FRAUD_INJECTOR',
            'notes': fraud_transactions.apply(
                lambda row: self._generate_fraud_notes(row), axis=1
            )
        })
        
        print(f"   ✓ Found {len(fraud_labels):,} fraud pattern transactions")
        
        # Display fraud type distribution
        print(f"\n   Fraud type distribution:")
        for fraud_type, count in fraud_labels['fraud_type'].value_counts().items():
            print(f"      - {fraud_type}: {count}")
        
        return fraud_labels
    
    def load_legitimate_edge_cases(self):
        """
        Load legitimate edge case labels from transaction data.
        
        Returns:
            pd.DataFrame: Legitimate edge case labels
        """
        print("\n2. Loading legitimate edge case labels...")
        
        transactions_path = self.output_dir / 'transactions.csv'
        
        if not transactions_path.exists():
            print(f"   ❌ Error: {transactions_path} not found!")
            return pd.DataFrame()
        
        # Load transactions
        transactions_df = pd.read_csv(transactions_path)
        
        # Filter for legitimate edge cases
        # Edge cases have is_fraud=False and fraud_type is not None
        edge_case_mask = (transactions_df['is_fraud'] == False) & (transactions_df['fraud_type'].notna())
        edge_case_transactions = transactions_df[edge_case_mask].copy()
        
        if len(edge_case_transactions) == 0:
            print("   ⚠ Warning: No legitimate edge cases found in transactions.csv")
            print("   Make sure legitimate edge case generators have been run.")
            return pd.DataFrame()
        
        # Create labels DataFrame
        edge_case_labels = pd.DataFrame({
            'txn_id': edge_case_transactions['txn_id'],
            'is_fraud': False,
            'fraud_type': edge_case_transactions['fraud_type'],
            'label_source': 'SYNTHETIC_EDGE_CASE_GENERATOR',
            'notes': edge_case_transactions.apply(
                lambda row: self._generate_edge_case_notes(row), axis=1
            )
        })
        
        print(f"   ✓ Found {len(edge_case_labels):,} legitimate edge case transactions")
        
        # Display edge case type distribution
        print(f"\n   Edge case type distribution:")
        for edge_type, count in edge_case_labels['fraud_type'].value_counts().items():
            print(f"      - {edge_type}: {count}")
        
        return edge_case_labels
    
    def _generate_fraud_notes(self, row):
        """
        Generate descriptive notes for fraud patterns.
        
        Args:
            row: Transaction row from DataFrame
            
        Returns:
            str: Descriptive notes
        """
        fraud_type = row['fraud_type']
        amount = row['amount']
        
        if fraud_type == 'STRUCTURING':
            return f"Part of structuring pattern - transaction amount PHP {amount:,.2f}"
        elif fraud_type == 'DORMANT_REACTIVATION':
            return f"Dormant account reactivation - large deposit PHP {amount:,.2f}"
        elif fraud_type == 'DEVICE_ANOMALY':
            return f"Device anomaly - single device used by multiple accounts"
        elif fraud_type == 'EMPLOYEE_COLLUSION':
            return f"Employee collusion - suspicious transaction PHP {amount:,.2f}"
        else:
            return f"Fraud pattern: {fraud_type}"
    
    def _generate_edge_case_notes(self, row):
        """
        Generate descriptive notes for legitimate edge cases.
        
        Args:
            row: Transaction row from DataFrame
            
        Returns:
            str: Descriptive notes
        """
        edge_type = row['fraud_type']
        amount = row['amount']
        
        if edge_type == 'OFW_REMITTANCE':
            return f"Legitimate OFW remittance - regular monthly transfer PHP {amount:,.2f}"
        elif edge_type == 'REMOTE_WORKER':
            return f"Legitimate remote worker - freelance payment PHP {amount:,.2f}"
        elif edge_type == 'BUSINESS_SEASONAL':
            return f"Legitimate business seasonal - harvest/festival spike PHP {amount:,.2f}"
        else:
            return f"Legitimate edge case: {edge_type}"
    
    def compile_ground_truth(self):
        """
        Compile all labels into a single ground truth file.
        
        Returns:
            pd.DataFrame: Complete ground truth labels
        """
        print("\n" + "=" * 70)
        print("COMPILING GROUND TRUTH LABELS")
        print("=" * 70)
        
        # Load fraud patterns
        fraud_labels = self.load_fraud_patterns()
        
        # Load legitimate edge cases
        edge_case_labels = self.load_legitimate_edge_cases()
        
        # Combine all labels
        if len(fraud_labels) == 0 and len(edge_case_labels) == 0:
            print("\n❌ Error: No labels found!")
            print("   Please run fraud injectors and edge case generators first.")
            return None
        
        all_labels = pd.concat([fraud_labels, edge_case_labels], ignore_index=True)
        
        # Sort by transaction ID
        all_labels = all_labels.sort_values('txn_id').reset_index(drop=True)
        
        print("\n" + "=" * 70)
        print("GROUND TRUTH SUMMARY")
        print("=" * 70)
        print(f"\nTotal labeled transactions: {len(all_labels):,}")
        print(f"  - Fraud patterns: {(all_labels['is_fraud'] == True).sum():,}")
        print(f"  - Legitimate edge cases: {(all_labels['is_fraud'] == False).sum():,}")
        
        print(f"\nLabel distribution:")
        for label_type, count in all_labels['fraud_type'].value_counts().items():
            is_fraud = all_labels[all_labels['fraud_type'] == label_type]['is_fraud'].iloc[0]
            fraud_status = "FRAUD" if is_fraud else "LEGITIMATE"
            print(f"  - {label_type} ({fraud_status}): {count:,}")
        
        return all_labels
    
    def save_ground_truth(self, labels_df):
        """
        Save ground truth labels to CSV file.
        
        Args:
            labels_df: DataFrame with ground truth labels
        """
        if labels_df is None or len(labels_df) == 0:
            return
        
        output_path = self.output_dir / 'ground_truth_labels.csv'
        labels_df.to_csv(output_path, index=False)
        
        print(f"\n✓ Saved ground truth labels to {output_path}")
        print(f"  Columns: {', '.join(labels_df.columns)}")
        print(f"  Rows: {len(labels_df):,}")
    
    def display_sample(self, labels_df, n=10):
        """
        Display sample of ground truth labels.
        
        Args:
            labels_df: DataFrame with ground truth labels
            n: Number of samples to display
        """
        if labels_df is None or len(labels_df) == 0:
            return
        
        print("\n" + "=" * 70)
        print("SAMPLE GROUND TRUTH LABELS")
        print("=" * 70)
        
        # Show fraud samples
        fraud_samples = labels_df[labels_df['is_fraud'] == True].head(n // 2)
        print("\nFraud Pattern Samples:")
        print(fraud_samples.to_string(index=False))
        
        # Show legitimate edge case samples
        edge_case_samples = labels_df[labels_df['is_fraud'] == False].head(n // 2)
        if len(edge_case_samples) > 0:
            print("\nLegitimate Edge Case Samples:")
            print(edge_case_samples.to_string(index=False))


# Main execution
if __name__ == "__main__":
    compiler = GroundTruthCompiler(OUTPUT_DIR)
    ground_truth_labels = compiler.compile_ground_truth()
    
    if ground_truth_labels is not None:
        compiler.save_ground_truth(ground_truth_labels)
        compiler.display_sample(ground_truth_labels)
        
        print("\n" + "=" * 70)
        print("✅ GROUND TRUTH LABELS COMPILED SUCCESSFULLY")
        print("=" * 70)
        print("\nThe ground_truth_labels.csv file contains:")
        print("  - txn_id: Transaction identifier")
        print("  - is_fraud: Boolean flag (True=fraud, False=legitimate)")
        print("  - fraud_type: Type of fraud pattern or edge case")
        print("  - label_source: Source of the label (synthetic generator)")
        print("  - notes: Descriptive notes about the transaction")
        print("\nThis file will be used to validate fraud detection accuracy")
        print("in Milestone 3 (precision, recall, F1 score).")
        print("=" * 70)

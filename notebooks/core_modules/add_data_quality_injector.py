# Data Quality Issue Injector
# This script adds realistic data quality issues to the generated CSV files

import pandas as pd
import numpy as np
import random
from pathlib import Path

# Set random seed for reproducibility
np.random.seed(42)
random.seed(42)

# Configuration
OUTPUT_DIR = Path('../data/generated')

# Data quality issue rates
DEVICE_ID_MISSING_RATE = 0.05  # 5% of transactions
BRANCH_ID_MISSING_RATE = 0.02  # 2% of transactions

print("=" * 70)
print("DATA QUALITY ISSUE INJECTOR")
print("=" * 70)
print("\nThis script injects realistic data quality issues:")
print("  - Remove device_id from 5% of transactions")
print("  - Remove branch_id from 2% of transactions")
print("  - Inject encoding issues in Filipino names (accented characters)")
print("  - Create timestamp format variations")
print("\n" + "=" * 70)


class DataQualityInjector:
    """Inject realistic data quality issues into generated CSV files."""
    
    def __init__(self, output_dir):
        """
        Initialize DataQualityInjector.
        
        Args:
            output_dir: Path to directory containing generated CSV files
        """
        self.output_dir = Path(output_dir)
        
        # Filipino name variations with accented characters
        self.name_variations = {
            'a': ['á', 'à', 'â', 'ã'],
            'e': ['é', 'è', 'ê', 'ë'],
            'i': ['í', 'ì', 'î', 'ï'],
            'o': ['ó', 'ò', 'ô', 'õ'],
            'u': ['ú', 'ù', 'û', 'ü'],
            'n': ['ñ']
        }
        
        # Timestamp format variations
        self.timestamp_formats = [
            '%Y-%m-%dT%H:%M:%S',           # ISO 8601 (default)
            '%Y-%m-%d %H:%M:%S',           # Space separator
            '%Y-%m-%dT%H:%M:%S.%f',        # With microseconds
            '%Y-%m-%dT%H:%M:%S+08:00',     # With timezone (PHT)
            '%Y-%m-%dT%H:%M:%SZ',          # UTC indicator
        ]
    
    def inject_missing_device_ids(self, transactions_df, missing_rate=0.05):
        """
        Randomly remove device_id from transactions that have device_id.
        
        Args:
            transactions_df: DataFrame with transaction data
            missing_rate: Proportion of transactions WITH device_id to remove device_id from
            
        Returns:
            pd.DataFrame: Modified transactions DataFrame
        """
        print(f"\n1. Injecting missing device_id values ({missing_rate*100:.0f}% of digital transactions)...")
        
        # Count transactions with device_id
        has_device = transactions_df['device_id'].notna().sum()
        total_txns = len(transactions_df)
        print(f"   Total transactions: {total_txns:,}")
        print(f"   Transactions with device_id before: {has_device:,} ({(has_device/total_txns)*100:.1f}%)")
        
        # Select random transactions to remove device_id from
        # Only remove from transactions that currently have device_id
        has_device_mask = transactions_df['device_id'].notna()
        num_to_remove = int(has_device * missing_rate)
        
        if num_to_remove > 0:
            indices_to_remove = np.random.choice(
                transactions_df[has_device_mask].index,
                size=num_to_remove,
                replace=False
            )
            transactions_df.loc[indices_to_remove, 'device_id'] = None
        
        # Count after removal
        has_device_after = transactions_df['device_id'].notna().sum()
        removed = has_device - has_device_after
        missing_rate_actual = (removed / has_device) * 100 if has_device > 0 else 0
        overall_missing_rate = ((total_txns - has_device_after) / total_txns) * 100
        
        print(f"   Transactions with device_id after: {has_device_after:,} ({(has_device_after/total_txns)*100:.1f}%)")
        print(f"   ✓ Removed device_id from {removed:,} digital transactions ({missing_rate_actual:.1f}% of digital)")
        print(f"   Overall missing device_id rate: {overall_missing_rate:.1f}%")
        
        return transactions_df
    
    def inject_missing_branch_ids(self, transactions_df, missing_rate=0.02):
        """
        Randomly remove branch_id from transactions.
        
        Args:
            transactions_df: DataFrame with transaction data
            missing_rate: Proportion of transactions to remove branch_id from
            
        Returns:
            pd.DataFrame: Modified transactions DataFrame
        """
        print(f"\n2. Injecting missing branch_id values ({missing_rate*100:.0f}% of transactions)...")
        
        # Count transactions with branch_id
        has_branch = transactions_df['branch_code'].notna().sum()
        print(f"   Transactions with branch_code before: {has_branch:,}")
        
        # Select random transactions to remove branch_id from
        num_to_remove = int(len(transactions_df) * missing_rate)
        
        if num_to_remove > 0:
            indices_to_remove = np.random.choice(
                transactions_df.index,
                size=num_to_remove,
                replace=False
            )
            transactions_df.loc[indices_to_remove, 'branch_code'] = None
        
        # Count after removal
        has_branch_after = transactions_df['branch_code'].notna().sum()
        removed = has_branch - has_branch_after
        print(f"   Transactions with branch_code after: {has_branch_after:,}")
        print(f"   ✓ Removed branch_code from {removed:,} transactions")
        
        return transactions_df
    
    def inject_encoding_issues(self, employees_df, accounts_df, issue_rate=0.03):
        """
        Inject occasional encoding issues in Filipino names (accented characters).
        
        Args:
            employees_df: DataFrame with employee data
            accounts_df: DataFrame with account data (has member names via member_id)
            issue_rate: Proportion of names to add accents to
            
        Returns:
            tuple: (modified employees_df, modified accounts_df)
        """
        print(f"\n3. Injecting encoding issues in Filipino names ({issue_rate*100:.0f}% of names)...")
        
        # Inject accents in employee names
        num_employees_to_modify = int(len(employees_df) * issue_rate)
        if num_employees_to_modify > 0:
            indices_to_modify = np.random.choice(
                employees_df.index,
                size=num_employees_to_modify,
                replace=False
            )
            
            for idx in indices_to_modify:
                name = employees_df.loc[idx, 'name']
                modified_name = self._add_accents_to_name(name)
                employees_df.loc[idx, 'name'] = modified_name
            
            print(f"   ✓ Added accents to {num_employees_to_modify} employee names")
        
        return employees_df, accounts_df
    
    def _add_accents_to_name(self, name):
        """
        Add random accents to a name.
        
        Args:
            name: Original name string
            
        Returns:
            str: Name with accented characters
        """
        name_chars = list(name.lower())
        
        # Find positions where we can add accents
        accent_positions = []
        for i, char in enumerate(name_chars):
            if char in self.name_variations:
                accent_positions.append(i)
        
        # Add accent to 1-2 random positions
        if accent_positions:
            num_accents = min(random.randint(1, 2), len(accent_positions))
            positions_to_accent = random.sample(accent_positions, num_accents)
            
            for pos in positions_to_accent:
                char = name_chars[pos]
                accented_char = random.choice(self.name_variations[char])
                name_chars[pos] = accented_char
        
        # Restore original capitalization pattern
        result = ''.join(name_chars)
        
        # Capitalize first letter of each word
        result = ' '.join(word.capitalize() for word in result.split())
        
        return result
    
    def inject_timestamp_variations(self, transactions_df, variation_rate=0.10):
        """
        Create timestamp format variations.
        
        Args:
            transactions_df: DataFrame with transaction data
            variation_rate: Proportion of timestamps to vary format
            
        Returns:
            pd.DataFrame: Modified transactions DataFrame
        """
        print(f"\n4. Injecting timestamp format variations ({variation_rate*100:.0f}% of transactions)...")
        
        # Convert timestamp column to datetime if it's not already
        # Use format='mixed' to handle various existing formats
        transactions_df['timestamp'] = pd.to_datetime(transactions_df['timestamp'], format='mixed')
        
        # Select random transactions to apply format variations
        num_to_vary = int(len(transactions_df) * variation_rate)
        
        if num_to_vary > 0:
            indices_to_vary = np.random.choice(
                transactions_df.index,
                size=num_to_vary,
                replace=False
            )
            
            format_counts = {fmt: 0 for fmt in self.timestamp_formats}
            
            for idx in indices_to_vary:
                timestamp = transactions_df.loc[idx, 'timestamp']
                
                # Choose random format
                fmt = random.choice(self.timestamp_formats)
                format_counts[fmt] += 1
                
                # Format timestamp
                if fmt == '%Y-%m-%dT%H:%M:%S+08:00':
                    # Add timezone offset
                    formatted = timestamp.strftime('%Y-%m-%dT%H:%M:%S') + '+08:00'
                elif fmt == '%Y-%m-%dT%H:%M:%SZ':
                    # UTC indicator
                    formatted = timestamp.strftime('%Y-%m-%dT%H:%M:%S') + 'Z'
                elif fmt == '%Y-%m-%dT%H:%M:%S.%f':
                    # With microseconds
                    formatted = timestamp.strftime(fmt)[:-3]  # Trim to milliseconds
                else:
                    formatted = timestamp.strftime(fmt)
                
                transactions_df.loc[idx, 'timestamp'] = formatted
            
            print(f"   ✓ Applied {num_to_vary:,} timestamp format variations:")
            for fmt, count in format_counts.items():
                if count > 0:
                    print(f"      - {fmt}: {count:,} transactions")
        
        return transactions_df
    
    def process_all_files(self):
        """
        Process all CSV files and inject data quality issues.
        
        Returns:
            dict: Dictionary of modified DataFrames
        """
        print("\n" + "=" * 70)
        print("PROCESSING CSV FILES")
        print("=" * 70)
        
        # Load CSV files
        print("\nLoading CSV files...")
        transactions_path = self.output_dir / 'transactions.csv'
        employees_path = self.output_dir / 'employees.csv'
        accounts_path = self.output_dir / 'accounts.csv'
        
        if not transactions_path.exists():
            print(f"❌ Error: {transactions_path} not found!")
            print("   Please run the data generation notebooks first.")
            return None
        
        transactions_df = pd.read_csv(transactions_path)
        print(f"✓ Loaded {len(transactions_df):,} transactions")
        
        employees_df = pd.read_csv(employees_path) if employees_path.exists() else None
        if employees_df is not None:
            print(f"✓ Loaded {len(employees_df):,} employees")
        
        accounts_df = pd.read_csv(accounts_path) if accounts_path.exists() else None
        if accounts_df is not None:
            print(f"✓ Loaded {len(accounts_df):,} accounts")
        
        # Inject data quality issues
        print("\n" + "=" * 70)
        print("INJECTING DATA QUALITY ISSUES")
        print("=" * 70)
        
        # 1. Missing device_id (5% of transactions)
        transactions_df = self.inject_missing_device_ids(transactions_df, DEVICE_ID_MISSING_RATE)
        
        # 2. Missing branch_id (2% of transactions)
        transactions_df = self.inject_missing_branch_ids(transactions_df, BRANCH_ID_MISSING_RATE)
        
        # 3. Encoding issues in names (3% of names)
        if employees_df is not None:
            employees_df, accounts_df = self.inject_encoding_issues(employees_df, accounts_df)
        
        # 4. Timestamp format variations (10% of transactions)
        transactions_df = self.inject_timestamp_variations(transactions_df)
        
        return {
            'transactions': transactions_df,
            'employees': employees_df,
            'accounts': accounts_df
        }
    
    def save_modified_files(self, dataframes):
        """
        Save modified DataFrames back to CSV files.
        
        Args:
            dataframes: Dictionary of modified DataFrames
        """
        print("\n" + "=" * 70)
        print("SAVING MODIFIED FILES")
        print("=" * 70)
        
        if dataframes is None:
            return
        
        # Save transactions
        if dataframes['transactions'] is not None:
            output_path = self.output_dir / 'transactions.csv'
            dataframes['transactions'].to_csv(output_path, index=False)
            print(f"✓ Saved modified transactions to {output_path}")
        
        # Save employees
        if dataframes['employees'] is not None:
            output_path = self.output_dir / 'employees.csv'
            dataframes['employees'].to_csv(output_path, index=False)
            print(f"✓ Saved modified employees to {output_path}")
        
        # Save accounts (if modified)
        if dataframes['accounts'] is not None:
            output_path = self.output_dir / 'accounts.csv'
            dataframes['accounts'].to_csv(output_path, index=False)
            print(f"✓ Saved modified accounts to {output_path}")
        
        print("\n✅ Data quality issues injected successfully!")


# Main execution
if __name__ == "__main__":
    injector = DataQualityInjector(OUTPUT_DIR)
    modified_dataframes = injector.process_all_files()
    
    if modified_dataframes:
        injector.save_modified_files(modified_dataframes)
        
        print("\n" + "=" * 70)
        print("SUMMARY")
        print("=" * 70)
        print("\nData quality issues have been injected into the CSV files:")
        print("  ✓ Missing device_id values (5% of transactions)")
        print("  ✓ Missing branch_code values (2% of transactions)")
        print("  ✓ Encoding issues in Filipino names (accented characters)")
        print("  ✓ Timestamp format variations (multiple ISO 8601 formats)")
        print("\nThese issues simulate real-world data quality challenges that")
        print("the ETL module must handle gracefully.")
        print("=" * 70)

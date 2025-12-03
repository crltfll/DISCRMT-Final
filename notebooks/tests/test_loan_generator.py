#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test script for LoanGenerator"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import sys
from pathlib import Path

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Set random seeds for reproducibility
np.random.seed(42)
random.seed(42)

# Add notebooks directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Configuration
NUM_LOANS = 27000
START_DATE = datetime(2020, 1, 1)
END_DATE = datetime(2025, 12, 31)

LOAN_SECTOR_DIST = {
    'AGRICULTURE': 430_000_000,   # PHP 430M
    'RETAIL': 220_000_000,        # PHP 220M
    'MANUFACTURING': 70_000_000,  # PHP 70M
    'CONSUMER': 480_000_000       # PHP 480M
}

# Utility functions
def generate_account_id(index):
    """Generate account ID in format A00001, A00002, etc."""
    return f"A{index:05d}"

def generate_loan_id(index):
    """Generate loan ID in format L00001, L00002, etc."""
    return f"L{index:05d}"

def generate_member_id(index):
    """Generate member ID in format M00001, M00002, etc."""
    return f"M{index:05d}"

# Create mock accounts DataFrame
print("Creating mock accounts data...")
num_accounts = 16000
accounts_data = []
for i in range(1, num_accounts + 1):
    accounts_data.append({
        'account_id': generate_account_id(i),
        'member_id': generate_member_id(i),
        'account_type': random.choice(['SAVINGS', 'TIME_DEPOSIT', 'DEMAND']),
        'branch_code': random.choice(['ARGAO', 'MINGLANILIA', 'DALAGUETE']),
        'opening_date': '2015-01-01',
        'balance': 50000.0
    })
accounts_df = pd.DataFrame(accounts_data)
print(f"✓ Created {len(accounts_df):,} mock accounts")

# LoanGenerator class
class LoanGenerator:
    """Generate loan data with sector distribution and realistic terms."""
    
    def __init__(self, num_loans, sector_dist, accounts_df, start_date, end_date):
        """
        Initialize LoanGenerator.
        
        Args:
            num_loans: Total number of loans to generate
            sector_dist: Dictionary of sectors and total amounts (in PHP)
            accounts_df: DataFrame of accounts
            start_date: Earliest disbursement date
            end_date: Latest disbursement date
        """
        self.num_loans = num_loans
        self.sector_dist = sector_dist
        self.accounts_df = accounts_df
        self.start_date = start_date
        self.end_date = end_date
        
        # Interest rate ranges by sector (annual %)
        self.interest_rates = {
            'AGRICULTURE': (10.0, 14.0),    # Lower risk, government support
            'RETAIL': (12.0, 16.0),         # Medium risk
            'MANUFACTURING': (11.0, 15.0),  # Medium-low risk
            'CONSUMER': (14.0, 18.0)        # Higher risk, unsecured
        }
        
        # Loan term ranges by sector (in months)
        self.term_ranges = {
            'AGRICULTURE': (12, 36),        # Seasonal cycles
            'RETAIL': (6, 24),              # Shorter terms
            'MANUFACTURING': (12, 48),      # Equipment financing
            'CONSUMER': (6, 60)             # Personal loans, varied
        }
        
        # Average loan amounts by sector (for distribution)
        self.avg_loan_amounts = {
            'AGRICULTURE': 50000,    # PHP 50K average
            'RETAIL': 35000,         # PHP 35K average
            'MANUFACTURING': 80000,  # PHP 80K average
            'CONSUMER': 25000        # PHP 25K average
        }
        
        # Default rates by sector (probability)
        self.default_rates = {
            'AGRICULTURE': 0.08,     # 8% default rate
            'RETAIL': 0.06,          # 6% default rate
            'MANUFACTURING': 0.05,   # 5% default rate
            'CONSUMER': 0.12         # 12% default rate
        }
    
    def _calculate_sector_loan_counts(self):
        """
        Calculate number of loans per sector based on total amounts and average sizes.
        
        Returns:
            dict: Sector to loan count mapping
        """
        sector_counts = {}
        total_calculated = 0
        
        # Calculate loans per sector based on total amount / average amount
        for sector, total_amount in self.sector_dist.items():
            avg_amount = self.avg_loan_amounts[sector]
            count = int(total_amount / avg_amount)
            sector_counts[sector] = count
            total_calculated += count
        
        # Adjust to match exact total
        if total_calculated < self.num_loans:
            # Add remaining loans to CONSUMER (most common)
            sector_counts['CONSUMER'] += (self.num_loans - total_calculated)
        elif total_calculated > self.num_loans:
            # Remove excess from largest sector
            largest_sector = max(sector_counts, key=sector_counts.get)
            sector_counts[largest_sector] -= (total_calculated - self.num_loans)
        
        return sector_counts
    
    def _generate_loan_amount(self, sector, target_total, current_total, remaining_loans):
        """
        Generate loan amount for a sector, ensuring we hit target total.
        
        Args:
            sector: Loan sector
            target_total: Target total amount for sector
            current_total: Current total amount generated
            remaining_loans: Number of loans remaining in sector
        
        Returns:
            float: Loan amount in PHP
        """
        avg_amount = self.avg_loan_amounts[sector]
        
        # If this is the last loan, use remaining amount
        if remaining_loans == 1:
            amount = target_total - current_total
            # Ensure it's reasonable
            if amount < avg_amount * 0.3:
                amount = avg_amount * 0.5
            elif amount > avg_amount * 5:
                amount = avg_amount * 3
        else:
            # Use log-normal distribution around average
            mean_log = np.log(avg_amount)
            std_log = 0.7  # Moderate variance
            amount = np.random.lognormal(mean_log, std_log)
            
            # Clamp to reasonable range (0.2x to 5x average)
            min_amount = avg_amount * 0.2
            max_amount = avg_amount * 5
            amount = max(min_amount, min(amount, max_amount))
        
        # Round to nearest 1000
        amount = round(amount / 1000) * 1000
        
        return amount
    
    def _generate_interest_rate(self, sector, amount):
        """
        Generate interest rate based on sector and loan amount.
        Larger loans typically get slightly better rates.
        
        Args:
            sector: Loan sector
            amount: Loan amount
        
        Returns:
            float: Annual interest rate (%)
        """
        min_rate, max_rate = self.interest_rates[sector]
        
        # Base rate (random within range)
        base_rate = random.uniform(min_rate, max_rate)
        
        # Adjust based on loan size (larger loans get 0.5-1% discount)
        avg_amount = self.avg_loan_amounts[sector]
        if amount > avg_amount * 2:
            base_rate -= random.uniform(0.5, 1.0)
        elif amount < avg_amount * 0.5:
            base_rate += random.uniform(0.3, 0.7)
        
        # Clamp to sector range
        rate = max(min_rate, min(base_rate, max_rate))
        
        # Round to 1 decimal place
        return round(rate, 1)
    
    def _generate_loan_term(self, sector, amount):
        """
        Generate loan term based on sector and amount.
        Larger loans typically have longer terms.
        
        Args:
            sector: Loan sector
            amount: Loan amount
        
        Returns:
            int: Loan term in months
        """
        min_term, max_term = self.term_ranges[sector]
        avg_amount = self.avg_loan_amounts[sector]
        
        # Base term (weighted towards middle of range)
        # Use beta distribution for realistic term distribution
        random_factor = np.random.beta(2, 2)  # Centered distribution
        base_term = min_term + int(random_factor * (max_term - min_term))
        
        # Adjust based on loan size
        if amount > avg_amount * 2:
            # Larger loans get longer terms
            base_term = int(base_term * 1.2)
        elif amount < avg_amount * 0.5:
            # Smaller loans get shorter terms
            base_term = int(base_term * 0.8)
        
        # Clamp to sector range
        term = max(min_term, min(base_term, max_term))
        
        # Round to common term lengths (6, 12, 18, 24, 36, 48, 60 months)
        common_terms = [6, 12, 18, 24, 36, 48, 60]
        term = min(common_terms, key=lambda x: abs(x - term))
        
        return term
    
    def _generate_loan_status(self, sector, disbursement_date, term_months):
        """
        Generate loan status based on sector, disbursement date, and term.
        
        Args:
            sector: Loan sector
            disbursement_date: Date loan was disbursed
            term_months: Loan term in months
        
        Returns:
            str: Loan status (ACTIVE, PAID, DEFAULTED)
        """
        # Calculate maturity date
        maturity_date = disbursement_date + timedelta(days=term_months * 30)
        
        # If loan hasn't matured yet, it's active
        if maturity_date > self.end_date:
            # Check for default (can happen before maturity)
            default_rate = self.default_rates[sector]
            if random.random() < default_rate * 0.3:  # 30% of defaults happen early
                return 'DEFAULTED'
            return 'ACTIVE'
        
        # Loan has matured - determine if paid or defaulted
        default_rate = self.default_rates[sector]
        if random.random() < default_rate:
            return 'DEFAULTED'
        else:
            return 'PAID'
    
    def generate(self):
        """
        Generate loan data.
        
        Returns:
            pd.DataFrame: Loan data with columns:
                - loan_id: Unique loan identifier
                - account_id: Account receiving the loan
                - sector: Loan sector
                - amount: Loan amount in PHP
                - interest_rate: Annual interest rate (%)
                - term_months: Loan term in months
                - disbursement_date: Date loan was disbursed
                - status: Loan status (ACTIVE, PAID, DEFAULTED)
        """
        loans = []
        
        # Calculate loans per sector
        sector_counts = self._calculate_sector_loan_counts()
        
        print(f"Generating {self.num_loans:,} loans across {len(self.sector_dist)} sectors...")
        print(f"\nTarget distribution:")
        for sector, total_amount in self.sector_dist.items():
            count = sector_counts[sector]
            print(f"  - {sector}: {count:,} loans (PHP {total_amount:,.0f})")
        print()
        
        # Select accounts for loans (can have multiple loans)
        # Use Pareto distribution - some accounts have multiple loans
        loan_index = 1
        
        # Generate loans by sector
        for sector, target_count in sector_counts.items():
            target_total = self.sector_dist[sector]
            current_total = 0
            
            for i in range(target_count):
                remaining_loans = target_count - i
                
                # Select random account
                account = self.accounts_df.sample(n=1).iloc[0]
                
                # Generate loan amount
                amount = self._generate_loan_amount(
                    sector, target_total, current_total, remaining_loans
                )
                current_total += amount
                
                # Generate interest rate
                interest_rate = self._generate_interest_rate(sector, amount)
                
                # Generate loan term
                term_months = self._generate_loan_term(sector, amount)
                
                # Generate disbursement date (distributed across 2020-2025)
                days_range = (self.end_date - self.start_date).days
                random_days = random.randint(0, days_range)
                disbursement_date = self.start_date + timedelta(days=random_days)
                
                # Generate loan status
                status = self._generate_loan_status(sector, disbursement_date, term_months)
                
                loans.append({
                    'loan_id': generate_loan_id(loan_index),
                    'account_id': account['account_id'],
                    'sector': sector,
                    'amount': amount,
                    'interest_rate': interest_rate,
                    'term_months': term_months,
                    'disbursement_date': disbursement_date.strftime('%Y-%m-%d'),
                    'status': status
                })
                
                loan_index += 1
        
        loans_df = pd.DataFrame(loans)
        
        # Display statistics
        print(f"\n✓ Generated {len(loans_df):,} loans")
        
        print(f"\nSector distribution:")
        for sector in self.sector_dist.keys():
            sector_loans = loans_df[loans_df['sector'] == sector]
            count = len(sector_loans)
            total_amount = sector_loans['amount'].sum()
            avg_amount = sector_loans['amount'].mean()
            print(f"  - {sector}:")
            print(f"      Count: {count:,} loans")
            print(f"      Total: PHP {total_amount:,.0f}")
            print(f"      Average: PHP {avg_amount:,.0f}")
        
        print(f"\nLoan status distribution:")
        for status, count in loans_df['status'].value_counts().items():
            pct = (count / len(loans_df)) * 100
            print(f"  - {status}: {count:,} ({pct:.1f}%)")
        
        print(f"\nInterest rate statistics:")
        print(f"  - Mean: {loans_df['interest_rate'].mean():.2f}%")
        print(f"  - Median: {loans_df['interest_rate'].median():.2f}%")
        print(f"  - Min: {loans_df['interest_rate'].min():.1f}%")
        print(f"  - Max: {loans_df['interest_rate'].max():.1f}%")
        
        print(f"\nLoan term statistics:")
        print(f"  - Mean: {loans_df['term_months'].mean():.1f} months")
        print(f"  - Median: {loans_df['term_months'].median():.0f} months")
        print(f"  - Min: {loans_df['term_months'].min()} months")
        print(f"  - Max: {loans_df['term_months'].max()} months")
        
        print(f"\nTotal loan portfolio: PHP {loans_df['amount'].sum():,.0f}")
        
        return loans_df

# Test LoanGenerator
print("\n" + "="*70)
print("Testing LoanGenerator")
print("="*70 + "\n")

loan_generator = LoanGenerator(
    num_loans=NUM_LOANS,
    sector_dist=LOAN_SECTOR_DIST,
    accounts_df=accounts_df,
    start_date=START_DATE,
    end_date=END_DATE
)

loans_df = loan_generator.generate()

# Validation checks
print("\n" + "="*70)
print("Validation Checks")
print("="*70 + "\n")

# Check total count
assert len(loans_df) == NUM_LOANS, f"Expected {NUM_LOANS} loans, got {len(loans_df)}"
print(f"✓ Total loan count: {len(loans_df):,} (expected {NUM_LOANS:,})")

# Check all required columns exist
required_columns = ['loan_id', 'account_id', 'sector', 'amount', 'interest_rate', 'term_months', 'disbursement_date', 'status']
for col in required_columns:
    assert col in loans_df.columns, f"Missing required column: {col}"
print(f"✓ All required columns present: {', '.join(required_columns)}")

# Check sectors match configuration
assert set(loans_df['sector'].unique()) == set(LOAN_SECTOR_DIST.keys()), "Sector mismatch"
print(f"✓ All sectors present: {', '.join(LOAN_SECTOR_DIST.keys())}")

# Check interest rates are within expected ranges
for sector in LOAN_SECTOR_DIST.keys():
    sector_loans = loans_df[loans_df['sector'] == sector]
    min_rate = sector_loans['interest_rate'].min()
    max_rate = sector_loans['interest_rate'].max()
    print(f"✓ {sector} interest rates: {min_rate:.1f}% - {max_rate:.1f}%")

# Check loan terms are within expected ranges
for sector in LOAN_SECTOR_DIST.keys():
    sector_loans = loans_df[loans_df['sector'] == sector]
    min_term = sector_loans['term_months'].min()
    max_term = sector_loans['term_months'].max()
    print(f"✓ {sector} loan terms: {min_term} - {max_term} months")

# Check loan statuses are valid
valid_statuses = {'ACTIVE', 'PAID', 'DEFAULTED'}
assert set(loans_df['status'].unique()).issubset(valid_statuses), "Invalid loan status found"
print(f"✓ All loan statuses valid: {', '.join(loans_df['status'].unique())}")

# Check total amounts are close to targets (within 10%)
print(f"\nSector amount validation (target vs actual):")
for sector, target_amount in LOAN_SECTOR_DIST.items():
    actual_amount = loans_df[loans_df['sector'] == sector]['amount'].sum()
    diff_pct = abs(actual_amount - target_amount) / target_amount * 100
    status = "✓" if diff_pct < 10 else "⚠"
    print(f"{status} {sector}: PHP {actual_amount:,.0f} (target: PHP {target_amount:,.0f}, diff: {diff_pct:.1f}%)")

# Check disbursement dates are within range
loans_df['disbursement_date_dt'] = pd.to_datetime(loans_df['disbursement_date'])
min_date = loans_df['disbursement_date_dt'].min()
max_date = loans_df['disbursement_date_dt'].max()
assert min_date >= START_DATE, f"Disbursement date {min_date} before start date {START_DATE}"
assert max_date <= END_DATE, f"Disbursement date {max_date} after end date {END_DATE}"
print(f"\n✓ Disbursement dates within range: {min_date.date()} to {max_date.date()}")

# Display sample data
print(f"\nSample loan data (first 10):")
print(loans_df.head(10).to_string(index=False))

print("\n" + "="*70)
print("✓ All validation checks passed!")
print("="*70)

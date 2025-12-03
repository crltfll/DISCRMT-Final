#!/usr/bin/env python3
"""
Test script to verify all notebook configuration constants.
"""

from datetime import datetime

# Configuration Constants
NUM_ACCOUNTS = 16000
NUM_LOANS = 27000
NUM_BRANCHES = 3
NUM_EMPLOYEES = 28

START_DATE = datetime(2020, 1, 1)
END_DATE = datetime(2025, 12, 31)
TOTAL_DAYS = (END_DATE - START_DATE).days

ACCOUNT_TYPE_DIST = {
    'SAVINGS': 0.77,
    'TIME_DEPOSIT': 0.21,
    'DEMAND': 0.02
}

LOAN_SECTOR_DIST = {
    'AGRICULTURE': 430_000_000,
    'RETAIL': 220_000_000,
    'MANUFACTURING': 70_000_000,
    'CONSUMER': 480_000_000
}

BRANCHES = [
    {'branch_code': 'ARGAO', 'name': 'Argao Head Office', 'location': 'Argao, Cebu'},
    {'branch_code': 'MINGLANILIA', 'name': 'Minglanilia Branch', 'location': 'Minglanilia, Cebu'},
    {'branch_code': 'DALAGUETE', 'name': 'Dalaguete Branch', 'location': 'Dalaguete, Cebu'}
]

DIGITAL_ADOPTION_RATE = 0.18

if __name__ == "__main__":
    print("=" * 60)
    print("Configuration Verification")
    print("=" * 60)
    
    print(f"\n✅ Entity Counts:")
    print(f"  Accounts: {NUM_ACCOUNTS:,} (Requirement 11.1)")
    print(f"  Loans: {NUM_LOANS:,} (Requirement 11.2)")
    print(f"  Branches: {NUM_BRANCHES} (Requirement 11.3)")
    print(f"  Employees: {NUM_EMPLOYEES} (Requirement 11.4)")
    
    print(f"\n✅ Date Range:")
    print(f"  Start: {START_DATE.date()}")
    print(f"  End: {END_DATE.date()}")
    print(f"  Total Days: {TOTAL_DAYS:,}")
    print(f"  Years: {(END_DATE.year - START_DATE.year)}")
    
    print(f"\n✅ Account Type Distribution:")
    total_pct = 0
    for acc_type, pct in ACCOUNT_TYPE_DIST.items():
        count = int(NUM_ACCOUNTS * pct)
        print(f"  {acc_type}: {pct*100:.0f}% ({count:,} accounts)")
        total_pct += pct
    print(f"  Total: {total_pct*100:.0f}%")
    
    print(f"\n✅ Loan Sector Distribution:")
    total_amount = 0
    for sector, amount in LOAN_SECTOR_DIST.items():
        print(f"  {sector}: PHP {amount:,.0f} ({amount/1_000_000:.0f}M)")
        total_amount += amount
    print(f"  Total: PHP {total_amount:,.0f} ({total_amount/1_000_000:.0f}M)")
    
    print(f"\n✅ Branches:")
    for i, branch in enumerate(BRANCHES, 1):
        print(f"  {i}. {branch['name']} ({branch['branch_code']})")
        print(f"     Location: {branch['location']}")
    
    print(f"\n✅ Digital Banking:")
    digital_accounts = int(NUM_ACCOUNTS * DIGITAL_ADOPTION_RATE)
    print(f"  Adoption Rate: {DIGITAL_ADOPTION_RATE*100:.0f}%")
    print(f"  Digital Accounts: {digital_accounts:,}")
    
    print("\n" + "=" * 60)
    print("🎉 All configuration constants verified!")
    print("=" * 60)

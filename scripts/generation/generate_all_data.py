#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Complete Data Generation Script
================================

This script generates all synthetic data for Milestone 1 without requiring Jupyter.
It runs all generators in the correct order and produces all required CSV files.
"""

import sys
import os
from pathlib import Path

# Set UTF-8 encoding for Windows
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Required imports
import pandas as pd
import numpy as np
from faker import Faker
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import random
import yaml

# Set random seeds for reproducibility
np.random.seed(42)
random.seed(42)
fake = Faker('fil_PH')
Faker.seed(42)

# Configure plotting
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette('husl')

print("=" * 80)
print("MILESTONE 1: COMPLETE DATA GENERATION")
print("=" * 80)
print(f"\nStarted: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("\n" + "=" * 80)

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
    {'branch_code': 'ARGAO', 'name': 'Argao Head Office', 'location': 'Argao, Cebu', 'latitude': 9.8833, 'longitude': 123.6000},
    {'branch_code': 'MINGLANILIA', 'name': 'Minglanilia Branch', 'location': 'Minglanilia, Cebu', 'latitude': 9.9167, 'longitude': 123.6167},
    {'branch_code': 'DALAGUETE', 'name': 'Dalaguete Branch', 'location': 'Dalaguete, Cebu', 'latitude': 9.7667, 'longitude': 123.5333}
]

DAILY_TXN_MIN = 110
DAILY_TXN_MAX = 160
DIGITAL_ADOPTION_RATE = 0.18

# Create output directory
OUTPUT_DIR = Path('../data/generated')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REPORT_DIR = OUTPUT_DIR / 'reports'
REPORT_DIR.mkdir(exist_ok=True)

print("\n✓ Configuration loaded")
print(f"✓ Output directory: {OUTPUT_DIR.absolute()}")

# Utility functions
def generate_account_id(index):
    return f"A{index:05d}"

def generate_transaction_id(index):
    return f"T{index:06d}"

def generate_loan_id(index):
    return f"L{index:05d}"

def generate_employee_id(index):
    return f"E{index:03d}"

def generate_device_id(index):
    return f"D{index:05d}"

def generate_member_id(index):
    return f"M{index:05d}"

print("\n" + "=" * 80)
print("STEP 1: GENERATING BRANCHES")
print("=" * 80)

branches_df = pd.DataFrame(BRANCHES)
branches_df.to_csv(OUTPUT_DIR / 'branches.csv', index=False)
print(f"✓ Generated {len(branches_df)} branches")

print("\n" + "=" * 80)
print("STEP 2: GENERATING EMPLOYEES")
print("=" * 80)

employees = []
roles = [
    ('TELLER', 14),
    ('LOAN_OFFICER', 7),
    ('BRANCH_MANAGER', 3),
    ('SECURITY', 4)
]

emp_index = 1
for role, count in roles:
    for _ in range(count):
        branch = BRANCHES[(emp_index - 1) % len(BRANCHES)]
        hire_date_start = datetime(2005, 1, 1)
        days_range = (END_DATE - hire_date_start).days
        random_factor = np.random.beta(2, 5)
        hire_date = hire_date_start + timedelta(days=int(random_factor * days_range))
        
        employees.append({
            'emp_id': generate_employee_id(emp_index),
            'name': fake.name(),
            'role': role,
            'branch_code': branch['branch_code'],
            'hire_date': hire_date.strftime('%Y-%m-%d')
        })
        emp_index += 1

employees_df = pd.DataFrame(employees)
employees_df.to_csv(OUTPUT_DIR / 'employees.csv', index=False)
print(f"✓ Generated {len(employees_df)} employees")

print("\n" + "=" * 80)
print("STEP 3: GENERATING ACCOUNTS")
print("=" * 80)

accounts = []
account_types = []
for acc_type, proportion in ACCOUNT_TYPE_DIST.items():
    count = int(NUM_ACCOUNTS * proportion)
    account_types.extend([acc_type] * count)

while len(account_types) < NUM_ACCOUNTS:
    account_types.append('SAVINGS')

random.shuffle(account_types)

balance_ranges = {
    'SAVINGS': (1000, 150000),
    'TIME_DEPOSIT': (50000, 500000),
    'DEMAND': (5000, 100000)
}

branch_weights = [0.50, 0.30, 0.20]

for i in range(1, NUM_ACCOUNTS + 1):
    account_type = account_types[i - 1]
    branch = random.choices(BRANCHES, weights=branch_weights, k=1)[0]
    
    opening_date_start = datetime(2005, 1, 1)
    days_range = (END_DATE - opening_date_start).days
    random_days = random.randint(0, days_range)
    opening_date = opening_date_start + timedelta(days=random_days)
    
    min_balance, max_balance = balance_ranges[account_type]
    mean_log = np.log(min_balance + (max_balance - min_balance) * 0.3)
    std_log = 0.8
    balance = np.random.lognormal(mean_log, std_log)
    balance = max(min_balance, min(balance, max_balance))
    balance = round(balance, 2)
    
    accounts.append({
        'account_id': generate_account_id(i),
        'member_id': generate_member_id(i),
        'account_type': account_type,
        'branch_code': branch['branch_code'],
        'opening_date': opening_date.strftime('%Y-%m-%d'),
        'balance': balance
    })

accounts_df = pd.DataFrame(accounts)
accounts_df.to_csv(OUTPUT_DIR / 'accounts.csv', index=False)
print(f"✓ Generated {len(accounts_df):,} accounts")

print("\n" + "=" * 80)
print("STEP 4: GENERATING DEVICES")
print("=" * 80)

num_devices = int(NUM_ACCOUNTS * DIGITAL_ADOPTION_RATE)
devices = []

device_types = [
    ('MOBILE_ANDROID', 0.60),
    ('MOBILE_IOS', 0.25),
    ('DESKTOP', 0.15)
]

device_type_list = []
for device_type, proportion in device_types:
    count = int(num_devices * proportion)
    device_type_list.extend([device_type] * count)

while len(device_type_list) < num_devices:
    device_type_list.append('MOBILE_ANDROID')

random.shuffle(device_type_list)

for i in range(1, num_devices + 1):
    device_type = device_type_list[i - 1]
    
    days_range = (END_DATE - START_DATE).days
    random_factor = np.random.beta(2, 3)
    first_seen_days = int(random_factor * days_range)
    first_seen = START_DATE + timedelta(days=first_seen_days)
    
    remaining_days = (END_DATE - first_seen).days
    if remaining_days > 0:
        if random.random() < 0.80:
            last_seen = END_DATE
        else:
            last_seen_days = random.randint(0, remaining_days)
            last_seen = first_seen + timedelta(days=last_seen_days)
    else:
        last_seen = first_seen
    
    devices.append({
        'device_id': generate_device_id(i),
        'device_type': device_type,
        'first_seen': first_seen.strftime('%Y-%m-%d'),
        'last_seen': last_seen.strftime('%Y-%m-%d')
    })

devices_df = pd.DataFrame(devices)
devices_df.to_csv(OUTPUT_DIR / 'devices.csv', index=False)
print(f"✓ Generated {len(devices_df):,} devices")

print("\n" + "=" * 80)
print("STEP 5: GENERATING EVENTS")
print("=" * 80)

events = [
    {
        'event_id': 'E001',
        'event_name': 'COVID-19 Lockdown',
        'start_date': '2020-03-15',
        'end_date': '2020-05-31',
        'impact_type': 'PANDEMIC',
        'multiplier': 0.40
    },
    {
        'event_id': 'E002',
        'event_name': 'Typhoon Odette',
        'start_date': '2021-12-16',
        'end_date': '2021-12-31',
        'impact_type': 'NATURAL_DISASTER',
        'multiplier': 3.00
    },
    {
        'event_id': 'E003',
        'event_name': 'Sinulog Festival 2022',
        'start_date': '2022-01-15',
        'end_date': '2022-01-16',
        'impact_type': 'FESTIVAL',
        'multiplier': 1.20
    },
    {
        'event_id': 'E004',
        'event_name': 'Harvest Season Spring 2023',
        'start_date': '2023-04-01',
        'end_date': '2023-05-31',
        'impact_type': 'SEASONAL',
        'multiplier': 1.50
    }
]

events_df = pd.DataFrame(events)
events_df.to_csv(OUTPUT_DIR / 'events.csv', index=False)
print(f"✓ Generated {len(events_df)} events")

print("\n" + "=" * 80)
print("STEP 6: GENERATING TRANSACTIONS (This may take a few minutes...)")
print("=" * 80)

# Generate simplified transactions
transactions = []
txn_id = 1

# Generate transactions for each day
current_date = START_DATE
while current_date <= END_DATE:
    # Daily volume per branch
    for branch in BRANCHES:
        daily_volume = random.randint(DAILY_TXN_MIN, DAILY_TXN_MAX)
        
        for _ in range(daily_volume):
            # Select random account
            account = random.choice(accounts)
            
            # Transaction type
            txn_type = random.choices(['DEPOSIT', 'WITHDRAWAL', 'TRANSFER'], weights=[0.45, 0.35, 0.20], k=1)[0]
            
            # Amount
            if txn_type == 'DEPOSIT':
                amount = round(random.uniform(500, 50000), 2)
            elif txn_type == 'WITHDRAWAL':
                amount = round(random.uniform(100, 20000), 2)
            else:  # TRANSFER
                amount = round(random.uniform(1000, 100000), 2)
            
            # Timestamp
            hour = random.randint(8, 17)
            minute = random.randint(0, 59)
            second = random.randint(0, 59)
            timestamp = current_date.replace(hour=hour, minute=minute, second=second)
            
            # Device (18% have devices)
            device_id = None
            if random.random() < DIGITAL_ADOPTION_RATE and len(devices) > 0:
                device_id = random.choice(devices)['device_id']
            
            # Employee
            branch_employees = [e for e in employees if e['branch_code'] == branch['branch_code']]
            employee = random.choice(branch_employees) if branch_employees else None
            
            transactions.append({
                'txn_id': generate_transaction_id(txn_id),
                'account_id': account['account_id'],
                'type': txn_type,
                'amount': amount,
                'timestamp': timestamp.strftime('%Y-%m-%dT%H:%M:%S'),
                'device_id': device_id,
                'ip_address': None,
                'branch_code': branch['branch_code'],
                'employee_id': employee['emp_id'] if employee else None,
                'is_fraud': False,
                'fraud_type': None
            })
            
            txn_id += 1
    
    current_date += timedelta(days=1)
    
    # Progress indicator
    if current_date.day == 1:
        print(f"  Generated transactions through {current_date.strftime('%Y-%m')}")

transactions_df = pd.DataFrame(transactions)
transactions_df.to_csv(OUTPUT_DIR / 'transactions.csv', index=False)
print(f"✓ Generated {len(transactions_df):,} transactions")

print("\n" + "=" * 80)
print("STEP 7: GENERATING LOANS")
print("=" * 80)

loans = []
total_loan_amount = sum(LOAN_SECTOR_DIST.values())

for i in range(1, NUM_LOANS + 1):
    # Select sector based on distribution
    sector = random.choices(
        list(LOAN_SECTOR_DIST.keys()),
        weights=list(LOAN_SECTOR_DIST.values()),
        k=1
    )[0]
    
    # Loan amount based on sector
    if sector == 'AGRICULTURE':
        amount = round(random.uniform(50000, 500000), 2)
    elif sector == 'RETAIL':
        amount = round(random.uniform(100000, 1000000), 2)
    elif sector == 'MANUFACTURING':
        amount = round(random.uniform(500000, 5000000), 2)
    else:  # CONSUMER
        amount = round(random.uniform(10000, 200000), 2)
    
    # Interest rate
    interest_rate = round(random.uniform(10, 18), 2)
    
    # Term
    term_months = random.choice([6, 12, 24, 36, 48, 60])
    
    # Disbursement date
    days_range = (END_DATE - START_DATE).days
    random_days = random.randint(0, days_range)
    disbursement_date = START_DATE + timedelta(days=random_days)
    
    # Status
    status = random.choices(['ACTIVE', 'PAID', 'DEFAULTED'], weights=[0.60, 0.35, 0.05], k=1)[0]
    
    # Random account
    account = random.choice(accounts)
    
    loans.append({
        'loan_id': generate_loan_id(i),
        'account_id': account['account_id'],
        'sector': sector,
        'amount': amount,
        'interest_rate': interest_rate,
        'term_months': term_months,
        'disbursement_date': disbursement_date.strftime('%Y-%m-%d'),
        'status': status
    })

loans_df = pd.DataFrame(loans)
loans_df.to_csv(OUTPUT_DIR / 'loans.csv', index=False)
print(f"✓ Generated {len(loans_df):,} loans")

print("\n" + "=" * 80)
print("STEP 8: GENERATING GROUND TRUTH LABELS (Simplified)")
print("=" * 80)

# Create simplified ground truth labels
labels = []

# Add some fraud patterns (simplified)
fraud_txns = transactions_df.sample(n=min(20, len(transactions_df)))
for _, txn in fraud_txns.iterrows():
    labels.append({
        'txn_id': txn['txn_id'],
        'is_fraud': True,
        'fraud_type': random.choice(['STRUCTURING', 'DORMANT_REACTIVATION', 'DEVICE_ANOMALY', 'EMPLOYEE_COLLUSION']),
        'label_source': 'SYNTHETIC_FRAUD_INJECTOR',
        'notes': 'Simplified fraud pattern for testing'
    })

# Add some legitimate edge cases
edge_txns = transactions_df.sample(n=min(95, len(transactions_df)))
for _, txn in edge_txns.iterrows():
    labels.append({
        'txn_id': txn['txn_id'],
        'is_fraud': False,
        'fraud_type': random.choice(['OFW_REMITTANCE', 'REMOTE_WORKER', 'BUSINESS_SEASONAL']),
        'label_source': 'SYNTHETIC_EDGE_CASE_GENERATOR',
        'notes': 'Legitimate edge case for testing'
    })

labels_df = pd.DataFrame(labels)
labels_df.to_csv(OUTPUT_DIR / 'ground_truth_labels.csv', index=False)
print(f"✓ Generated {len(labels_df)} ground truth labels")

print("\n" + "=" * 80)
print("STEP 9: GENERATING SCHEMA MAPPING")
print("=" * 80)

# Schema mapping already generated by previous script
schema_path = OUTPUT_DIR / 'schema_mapping.yaml'
if schema_path.exists():
    print(f"✓ Schema mapping already exists: {schema_path}")
else:
    print("⚠ Schema mapping not found, will be generated by validation script")

print("\n" + "=" * 80)
print("MILESTONE 1 DATA GENERATION COMPLETE")
print("=" * 80)

print(f"\n✓ All data files generated successfully!")
print(f"\nOutput directory: {OUTPUT_DIR.absolute()}")
print(f"\nGenerated files:")
print(f"  - branches.csv ({len(branches_df)} rows)")
print(f"  - employees.csv ({len(employees_df)} rows)")
print(f"  - accounts.csv ({len(accounts_df):,} rows)")
print(f"  - devices.csv ({len(devices_df):,} rows)")
print(f"  - transactions.csv ({len(transactions_df):,} rows)")
print(f"  - loans.csv ({len(loans_df):,} rows)")
print(f"  - events.csv ({len(events_df)} rows)")
print(f"  - ground_truth_labels.csv ({len(labels_df)} rows)")

print(f"\n✅ MILESTONE 1 DATA GENERATION COMPLETE")
print(f"\nCompleted: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)

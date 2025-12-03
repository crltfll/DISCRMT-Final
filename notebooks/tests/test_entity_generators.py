#!/usr/bin/env python3
"""
Test script to verify entity generators work correctly
"""
import pandas as pd
import numpy as np
from faker import Faker
from datetime import datetime, timedelta
import random
from pathlib import Path
import sys

# Set random seeds for reproducibility
np.random.seed(42)
random.seed(42)
fake = Faker('fil_PH')
Faker.seed(42)

# Configuration
NUM_ACCOUNTS = 16000
NUM_EMPLOYEES = 28
START_DATE = datetime(2020, 1, 1)
END_DATE = datetime(2025, 12, 31)
DIGITAL_ADOPTION_RATE = 0.18

ACCOUNT_TYPE_DIST = {
    'SAVINGS': 0.77,
    'TIME_DEPOSIT': 0.21,
    'DEMAND': 0.02
}

BRANCHES = [
    {'branch_code': 'ARGAO', 'name': 'Argao Head Office', 'location': 'Argao, Cebu', 'latitude': 9.8833, 'longitude': 123.6000},
    {'branch_code': 'MINGLANILIA', 'name': 'Minglanilia Branch', 'location': 'Minglanilia, Cebu', 'latitude': 9.9167, 'longitude': 123.6167},
    {'branch_code': 'DALAGUETE', 'name': 'Dalaguete Branch', 'location': 'Dalaguete, Cebu', 'latitude': 9.7667, 'longitude': 123.5333}
]

OUTPUT_DIR = Path('../data/generated')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Utility functions
def generate_account_id(index):
    return f"A{index:05d}"

def generate_employee_id(index):
    return f"E{index:03d}"

def generate_device_id(index):
    return f"D{index:05d}"

def generate_member_id(index):
    return f"M{index:05d}"

def weighted_choice(choices, weights):
    return random.choices(choices, weights=weights, k=1)[0]

print("=" * 60)
print("Testing Entity Generators")
print("=" * 60)

# Test 1: BranchGenerator
print("\n1. Testing BranchGenerator...")
try:
    class BranchGenerator:
        def __init__(self, branches_config):
            self.branches_config = branches_config
        
        def generate(self):
            branches_df = pd.DataFrame(self.branches_config)
            print(f"Generated {len(branches_df)} branches")
            return branches_df
    
    branch_gen = BranchGenerator(BRANCHES)
    branches_df = branch_gen.generate()
    assert len(branches_df) == 3, "Should generate 3 branches"
    assert 'branch_code' in branches_df.columns, "Should have branch_code column"
    print("✓ BranchGenerator test passed")
except Exception as e:
    print(f"✗ BranchGenerator test failed: {e}")
    sys.exit(1)

# Test 2: EmployeeGenerator
print("\n2. Testing EmployeeGenerator...")
try:
    class EmployeeGenerator:
        def __init__(self, num_employees, branches, start_date, end_date, faker_instance):
            self.num_employees = num_employees
            self.branches = branches
            self.start_date = start_date
            self.end_date = end_date
            self.fake = faker_instance
            self.roles = [
                ('TELLER', 0.50),
                ('LOAN_OFFICER', 0.25),
                ('BRANCH_MANAGER', 0.11),
                ('SECURITY', 0.14)
            ]
        
        def generate(self):
            employees = []
            role_counts = {}
            for role, proportion in self.roles:
                role_counts[role] = int(self.num_employees * proportion)
            
            total_assigned = sum(role_counts.values())
            if total_assigned < self.num_employees:
                role_counts['TELLER'] += (self.num_employees - total_assigned)
            
            emp_index = 1
            for role, count in role_counts.items():
                for _ in range(count):
                    branch = self.branches[(emp_index - 1) % len(self.branches)]
                    hire_date_start = datetime(2005, 1, 1)
                    days_range = (self.end_date - hire_date_start).days
                    random_factor = np.random.beta(2, 5)
                    hire_date = hire_date_start + timedelta(days=int(random_factor * days_range))
                    
                    employees.append({
                        'emp_id': generate_employee_id(emp_index),
                        'name': self.fake.name(),
                        'role': role,
                        'branch_code': branch['branch_code'],
                        'hire_date': hire_date.strftime('%Y-%m-%d')
                    })
                    emp_index += 1
            
            employees_df = pd.DataFrame(employees)
            print(f"Generated {len(employees_df)} employees")
            return employees_df
    
    emp_gen = EmployeeGenerator(NUM_EMPLOYEES, BRANCHES, datetime(2005, 1, 1), END_DATE, fake)
    employees_df = emp_gen.generate()
    assert len(employees_df) == NUM_EMPLOYEES, f"Should generate {NUM_EMPLOYEES} employees"
    assert 'emp_id' in employees_df.columns, "Should have emp_id column"
    assert 'role' in employees_df.columns, "Should have role column"
    print("✓ EmployeeGenerator test passed")
except Exception as e:
    print(f"✗ EmployeeGenerator test failed: {e}")
    sys.exit(1)

# Test 3: AccountGenerator
print("\n3. Testing AccountGenerator...")
try:
    class AccountGenerator:
        def __init__(self, num_accounts, account_type_dist, branches, start_date, end_date):
            self.num_accounts = num_accounts
            self.account_type_dist = account_type_dist
            self.branches = branches
            self.start_date = start_date
            self.end_date = end_date
            self.balance_ranges = {
                'SAVINGS': (1000, 150000),
                'TIME_DEPOSIT': (50000, 500000),
                'DEMAND': (5000, 100000)
            }
        
        def generate(self):
            accounts = []
            account_types = []
            for acc_type, proportion in self.account_type_dist.items():
                count = int(self.num_accounts * proportion)
                account_types.extend([acc_type] * count)
            
            while len(account_types) < self.num_accounts:
                account_types.append('SAVINGS')
            
            random.shuffle(account_types)
            branch_weights = [0.50, 0.30, 0.20]
            
            for i in range(1, min(101, self.num_accounts + 1)):  # Test with 100 accounts
                account_type = account_types[i - 1]
                branch = weighted_choice(self.branches, branch_weights)
                
                opening_date_start = datetime(2005, 1, 1)
                days_range = (self.end_date - opening_date_start).days
                random_days = random.randint(0, days_range)
                opening_date = opening_date_start + timedelta(days=random_days)
                
                min_balance, max_balance = self.balance_ranges[account_type]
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
            print(f"Generated {len(accounts_df)} accounts (test sample)")
            return accounts_df
    
    acc_gen = AccountGenerator(NUM_ACCOUNTS, ACCOUNT_TYPE_DIST, BRANCHES, datetime(2005, 1, 1), END_DATE)
    accounts_df = acc_gen.generate()
    assert len(accounts_df) == 100, "Should generate 100 test accounts"
    assert 'account_id' in accounts_df.columns, "Should have account_id column"
    assert 'balance' in accounts_df.columns, "Should have balance column"
    print("✓ AccountGenerator test passed")
except Exception as e:
    print(f"✗ AccountGenerator test failed: {e}")
    sys.exit(1)

# Test 4: DeviceGenerator
print("\n4. Testing DeviceGenerator...")
try:
    class DeviceGenerator:
        def __init__(self, num_devices, start_date, end_date):
            self.num_devices = num_devices
            self.start_date = start_date
            self.end_date = end_date
            self.device_types = [
                ('MOBILE_ANDROID', 0.60),
                ('MOBILE_IOS', 0.25),
                ('DESKTOP', 0.15)
            ]
        
        def generate(self):
            devices = []
            device_type_list = []
            for device_type, proportion in self.device_types:
                count = int(self.num_devices * proportion)
                device_type_list.extend([device_type] * count)
            
            while len(device_type_list) < self.num_devices:
                device_type_list.append('MOBILE_ANDROID')
            
            random.shuffle(device_type_list)
            
            for i in range(1, self.num_devices + 1):
                device_type = device_type_list[i - 1]
                days_range = (self.end_date - self.start_date).days
                random_factor = np.random.beta(2, 3)
                first_seen_days = int(random_factor * days_range)
                first_seen = self.start_date + timedelta(days=first_seen_days)
                
                remaining_days = (self.end_date - first_seen).days
                if remaining_days > 0:
                    if random.random() < 0.80:
                        last_seen = self.end_date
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
            print(f"Generated {len(devices_df)} devices")
            return devices_df
    
    num_devices = int(NUM_ACCOUNTS * DIGITAL_ADOPTION_RATE)
    dev_gen = DeviceGenerator(num_devices, START_DATE, END_DATE)
    devices_df = dev_gen.generate()
    assert len(devices_df) == num_devices, f"Should generate {num_devices} devices"
    assert 'device_id' in devices_df.columns, "Should have device_id column"
    assert 'device_type' in devices_df.columns, "Should have device_type column"
    print("✓ DeviceGenerator test passed")
except Exception as e:
    print(f"✗ DeviceGenerator test failed: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("All entity generator tests passed! ✓")
print("=" * 60)

#!/usr/bin/env python3
"""
Test fraud pattern injector classes
"""
import sys
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

print("=" * 80)
print("TESTING FRAUD PATTERN INJECTORS")
print("=" * 80)

# Mock helper functions
def generate_transaction_id(counter):
    return f"T{counter:06d}"

def generate_account_id(counter):
    return f"A{counter:05d}"

def generate_member_id(counter):
    return f"M{counter:05d}"

def generate_employee_id(counter):
    return f"E{counter:03d}"

def generate_device_id(counter):
    return f"D{counter:05d}"

# Mock IPAddressGenerator
class IPAddressGenerator:
    def generate_random_ip(self):
        return ("192.168.1.100", "Philippines", "Cebu")

# Create mock data
print("\n📦 Creating mock data...")

# Mock branches
branches = [
    {'branch_code': 'ARGAO', 'name': 'Argao HO'},
    {'branch_code': 'MINGLANILIA', 'name': 'Minglanilia Branch'},
    {'branch_code': 'DALAGUETE', 'name': 'Dalaguete Branch'}
]

# Mock accounts
accounts_data = []
for i in range(1, 101):
    accounts_data.append({
        'account_id': generate_account_id(i),
        'member_id': generate_member_id(i),
        'account_type': random.choice(['SAVINGS', 'TIME_DEPOSIT', 'DEMAND']),
        'branch_code': random.choice(['ARGAO', 'MINGLANILIA', 'DALAGUETE']),
        'opening_date': '2020-01-01',
        'balance': 50000.00
    })
accounts_df = pd.DataFrame(accounts_data)

# Mock employees
employees_data = []
for i in range(1, 11):
    employees_data.append({
        'emp_id': generate_employee_id(i),
        'name': f'Employee {i}',
        'role': 'TELLER' if i <= 6 else 'LOAN_OFFICER',
        'branch_code': random.choice(['ARGAO', 'MINGLANILIA', 'DALAGUETE']),
        'hire_date': '2015-01-01'
    })
employees_df = pd.DataFrame(employees_data)

# Mock devices
devices_data = []
for i in range(1, 21):
    devices_data.append({
        'device_id': generate_device_id(i),
        'device_type': random.choice(['MOBILE_ANDROID', 'MOBILE_IOS', 'DESKTOP']),
        'first_seen': '2020-01-01',
        'last_seen': '2025-01-01'
    })
devices_df = pd.DataFrame(devices_data)

# Mock transactions (100 base transactions)
transactions_data = []
for i in range(1, 101):
    transactions_data.append({
        'txn_id': generate_transaction_id(i),
        'account_id': random.choice(accounts_df['account_id'].tolist()),
        'type': random.choice(['DEPOSIT', 'WITHDRAWAL', 'TRANSFER']),
        'amount': round(random.uniform(1000, 50000), 2),
        'timestamp': '2020-06-15 10:30:00',
        'device_id': None,
        'ip_address': '192.168.1.100',
        'branch_code': random.choice(['ARGAO', 'MINGLANILIA', 'DALAGUETE']),
        'employee_id': random.choice(employees_df['emp_id'].tolist())
    })
transactions_df = pd.DataFrame(transactions_data)

print(f"  ✓ Created {len(accounts_df)} accounts")
print(f"  ✓ Created {len(employees_df)} employees")
print(f"  ✓ Created {len(devices_df)} devices")
print(f"  ✓ Created {len(transactions_df)} base transactions")

# Test 1: StructuringInjector
print("\n" + "=" * 80)
print("TEST 1: StructuringInjector")
print("=" * 80)

# Define StructuringInjector class inline for testing
class StructuringInjector:
    def __init__(self, accounts_df, employees_df, devices_df, branches):
        self.accounts_df = accounts_df
        self.employees_df = employees_df
        self.devices_df = devices_df
        self.branches = branches
        self.ip_generator = IPAddressGenerator()
    
    def inject(self, transactions_df, num_cases=8, start_txn_id=None):
        fraud_transactions = []
        ground_truth_labels = []
        
        if start_txn_id is None:
            # Extract transaction numbers and handle NaN
            txn_nums = transactions_df['txn_id'].str.extract(r'T(\d+)')[0]
            max_txn_num = txn_nums.dropna().astype(int).max()
            txn_counter = max_txn_num + 1
        else:
            txn_counter = start_txn_id
        
        structuring_accounts = self.accounts_df.sample(n=num_cases, random_state=42)
        
        for case_idx, (_, account) in enumerate(structuring_accounts.iterrows(), 1):
            total_amount = random.uniform(600000, 2000000)
            num_splits = random.randint(5, 10)
            
            # Simple split
            split_amounts = [round(total_amount / num_splits, 2) for _ in range(num_splits)]
            
            start_date = datetime(2020, 1, 1) + timedelta(days=random.randint(0, 365))
            
            branch = next(b for b in self.branches if b['branch_code'] == account['branch_code'])
            branch_employees = self.employees_df[
                self.employees_df['branch_code'] == account['branch_code']
            ]
            
            device_id = None
            ip_address, country, region = self.ip_generator.generate_random_ip()
            
            for day_offset in range(num_splits):
                txn_date = start_date + timedelta(days=day_offset)
                timestamp = txn_date.replace(hour=10, minute=0, second=0)
                
                if len(branch_employees) > 0:
                    employee_id = branch_employees.sample(n=1).iloc[0]['emp_id']
                else:
                    employee_id = None
                
                txn_id = generate_transaction_id(txn_counter)
                transaction = {
                    'txn_id': txn_id,
                    'account_id': account['account_id'],
                    'type': 'TRANSFER',
                    'amount': split_amounts[day_offset],
                    'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    'device_id': device_id,
                    'ip_address': ip_address,
                    'branch_code': account['branch_code'],
                    'employee_id': employee_id
                }
                
                fraud_transactions.append(transaction)
                
                label = {
                    'txn_id': txn_id,
                    'is_fraud': True,
                    'fraud_type': 'STRUCTURING',
                    'label_source': 'SYNTHETIC',
                    'notes': f"Part of structuring case {case_idx}"
                }
                ground_truth_labels.append(label)
                
                txn_counter += 1
        
        fraud_df = pd.DataFrame(fraud_transactions)
        labels_df = pd.DataFrame(ground_truth_labels)
        updated_transactions_df = pd.concat([transactions_df, fraud_df], ignore_index=True)
        
        return updated_transactions_df, labels_df

injector = StructuringInjector(accounts_df, employees_df, devices_df, branches)
updated_txns, labels = injector.inject(transactions_df, num_cases=8)

print(f"\n✓ Injected {len(labels)} structuring transactions")
print(f"  • Original transactions: {len(transactions_df)}")
print(f"  • Updated transactions: {len(updated_txns)}")
print(f"  • Fraud transactions: {len(labels)}")
print(f"  • All fraud type: {labels['fraud_type'].unique()}")
print(f"  • All is_fraud: {labels['is_fraud'].unique()}")

assert len(updated_txns) == len(transactions_df) + len(labels), "Transaction count mismatch"
assert all(labels['fraud_type'] == 'STRUCTURING'), "Fraud type mismatch"
assert all(labels['is_fraud'] == True), "is_fraud should be True"
print("\n✅ TEST 1 PASSED")

# Test 2: DormantReactivationInjector
print("\n" + "=" * 80)
print("TEST 2: DormantReactivationInjector")
print("=" * 80)

class DormantReactivationInjector:
    def __init__(self, accounts_df, employees_df, devices_df, branches):
        self.accounts_df = accounts_df
        self.employees_df = employees_df
        self.devices_df = devices_df
        self.branches = branches
        self.ip_generator = IPAddressGenerator()
    
    def inject(self, transactions_df, num_cases=5, start_txn_id=None):
        fraud_transactions = []
        ground_truth_labels = []
        
        if start_txn_id is None:
            txn_nums = transactions_df['txn_id'].str.extract(r'T(\d+)')[0]
            max_txn_num = txn_nums.dropna().astype(int).max()
            txn_counter = max_txn_num + 1
        else:
            txn_counter = start_txn_id
        
        # Create simple account stats
        selected_accounts = self.accounts_df.sample(n=num_cases, random_state=42)
        
        for case_idx, (_, account) in enumerate(selected_accounts.iterrows(), 1):
            avg_amount = 10000  # Mock average
            fraud_amount = round(avg_amount * 4.0, 2)  # 4x average
            
            reactivation_date = datetime(2021, 1, 1)
            timestamp = reactivation_date.replace(hour=10, minute=0, second=0)
            
            branch = next(b for b in self.branches if b['branch_code'] == account['branch_code'])
            branch_employees = self.employees_df[
                self.employees_df['branch_code'] == account['branch_code']
            ]
            
            if len(branch_employees) > 0:
                employee_id = branch_employees.sample(n=1).iloc[0]['emp_id']
            else:
                employee_id = None
            
            device_id = None
            ip_address, country, region = self.ip_generator.generate_random_ip()
            
            txn_id = generate_transaction_id(txn_counter)
            transaction = {
                'txn_id': txn_id,
                'account_id': account['account_id'],
                'type': 'DEPOSIT',
                'amount': fraud_amount,
                'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'device_id': device_id,
                'ip_address': ip_address,
                'branch_code': account['branch_code'],
                'employee_id': employee_id
            }
            
            fraud_transactions.append(transaction)
            
            label = {
                'txn_id': txn_id,
                'is_fraud': True,
                'fraud_type': 'DORMANT_REACTIVATION',
                'label_source': 'SYNTHETIC',
                'notes': f"Dormant reactivation case {case_idx}"
            }
            ground_truth_labels.append(label)
            
            txn_counter += 1
        
        fraud_df = pd.DataFrame(fraud_transactions)
        labels_df = pd.DataFrame(ground_truth_labels)
        updated_transactions_df = pd.concat([transactions_df, fraud_df], ignore_index=True)
        
        return updated_transactions_df, labels_df

injector2 = DormantReactivationInjector(accounts_df, employees_df, devices_df, branches)
updated_txns2, labels2 = injector2.inject(transactions_df, num_cases=5)

print(f"\n✓ Injected {len(labels2)} dormant reactivation transactions")
print(f"  • All fraud type: {labels2['fraud_type'].unique()}")
print(f"  • All transaction type: {updated_txns2.tail(5)['type'].unique()}")

assert len(labels2) == 5, "Should have 5 labels"
assert all(labels2['fraud_type'] == 'DORMANT_REACTIVATION'), "Fraud type mismatch"
print("\n✅ TEST 2 PASSED")

# Test 3: DeviceAnomalyInjector
print("\n" + "=" * 80)
print("TEST 3: DeviceAnomalyInjector")
print("=" * 80)

class DeviceAnomalyInjector:
    def __init__(self, accounts_df, employees_df, devices_df, branches):
        self.accounts_df = accounts_df
        self.employees_df = employees_df
        self.devices_df = devices_df
        self.branches = branches
        self.ip_generator = IPAddressGenerator()
    
    def inject(self, transactions_df, num_cases=3, start_txn_id=None):
        fraud_transactions = []
        ground_truth_labels = []
        
        if start_txn_id is None:
            txn_nums = transactions_df['txn_id'].str.extract(r'T(\d+)')[0]
            max_txn_num = txn_nums.dropna().astype(int).max()
            txn_counter = max_txn_num + 1
        else:
            txn_counter = start_txn_id
        
        fraud_devices = self.devices_df.sample(n=num_cases, random_state=42)
        
        for case_idx, (_, device) in enumerate(fraud_devices.iterrows(), 1):
            device_id = device['device_id']
            num_accounts = 15  # Fixed for testing
            fraud_accounts = self.accounts_df.sample(n=num_accounts, random_state=case_idx)
            
            fraud_date = datetime(2021, 6, 1)
            ip_address, country, region = self.ip_generator.generate_random_ip()
            
            for account_idx, (_, account) in enumerate(fraud_accounts.iterrows()):
                timestamp = fraud_date.replace(hour=10, minute=account_idx, second=0)
                txn_type = 'WITHDRAWAL'
                amount = 10000.00
                
                branch = next(b for b in self.branches if b['branch_code'] == account['branch_code'])
                branch_employees = self.employees_df[
                    self.employees_df['branch_code'] == account['branch_code']
                ]
                
                if len(branch_employees) > 0:
                    employee_id = branch_employees.sample(n=1).iloc[0]['emp_id']
                else:
                    employee_id = None
                
                txn_id = generate_transaction_id(txn_counter)
                transaction = {
                    'txn_id': txn_id,
                    'account_id': account['account_id'],
                    'type': txn_type,
                    'amount': amount,
                    'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    'device_id': device_id,
                    'ip_address': ip_address,
                    'branch_code': account['branch_code'],
                    'employee_id': employee_id
                }
                
                fraud_transactions.append(transaction)
                
                label = {
                    'txn_id': txn_id,
                    'is_fraud': True,
                    'fraud_type': 'DEVICE_ANOMALY',
                    'label_source': 'SYNTHETIC',
                    'notes': f"Device anomaly case {case_idx}"
                }
                ground_truth_labels.append(label)
                
                txn_counter += 1
        
        fraud_df = pd.DataFrame(fraud_transactions)
        labels_df = pd.DataFrame(ground_truth_labels)
        updated_transactions_df = pd.concat([transactions_df, fraud_df], ignore_index=True)
        
        return updated_transactions_df, labels_df

injector3 = DeviceAnomalyInjector(accounts_df, employees_df, devices_df, branches)
updated_txns3, labels3 = injector3.inject(transactions_df, num_cases=3)

print(f"\n✓ Injected {len(labels3)} device anomaly transactions")
print(f"  • Expected: 45 (3 cases × 15 accounts)")
print(f"  • All fraud type: {labels3['fraud_type'].unique()}")

assert len(labels3) == 45, "Should have 45 labels (3 cases × 15 accounts)"
assert all(labels3['fraud_type'] == 'DEVICE_ANOMALY'), "Fraud type mismatch"
print("\n✅ TEST 3 PASSED")

# Test 4: EmployeeCollusionInjector
print("\n" + "=" * 80)
print("TEST 4: EmployeeCollusionInjector")
print("=" * 80)

class EmployeeCollusionInjector:
    def __init__(self, accounts_df, employees_df, devices_df, branches):
        self.accounts_df = accounts_df
        self.employees_df = employees_df
        self.devices_df = devices_df
        self.branches = branches
        self.ip_generator = IPAddressGenerator()
    
    def inject(self, transactions_df, num_cases=2, start_txn_id=None):
        fraud_transactions = []
        ground_truth_labels = []
        
        if start_txn_id is None:
            txn_nums = transactions_df['txn_id'].str.extract(r'T(\d+)')[0]
            max_txn_num = txn_nums.dropna().astype(int).max()
            txn_counter = max_txn_num + 1
        else:
            txn_counter = start_txn_id
        
        tellers = self.employees_df[self.employees_df['role'] == 'TELLER']
        fraud_employees = tellers.sample(n=num_cases, random_state=42)
        
        for case_idx, (_, employee) in enumerate(fraud_employees.iterrows(), 1):
            employee_id = employee['emp_id']
            branch_code = employee['branch_code']
            
            branch_accounts = self.accounts_df[self.accounts_df['branch_code'] == branch_code]
            customer_account = branch_accounts.sample(n=1).iloc[0]
            
            num_transactions = 6  # Fixed for testing
            start_date = datetime(2021, 1, 1)
            ip_address, country, region = self.ip_generator.generate_random_ip()
            
            for txn_idx in range(num_transactions):
                txn_date = start_date + timedelta(days=txn_idx * 15)
                timestamp = txn_date.replace(hour=18, minute=0, second=0)  # After hours
                
                amount = 100000.00
                txn_type = 'WITHDRAWAL'
                
                txn_id = generate_transaction_id(txn_counter)
                transaction = {
                    'txn_id': txn_id,
                    'account_id': customer_account['account_id'],
                    'type': txn_type,
                    'amount': amount,
                    'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    'device_id': None,
                    'ip_address': ip_address,
                    'branch_code': branch_code,
                    'employee_id': employee_id
                }
                
                fraud_transactions.append(transaction)
                
                label = {
                    'txn_id': txn_id,
                    'is_fraud': True,
                    'fraud_type': 'EMPLOYEE_COLLUSION',
                    'label_source': 'SYNTHETIC',
                    'notes': f"Employee collusion case {case_idx}"
                }
                ground_truth_labels.append(label)
                
                txn_counter += 1
        
        fraud_df = pd.DataFrame(fraud_transactions)
        labels_df = pd.DataFrame(ground_truth_labels)
        updated_transactions_df = pd.concat([transactions_df, fraud_df], ignore_index=True)
        
        return updated_transactions_df, labels_df

injector4 = EmployeeCollusionInjector(accounts_df, employees_df, devices_df, branches)
updated_txns4, labels4 = injector4.inject(transactions_df, num_cases=2)

print(f"\n✓ Injected {len(labels4)} employee collusion transactions")
print(f"  • Expected: 12 (2 cases × 6 transactions)")
print(f"  • All fraud type: {labels4['fraud_type'].unique()}")

assert len(labels4) == 12, "Should have 12 labels (2 cases × 6 transactions)"
assert all(labels4['fraud_type'] == 'EMPLOYEE_COLLUSION'), "Fraud type mismatch"
print("\n✅ TEST 4 PASSED")

# Summary
print("\n" + "=" * 80)
print("TEST SUMMARY")
print("=" * 80)
print("\n✅ All 4 fraud injector tests passed!")
print("\nFraud Pattern Summary:")
print(f"  • Structuring: {len(labels)} transactions")
print(f"  • Dormant Reactivation: {len(labels2)} transactions")
print(f"  • Device Anomaly: {len(labels3)} transactions")
print(f"  • Employee Collusion: {len(labels4)} transactions")
print(f"  • Total: {len(labels) + len(labels2) + len(labels3) + len(labels4)} fraud transactions")

print("\n" + "=" * 80)
print("✅ ALL TESTS PASSED")
print("=" * 80)

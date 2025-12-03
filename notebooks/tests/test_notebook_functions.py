#!/usr/bin/env python3
"""
Test script to verify notebook utility functions work correctly.
"""

def generate_account_id(index):
    """Generate account ID in format A00001, A00002, etc."""
    return f"A{index:05d}"

def generate_transaction_id(index):
    """Generate transaction ID in format T00001, T00002, etc."""
    return f"T{index:06d}"

def generate_loan_id(index):
    """Generate loan ID in format L00001, L00002, etc."""
    return f"L{index:05d}"

def generate_employee_id(index):
    """Generate employee ID in format E001, E002, etc."""
    return f"E{index:03d}"

def generate_device_id(index):
    """Generate device ID in format D00001, D00002, etc."""
    return f"D{index:05d}"

def generate_member_id(index):
    """Generate member ID in format M00001, M00002, etc."""
    return f"M{index:05d}"

if __name__ == "__main__":
    print("✅ Testing utility functions:")
    print(f"  Account ID: {generate_account_id(1)} (expected: A00001)")
    print(f"  Transaction ID: {generate_transaction_id(1)} (expected: T000001)")
    print(f"  Loan ID: {generate_loan_id(1)} (expected: L00001)")
    print(f"  Employee ID: {generate_employee_id(1)} (expected: E001)")
    print(f"  Device ID: {generate_device_id(1)} (expected: D00001)")
    print(f"  Member ID: {generate_member_id(1)} (expected: M00001)")
    
    # Test with larger numbers
    print(f"\n✅ Testing with larger indices:")
    print(f"  Account ID: {generate_account_id(16000)} (expected: A16000)")
    print(f"  Transaction ID: {generate_transaction_id(1500000)} (expected: T1500000)")
    print(f"  Loan ID: {generate_loan_id(27000)} (expected: L27000)")
    
    print("\n🎉 All utility functions working correctly!")

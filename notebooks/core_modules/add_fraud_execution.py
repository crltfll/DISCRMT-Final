#!/usr/bin/env python3
"""Execute all fraud injector additions to the notebook"""
import subprocess
import sys

print("=" * 80)
print("ADDING FRAUD PATTERN INJECTORS TO NOTEBOOK")
print("=" * 80)

scripts = [
    "add_fraud_injectors.py",
    "add_dormant_injector.py",
    "add_device_anomaly_injector.py",
    "add_employee_collusion_injector.py"
]

for script in scripts:
    print(f"\nExecuting {script}...")
    result = subprocess.run([sys.executable, script], capture_output=True, text=True, cwd="notebooks")
    if result.returncode == 0:
        print(result.stdout)
    else:
        print(f"Error executing {script}:")
        print(result.stderr)
        sys.exit(1)

print("\n" + "=" * 80)
print("✓ ALL FRAUD INJECTORS ADDED SUCCESSFULLY")
print("=" * 80)

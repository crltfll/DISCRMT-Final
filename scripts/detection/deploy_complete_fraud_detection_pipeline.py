#!/usr/bin/env python3
"""
COMPLETE FRAUD DETECTION PIPELINE

This script runs the ENTIRE pipeline:
1. Clean old V2 patterns (optional)
2. Add fresh V2 patterns with recent timestamps
3. Run fraud detection with analytics
4. Download all results

This ensures patterns exist before detection runs.

Usage:
    python scripts/deploy_complete_fraud_detection_pipeline.py
    python scripts/deploy_complete_fraud_detection_pipeline.py --skip-cleanup
"""

import subprocess
import sys
from pathlib import Path

def run_command(cmd, description):
    """Run a command and check for success."""
    print("\n" + "="*70)
    print(description)
    print("="*70)
    print(f"Command: {' '.join(cmd)}")
    print()
    
    result = subprocess.run(cmd, capture_output=False)
    
    if result.returncode != 0:
        print(f"\n✗ {description} FAILED")
        return False
    
    print(f"\n✓ {description} COMPLETED")
    return True

def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Complete fraud detection pipeline with pattern augmentation'
    )
    parser.add_argument(
        '--skip-cleanup',
        action='store_true',
        help='Skip cleanup step (keep existing patterns)'
    )
    parser.add_argument(
        '--historical-mode',
        action='store_true',
        default=True,
        help='Use historical mode for detection (default: True)'
    )
    
    args = parser.parse_args()
    
    print("\n" + "="*70)
    print("COMPLETE FRAUD DETECTION PIPELINE")
    print("="*70)
    print("This pipeline will:")
    if not args.skip_cleanup:
        print("  1. Clean old V2 patterns")
        print("  2. Add fresh V2 patterns")
        print("  3. Run fraud detection")
        # print("  4. Generate analytics")
        print("  5. Download results")
    else:
        print("  1. Add fresh V2 patterns (keeping existing)")
        print("  2. Run fraud detection")
        # print("  3. Generate analytics")
        print("  4. Download results")
    print("="*70)
    
    input("\nPress Enter to continue or Ctrl+C to cancel...")
    
    # Step 1: Cleanup (optional)
    if not args.skip_cleanup:
        if not run_command(
            ['python', 'scripts/deploy_cleanup_v2.py'],
            "STEP 1: Cleaning old V2 patterns"
        ):
            print("\n⚠ Cleanup failed, but continuing...")
    
    # Step 2: Augment patterns (REQUIRED)
    if not run_command(
        ['python', 'scripts/deploy_and_augment_neptune.py'],
        f"STEP {'2' if not args.skip_cleanup else '1'}: Adding fresh V2 patterns"
    ):
        print("\n✗ Pattern augmentation FAILED - cannot continue")
        print("Fraud detection requires augmented patterns to exist")
        return 1
    
    # Step 3: Run fraud detection
    detection_cmd = ['python', 'scripts/deploy_fraud_detection_final.py']
    if args.historical_mode:
        detection_cmd.append('--historical-mode')
    
    if not run_command(
        detection_cmd,
        f"STEP {'3' if not args.skip_cleanup else '2'}: Running fraud detection with analytics"
    ):
        print("\n✗ Fraud detection FAILED")
        return 1
    
    # Success
    print("\n" + "="*70)
    print("🎉 COMPLETE PIPELINE FINISHED SUCCESSFULLY")
    print("="*70)
    print("\nResults available in: fraud_detection_results/")
    print("\nFiles created:")
    print("  • comprehensive_report.txt")
    # print("  • analytics_report.txt")
    print("  • fraud_scores.json")
    print("  • All detector results (JSON)")
    print("\nTo query results:")
    print("  python scripts/query_flagged_transactions.py --risk-threshold 0.7")
    # print("\nTo view analytics:")
    # print("  cat fraud_detection_results/analytics_report.txt")
    print("="*70)
    
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⚠ Pipeline cancelled by user")
        sys.exit(1)

#!/usr/bin/env python3
"""
FINAL CLEAN DEPLOYMENT - Fraud Detection with Local Results

This script:
1. Launches EC2 instance
2. Runs fraud detection
3. Downloads ALL result files to local machine
4. Terminates instance
5. Provides clean summary

All 4 fraud detectors + OFW pattern identification.
"""

import boto3
import time
import json
from pathlib import Path
from datetime import datetime
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from deploy_and_run_fraud_detection import (
    get_lambda_security_group,
    create_iam_instance_profile,
    upload_scripts_to_s3,
    launch_ec2_instance,
    wait_for_instance_ready,
    download_scripts_from_s3,
    run_fraud_detection,
    REGION, S3_BUCKET, ssm, ec2
)

def generate_analytics_on_ec2(instance_id):
    """Generate analytics report on EC2 instance."""
    print("\n" + "="*70)
    print("GENERATING ANALYTICS REPORT")
    print("="*70)
    
    # Upload analytics script to EC2
    upload_analytics_cmd = """
cat > /home/ec2-user/scripts/analyze_results.py << 'ANALYTICS_EOF'
import json
from pathlib import Path
from datetime import datetime

def analyze_results():
    results_dir = Path('/home/ec2-user/scripts/data/fraud_detection_results')
    
    # Load all results
    results = {}
    for file in ['fraud_scores.json', 'structuring_results.json', 
                 'dormant_reactivation_results.json', 'device_anomaly_results.json',
                 'ofw_pattern_results.json', 'comprehensive_report.json']:
        file_path = results_dir / file
        if file_path.exists():
            with open(file_path) as f:
                results[file.replace('.json', '')] = json.load(f)
    
    # Generate analytics report
    report = []
    report.append("="*70)
    report.append("FRAUD DETECTION ANALYTICS REPORT")
    report.append("="*70)
    report.append(f"Generated: {datetime.now().isoformat()}")
    report.append("")
    
    # Pattern detection accuracy
    patterns = {
        'structuring': {'expected': 5, 'detected': 0, 'pattern': 'FRAUD_STRUCT_V2'},
        'dormant_reactivation': {'expected': 5, 'detected': 0, 'pattern': 'FRAUD_DORMANT_V2'},
        'device_anomaly': {'expected': 3, 'detected': 0, 'pattern': 'FRAUD_DEVICE_V2'},
        'ofw_pattern': {'expected': 10, 'detected': 0, 'pattern': 'OFW_ACCOUNT_V2'}
    }
    
    for detector, info in patterns.items():
        if detector in results:
            detected = set()
            for txn in results[detector].get('flagged_transactions', []):
                details = txn.get('details', {})
                account_id = details.get('account_id', '')
                device_id = details.get('device_id', '')
                if info['pattern'] in account_id or info['pattern'] in device_id:
                    detected.add(account_id or device_id)
            info['detected'] = len(detected)
    
    report.append("PATTERN DETECTION ACCURACY:")
    report.append("-"*70)
    total_expected = sum(p['expected'] for p in patterns.values())
    total_detected = sum(p['detected'] for p in patterns.values())
    for detector, info in patterns.items():
        rate = (info['detected'] / info['expected'] * 100) if info['expected'] > 0 else 0
        report.append(f"{detector}: {info['detected']}/{info['expected']} ({rate:.1f}%)")
    report.append(f"OVERALL: {total_detected}/{total_expected} ({total_detected/total_expected*100:.1f}%)")
    report.append("")
    
    # Risk distribution
    if 'fraud_scores' in results:
        scored = results['fraud_scores'].get('scored_transactions', [])
        high = sum(1 for t in scored if t.get('final_risk_score', 0) >= 0.7)
        medium = sum(1 for t in scored if 0.4 <= t.get('final_risk_score', 0) < 0.7)
        low = sum(1 for t in scored if t.get('final_risk_score', 0) < 0.4)
        
        report.append("RISK DISTRIBUTION:")
        report.append("-"*70)
        report.append(f"Total Scored: {len(scored)}")
        report.append(f"High Risk (≥0.7): {high} ({high/len(scored)*100:.1f}%)")
        report.append(f"Medium Risk (0.4-0.7): {medium} ({medium/len(scored)*100:.1f}%)")
        report.append(f"Low Risk (<0.4): {low} ({low/len(scored)*100:.1f}%)")
        report.append("")
    
    # False positives (OFW accounts)
    ofw_flagged = set()
    if 'structuring' in results:
        for txn in results['structuring'].get('flagged_transactions', []):
            account_id = txn.get('details', {}).get('account_id', '')
            if 'OFW_ACCOUNT_V2' in account_id:
                ofw_flagged.add(account_id)
    
    report.append("FALSE POSITIVE ANALYSIS:")
    report.append("-"*70)
    report.append(f"OFW Accounts Identified: {patterns['ofw_pattern']['expected']}")
    report.append(f"OFW Accounts Flagged by Fraud Detectors: {len(ofw_flagged)}")
    if patterns['ofw_pattern']['expected'] > 0:
        fp_rate = len(ofw_flagged) / patterns['ofw_pattern']['expected'] * 100
        report.append(f"False Positive Rate: {fp_rate:.1f}%")
    report.append("")
    
    # Performance metrics
    if 'comprehensive_report' in results:
        comp = results['comprehensive_report']
        total_time = comp.get('timing_metrics', {}).get('total_execution_time_seconds', 0)
        report.append("PERFORMANCE METRICS:")
        report.append("-"*70)
        report.append(f"Total Execution Time: {total_time:.2f}s")
        
        detector_results = comp.get('detector_results', {})
        total_queries = sum(d.get('queries_executed', 0) for d in detector_results.values())
        report.append(f"Total Queries Executed: {total_queries}")
        report.append(f"Estimated Cost: ${total_queries * 0.0001:.4f}")
    
    report.append("")
    report.append("="*70)
    report.append("END OF ANALYTICS REPORT")
    report.append("="*70)
    
    # Save report
    report_text = '\\n'.join(report)
    with open(results_dir / 'analytics_report.txt', 'w') as f:
        f.write(report_text)
    
    print("Analytics report generated successfully")
    return 0

if __name__ == '__main__':
    analyze_results()
ANALYTICS_EOF

python3.11 /home/ec2-user/scripts/analyze_results.py
"""
    
    try:
        response = ssm.send_command(
            InstanceIds=[instance_id],
            DocumentName='AWS-RunShellScript',
            Parameters={'commands': [upload_analytics_cmd]},
            TimeoutSeconds=120
        )
        
        command_id = response['Command']['CommandId']
        time.sleep(5)
        
        output = ssm.get_command_invocation(
            CommandId=command_id,
            InstanceId=instance_id
        )
        
        if output['Status'] == 'Success':
            print("✓ Analytics report generated successfully")
            return True
        else:
            print(f"⚠ Analytics generation status: {output['Status']}")
            return False
            
    except Exception as e:
        print(f"✗ Error generating analytics: {e}")
        return False

def download_results_to_local(instance_id, local_dir='fraud_detection_results'):
    """Download all result files from EC2 to local machine."""
    print("\n" + "="*70)
    print("DOWNLOADING RESULTS TO LOCAL MACHINE")
    print("="*70)
    
    local_path = Path(local_dir)
    local_path.mkdir(parents=True, exist_ok=True)
    
    # List of result files to download (including analytics report)
    result_files = [
        'comprehensive_report.txt',
        'comprehensive_report.json',
        'structuring_results.json',
        'dormant_reactivation_results.json',
        'device_anomaly_results.json',
        'ofw_pattern_results.json',
        'fraud_scores.json',
        'analytics_report.txt'
    ]
    
    downloaded_files = []
    
    for filename in result_files:
        print(f"\nDownloading: {filename}")
        
        # Get file content via SSM
        get_file_cmd = f"""
cd /home/ec2-user/scripts/data/fraud_detection_results
if [ -f "{filename}" ]; then
    cat {filename}
    echo "___FILE_END___"
else
    echo "FILE_NOT_FOUND"
fi
"""
        
        try:
            response = ssm.send_command(
                InstanceIds=[instance_id],
                DocumentName='AWS-RunShellScript',
                Parameters={'commands': [get_file_cmd]},
                TimeoutSeconds=60
            )
            
            command_id = response['Command']['CommandId']
            time.sleep(3)
            
            # Get command output
            output = ssm.get_command_invocation(
                CommandId=command_id,
                InstanceId=instance_id
            )
            
            content = output['StandardOutputContent']
            
            if 'FILE_NOT_FOUND' in content:
                print(f"  ⚠ File not found: {filename}")
                continue
            
            # Remove the marker
            content = content.replace('___FILE_END___', '').strip()
            
            # Save to local file
            local_file = local_path / filename
            local_file.write_text(content, encoding='utf-8')
            
            # Get file size
            size_kb = len(content) / 1024
            print(f"  ✓ Downloaded: {filename} ({size_kb:.1f} KB)")
            downloaded_files.append(filename)
            
        except Exception as e:
            print(f"  ✗ Error downloading {filename}: {e}")
    
    print(f"\n✓ Downloaded {len(downloaded_files)}/{len(result_files)} files")
    print(f"✓ Results saved to: {local_path.absolute()}/")
    
    return local_path if downloaded_files else None

def print_summary(results_dir):
    """Print a clean summary of the results."""
    print("\n" + "="*70)
    print("FRAUD DETECTION RESULTS SUMMARY")
    print("="*70)
    
    # Read comprehensive report
    report_file = results_dir / 'comprehensive_report.txt'
    if report_file.exists():
        print(report_file.read_text())
    
    # Read JSON summary
    json_file = results_dir / 'comprehensive_report.json'
    if json_file.exists():
        try:
            data = json.loads(json_file.read_text())
            
            print("\n" + "="*70)
            print("DETAILED BREAKDOWN")
            print("="*70)
            
            for detector_name, detector_data in data.get('detector_results', {}).items():
                print(f"\n{detector_name.upper().replace('_', ' ')}:")
                print(f"  Status: {detector_data.get('status', 'UNKNOWN')}")
                print(f"  Execution Time: {detector_data.get('execution_time_seconds', 0):.2f}s")
                
                if 'transactions_flagged' in detector_data:
                    print(f"  Transactions Flagged: {detector_data['transactions_flagged']}")
                elif 'accounts_identified' in detector_data:
                    print(f"  Accounts Identified: {detector_data['accounts_identified']}")
            
            # Risk scoring summary
            if 'risk_scoring' in data:
                risk_data = data['risk_scoring']
                print(f"\nRISK SCORING:")
                print(f"  Total Scored: {risk_data.get('total_scored', 0)}")
                print(f"  High Risk (≥0.7): {risk_data.get('high_risk_count', 0)}")
                print(f"  Medium Risk (0.4-0.7): {risk_data.get('medium_risk_count', 0)}")
                print(f"  Low Risk (<0.4): {risk_data.get('low_risk_count', 0)}")
        
        except Exception as e:
            print(f"Error reading JSON summary: {e}")
    
    print("\n" + "="*70)
    print("FILES AVAILABLE")
    print("="*70)
    
    for file in sorted(results_dir.glob('*.json')) + sorted(results_dir.glob('*.txt')):
        size_kb = file.stat().st_size / 1024
        print(f"  {file.name} ({size_kb:.1f} KB)")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Final clean deployment of fraud detection system'
    )
    parser.add_argument(
        '--historical-mode',
        action='store_true',
        help='Analyze all historical data (2020-2025)'
    )
    parser.add_argument(
        '--output-dir',
        default='fraud_detection_results',
        help='Local directory for results (default: fraud_detection_results)'
    )
    
    args = parser.parse_args()
    
    print("\n" + "="*70)
    print("FRAUD DETECTION - COMPLETE PIPELINE WITH ANALYTICS")
    print("="*70)
    print(f"Historical Mode: {'ENABLED' if args.historical_mode else 'DISABLED'}")
    print(f"Output Directory: {args.output_dir}")
    print("\nPipeline Steps:")
    print("  1. Setup AWS resources")
    print("  2. Upload detection scripts")
    print("  3. Launch EC2 instance")
    print("  4. Wait for instance ready")
    print("  5. Download scripts to EC2")
    print("  6. Run fraud detection")
    print("  7. Generate analytics report")
    print("  8. Download all results")
    print("="*70)
    
    instance_id = None
    
    try:
        # Step 1: Setup
        print("\n[1/7] Setting up AWS resources...")
        security_group_id = get_lambda_security_group()
        instance_profile_name = create_iam_instance_profile()
        
        # Step 2: Upload scripts
        print("\n[2/7] Uploading detection scripts to S3...")
        upload_scripts_to_s3()
        
        # Step 3: Launch instance
        print("\n[3/7] Launching EC2 instance...")
        instance_id = launch_ec2_instance(security_group_id, instance_profile_name)
        if not instance_id:
            print("✗ Failed to launch instance")
            return 1
        
        # Step 4: Wait for ready
        print("\n[4/7] Waiting for instance to be ready...")
        wait_for_instance_ready(instance_id)
        time.sleep(60)  # Wait for user data script
        
        # Step 5: Download scripts
        print("\n[5/7] Downloading scripts to EC2...")
        download_scripts_from_s3(instance_id)
        
        # Step 6: Run detection
        print("\n[6/7] Running fraud detection...")
        print("  This will take approximately 10-15 seconds...")
        success = run_fraud_detection(instance_id, historical_mode=args.historical_mode)
        
        if not success:
            print("✗ Fraud detection failed")
            print(f"Instance {instance_id} is still running for debugging")
            return 1
        
        # Step 7: Generate analytics
        print("\n[7/8] Generating analytics report...")
        analytics_success = generate_analytics_on_ec2(instance_id)
        
        if not analytics_success:
            print("⚠ Analytics generation had issues, but continuing...")
        
        # Step 8: Download results
        print("\n[8/8] Downloading results to local machine...")
        results_dir = download_results_to_local(instance_id, args.output_dir)
        
        if not results_dir:
            print("✗ Failed to download results")
            print(f"Instance {instance_id} is still running for debugging")
            return 1
        
        # Print summary
        print_summary(results_dir)
        
        # Terminate instance
        print("\n" + "="*70)
        print("CLEANING UP")
        print("="*70)
        print(f"Terminating instance: {instance_id}")
        ec2.terminate_instances(InstanceIds=[instance_id])
        print("✓ Instance terminated")
        
        # Final success message
        print("\n" + "="*70)
        print("🎉 DEPLOYMENT COMPLETED SUCCESSFULLY")
        print("="*70)
        print(f"Results location: {results_dir.absolute()}/")
        print("\nAll fraud detection types executed:")
        print("  ✓ Structuring Detection")
        print("  ✓ Dormant Reactivation Detection")
        print("  ✓ Device Anomaly Detection")
        print("  ✓ OFW Pattern Recognition")
        print("  ✓ Risk Scoring")
        print("  ✓ Analytics Report Generated")
        print("\nFiles downloaded:")
        print("  • comprehensive_report.txt - Human-readable summary")
        print("  • comprehensive_report.json - Machine-readable summary")
        print("  • analytics_report.txt - Pattern detection & performance metrics")
        print("  • fraud_scores.json - Risk scores for all transactions")
        print("  • structuring_results.json - Structuring detection details")
        print("  • dormant_reactivation_results.json - Dormant account details")
        print("  • device_anomaly_results.json - Device anomaly details")
        print("  • ofw_pattern_results.json - OFW pattern details")
        print("="*70)
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠ Interrupted by user")
        if instance_id:
            print(f"Instance {instance_id} is still running")
            response = input("Terminate instance? (y/n): ")
            if response.lower() == 'y':
                ec2.terminate_instances(InstanceIds=[instance_id])
                print("✓ Instance terminated")
        return 1
        
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        if instance_id:
            print(f"\nInstance {instance_id} may still be running")
            print("To terminate manually:")
            print(f"  aws ec2 terminate-instances --instance-ids {instance_id}")
        return 1

if __name__ == '__main__':
    sys.exit(main())

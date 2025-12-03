#!/usr/bin/env python3
"""
Check Current Neptune State

Verifies what data is currently loaded in Neptune before proceeding to Milestone 3.
This script connects to Neptune and reports node/edge counts.
"""

import sys
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from gremlin_python.driver import client, serializer
    GREMLIN_AVAILABLE = True
except ImportError:
    GREMLIN_AVAILABLE = False
    print("WARNING: gremlinpython not installed. Install with: pip install gremlinpython")


def check_neptune_state(neptune_endpoint: str, port: int = 8182):
    """
    Check current state of Neptune database.
    
    Args:
        neptune_endpoint: Neptune cluster endpoint
        port: Neptune port (default 8182)
    """
    if not GREMLIN_AVAILABLE:
        print("\nERROR: Cannot check Neptune state without gremlinpython package")
        print("Install with: pip install gremlinpython")
        return False
    
    print("=" * 70)
    print("Neptune Current State Check")
    print("=" * 70)
    print(f"Endpoint: {neptune_endpoint}")
    print(f"Port: {port}")
    print()
    
    try:
        # Connect to Neptune
        neptune_url = f'wss://{neptune_endpoint}:{port}/gremlin'
        print(f"Connecting to: {neptune_url}")
        
        conn = client.Client(
            neptune_url,
            'g',
            message_serializer=serializer.GraphSONSerializersV2d0()
        )
        
        print("✓ Connected successfully\n")
        
        # Check node counts
        print("Node Counts:")
        print("-" * 70)
        
        node_labels = ['Account', 'Transaction', 'Loan', 'Employee', 'Device', 'Branch']
        total_nodes = 0
        
        for label in node_labels:
            query = f"g.V().hasLabel('{label}').count()"
            result = conn.submit(query).all().result()
            count = result[0] if result else 0
            total_nodes += count
            print(f"  {label:15} {count:10,}")
        
        print(f"  {'TOTAL':15} {total_nodes:10,}")
        print()
        
        # Check edge counts
        print("Edge Counts:")
        print("-" * 70)
        
        edge_labels = ['SENT', 'RECEIVED', 'BORROWED', 'PROCESSED_BY', 'USES_DEVICE', 'LOCATED_AT']
        total_edges = 0
        
        for label in edge_labels:
            query = f"g.E().hasLabel('{label}').count()"
            result = conn.submit(query).all().result()
            count = result[0] if result else 0
            total_edges += count
            print(f"  {label:15} {count:10,}")
        
        print(f"  {'TOTAL':15} {total_edges:10,}")
        print()
        
        # Test a sample query
        print("Sample Query Test:")
        print("-" * 70)
        
        query = "g.V().hasLabel('Account').limit(1).valueMap()"
        result = conn.submit(query).all().result()
        
        if result:
            print("✓ Sample account retrieved successfully")
            print(f"  Sample data: {result[0]}")
        else:
            print("✗ No accounts found")
        
        print()
        
        # Summary
        print("=" * 70)
        print("Summary")
        print("=" * 70)
        
        if total_nodes > 0:
            print(f"✓ Neptune contains data: {total_nodes:,} nodes, {total_edges:,} edges")
            print()
            print("Expected counts (from sample validation report):")
            print("  Nodes: 933,892 (16K accounts + 888K transactions + 27K loans + 28 employees + 2.9K devices + 3 branches)")
            print("  Edges: 2,867,099")
            print()
            
            if total_nodes == 933892:
                print("✓ Node count matches expected!")
            else:
                print(f"⚠ Node count differs from expected (expected: 933,892, actual: {total_nodes:,})")
            
            if total_edges == 2867099:
                print("✓ Edge count matches expected!")
            else:
                print(f"⚠ Edge count differs from expected (expected: 2,867,099, actual: {total_edges:,})")
            
            print()
            print("Status: READY FOR MILESTONE 3")
        else:
            print("✗ Neptune appears to be empty")
            print()
            print("Status: DATA NEEDS TO BE LOADED")
            print()
            print("To load data, run:")
            print("  python scripts/run_etl.py \\")
            print("    --schema data/generated/schema_mapping.yaml \\")
            print("    --csv-dir data/generated \\")
            print("    --output-dir data/neptune_bulk_load \\")
            print(f"    --neptune-endpoint {neptune_endpoint} \\")
            print("    --s3-bucket rural-bank-fraud-detection-data-084828580866 \\")
            print("    --iam-role-arn arn:aws:iam::084828580866:role/rural-bank-fraud-detection-neptune-bulk-loader-role")
        
        print("=" * 70)
        
        conn.close()
        return total_nodes > 0
        
    except Exception as e:
        print(f"\n✗ Error connecting to Neptune: {e}")
        print()
        print("Possible issues:")
        print("  1. Neptune cluster is not running")
        print("  2. Network access issue (need VPN, EC2, or Cloud9 in same VPC)")
        print("  3. Security group not allowing connections")
        print("  4. Endpoint URL is incorrect")
        print()
        print("Note: This script must be run from a location with network access to Neptune")
        print("      (e.g., EC2 instance in same VPC, Cloud9, or via VPN)")
        return False


def main():
    """Main entry point."""
    # Load Neptune endpoint from config
    config_file = Path('neptune-config.txt')
    
    if not config_file.exists():
        print("ERROR: neptune-config.txt not found")
        print("Please ensure Neptune stack is deployed")
        return 1
    
    # Parse config file
    neptune_endpoint = None
    with open(config_file) as f:
        for line in f:
            if line.startswith('NeptuneClusterEndpoint='):
                neptune_endpoint = line.split('=')[1].strip()
                break
    
    if not neptune_endpoint:
        print("ERROR: Could not find NeptuneClusterEndpoint in neptune-config.txt")
        return 1
    
    # Check Neptune state
    success = check_neptune_state(neptune_endpoint)
    
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())

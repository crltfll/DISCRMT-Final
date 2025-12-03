"""
Entity Mapper Module

Transforms CSV files into Neptune-compatible node and edge formats using schema mapping configuration.
Handles optional fields gracefully and generates bulk load format files.

Requirements: 1.2, 1.4, 2.1, 2.2, 2.3, 2.4
"""

import pandas as pd
import yaml
import os
import logging
from typing import Dict, List, Tuple, Any, Optional
from datetime import datetime
import csv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class EntityMapper:
    """
    Maps CSV data to Neptune property graph format.
    
    Responsibilities:
    - Read CSV files using Pandas
    - Apply schema mapping from configuration
    - Transform rows into Neptune node property dictionaries
    - Handle optional fields gracefully (use None for missing values)
    - Generate edge relationship tuples (source_id, edge_label, target_id, properties)
    """
    
    def __init__(self, schema_config_path: str, csv_dir: str, output_dir: str):
        """
        Initialize EntityMapper.
        
        Args:
            schema_config_path: Path to schema_mapping.yaml
            csv_dir: Directory containing source CSV files
            output_dir: Directory for Neptune bulk load format files
        """
        self.schema_config_path = schema_config_path
        self.csv_dir = csv_dir
        self.output_dir = output_dir
        
        # Load schema configuration
        with open(schema_config_path, 'r', encoding='utf-8') as f:
            self.schema = yaml.safe_load(f)
        
        # Storage for mapped data
        self.nodes: Dict[str, List[Dict[str, Any]]] = {}
        self.edges: List[Dict[str, Any]] = []
        
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        logger.info(f"EntityMapper initialized with schema version {self.schema.get('version', 'unknown')}")
    
    def read_csv_with_encoding(self, file_path: str) -> pd.DataFrame:
        """
        Read CSV file with automatic encoding detection.
        
        Args:
            file_path: Path to CSV file
            
        Returns:
            DataFrame with CSV data
        """
        supported_encodings = self.schema.get('validation_rules', {}).get('encoding', {}).get(
            'supported_encodings', ['utf-8', 'utf-16', 'windows-1252']
        )
        
        for encoding in supported_encodings:
            try:
                df = pd.read_csv(file_path, encoding=encoding)
                logger.info(f"Successfully read {file_path} with {encoding} encoding")
                return df
            except (UnicodeDecodeError, UnicodeError):
                continue
        
        # Fallback to default encoding with error handling
        logger.warning(f"Could not decode {file_path} with supported encodings, using utf-8 with error handling")
        return pd.read_csv(file_path, encoding='utf-8', errors='replace')
    
    def parse_datetime(self, value: Any, formats: List[str]) -> Optional[str]:
        """
        Parse datetime value with multiple format support.
        
        Args:
            value: Raw datetime value
            formats: List of datetime format strings to try
            
        Returns:
            ISO 8601 formatted datetime string or None
        """
        if pd.isna(value) or value is None:
            return None
        
        value_str = str(value).strip()
        if not value_str:
            return None
        
        for fmt in formats:
            try:
                dt = datetime.strptime(value_str, fmt)
                return dt.isoformat()
            except ValueError:
                continue
        
        # If no format matches, try pandas datetime parsing
        try:
            dt = pd.to_datetime(value_str)
            return dt.isoformat()
        except:
            logger.warning(f"Could not parse datetime: {value_str}")
            return None
    
    def parse_date(self, value: Any, format_str: str) -> Optional[str]:
        """
        Parse date value.
        
        Args:
            value: Raw date value
            format_str: Date format string
            
        Returns:
            ISO 8601 formatted date string or None
        """
        if pd.isna(value) or value is None:
            return None
        
        value_str = str(value).strip()
        if not value_str:
            return None
        
        try:
            dt = datetime.strptime(value_str, format_str)
            return dt.date().isoformat()
        except ValueError:
            # Try pandas date parsing
            try:
                dt = pd.to_datetime(value_str)
                return dt.date().isoformat()
            except:
                logger.warning(f"Could not parse date: {value_str}")
                return None
    
    def convert_field_value(self, value: Any, field_config: Dict[str, Any]) -> Any:
        """
        Convert field value according to schema configuration.
        
        Args:
            value: Raw field value
            field_config: Field configuration from schema
            
        Returns:
            Converted value or None for missing optional fields
        """
        field_type = field_config.get('type')
        required = field_config.get('required', False)
        default = field_config.get('default')
        
        # Handle missing values
        if pd.isna(value) or value is None or (isinstance(value, str) and value.strip() == ''):
            if required:
                logger.warning(f"Missing required field: {field_config.get('description', 'unknown')}")
                return None
            return default
        
        # Type conversion
        try:
            if field_type == 'string':
                return str(value).strip()
            elif field_type == 'integer':
                return int(value)
            elif field_type == 'float':
                return float(value)
            elif field_type == 'boolean':
                if isinstance(value, bool):
                    return value
                value_str = str(value).strip().lower()
                return value_str in ('true', '1', 'yes', 't')
            elif field_type == 'date':
                format_str = field_config.get('format', '%Y-%m-%d')
                return self.parse_date(value, format_str)
            elif field_type == 'datetime':
                formats = field_config.get('format', ['%Y-%m-%dT%H:%M:%S'])
                if isinstance(formats, str):
                    formats = [formats]
                return self.parse_datetime(value, formats)
            else:
                return value
        except (ValueError, TypeError) as e:
            logger.warning(f"Error converting value {value} to {field_type}: {e}")
            return default if not required else None
    
    def map_entity_to_nodes(self, entity_name: str, entity_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Map entity CSV to Neptune node dictionaries.
        
        Args:
            entity_name: Entity name (e.g., 'accounts')
            entity_config: Entity configuration from schema
            
        Returns:
            List of node dictionaries
        """
        source_file = entity_config['source_file']
        file_path = os.path.join(self.csv_dir, source_file)
        
        if not os.path.exists(file_path):
            logger.warning(f"Source file not found: {file_path}")
            return []
        
        logger.info(f"Mapping entity '{entity_name}' from {source_file}")
        
        # Read CSV
        df = self.read_csv_with_encoding(file_path)
        
        # Get configuration
        node_label = entity_config['node_label']
        primary_key = entity_config['primary_key']
        fields_config = entity_config['fields']
        
        nodes = []
        for idx, row in df.iterrows():
            node = {
                '~id': str(row[primary_key]),
                '~label': node_label
            }
            
            # Map all fields
            for field_name, field_config in fields_config.items():
                if field_name in row:
                    converted_value = self.convert_field_value(row[field_name], field_config)
                    if converted_value is not None:
                        node[field_name] = converted_value
            
            nodes.append(node)
        
        logger.info(f"Mapped {len(nodes)} nodes for entity '{entity_name}'")
        return nodes
    
    def map_all_entities(self):
        """Map all entities from CSV files to Neptune nodes."""
        entities_config = self.schema.get('entities', {})
        
        for entity_name, entity_config in entities_config.items():
            nodes = self.map_entity_to_nodes(entity_name, entity_config)
            if nodes:
                self.nodes[entity_name] = nodes
        
        logger.info(f"Mapped {len(self.nodes)} entity types to nodes")
    
    def generate_edges_from_relationships(self):
        """
        Generate edge tuples from relationship definitions.
        
        Creates edges based on relationship configuration in schema.
        Handles both direct relationships and aggregated relationships (via).
        """
        relationships_config = self.schema.get('relationships', {})
        
        for edge_label, rel_config in relationships_config.items():
            logger.info(f"Generating edges for relationship '{edge_label}'")
            
            from_entity = rel_config['from_entity']
            to_entity = rel_config['to_entity']
            from_field = rel_config['from_field']
            to_field = rel_config['to_field']
            via_entity = rel_config.get('via')
            properties_config = rel_config.get('properties', {})
            
            if via_entity:
                # Aggregated relationship (e.g., USES_DEVICE via transactions)
                self._generate_aggregated_edges(
                    edge_label, from_entity, to_entity, from_field, to_field,
                    via_entity, properties_config
                )
            else:
                # Direct relationship
                self._generate_direct_edges(
                    edge_label, from_entity, to_entity, from_field, to_field,
                    properties_config
                )
        
        logger.info(f"Generated {len(self.edges)} total edges")
    
    def _generate_direct_edges(
        self, edge_label: str, from_entity: str, to_entity: str,
        from_field: str, to_field: str, properties_config: Dict[str, Any]
    ):
        """Generate edges for direct relationships."""
        from_nodes = self.nodes.get(from_entity, [])
        to_nodes = self.nodes.get(to_entity, [])
        
        # Create lookup for to_nodes
        to_nodes_lookup = {node[to_field]: node for node in to_nodes if to_field in node}
        
        edge_count = 0
        for from_node in from_nodes:
            if from_field not in from_node:
                continue
            
            from_id = from_node['~id']
            to_key = from_node[from_field]
            
            # Handle None/missing values for optional fields
            if to_key is None or pd.isna(to_key):
                continue
            
            to_key = str(to_key)
            
            if to_key in to_nodes_lookup:
                to_id = to_nodes_lookup[to_key]['~id']
                
                edge = {
                    '~id': f"{edge_label}_{from_id}_{to_id}_{edge_count}",
                    '~from': from_id,
                    '~to': to_id,
                    '~label': edge_label
                }
                
                # Add edge properties
                for prop_name, prop_config in properties_config.items():
                    source_field = prop_config.get('source', '').split('.')[-1]
                    if source_field in from_node:
                        edge[prop_name] = from_node[source_field]
                
                self.edges.append(edge)
                edge_count += 1
        
        logger.info(f"Generated {edge_count} edges for '{edge_label}'")
    
    def _generate_aggregated_edges(
        self, edge_label: str, from_entity: str, to_entity: str,
        from_field: str, to_field: str, via_entity: str,
        properties_config: Dict[str, Any]
    ):
        """Generate edges for aggregated relationships (via intermediate entity)."""
        via_nodes = self.nodes.get(via_entity, [])
        
        # Group via_nodes by from_field and to_field
        from collections import defaultdict
        edge_groups = defaultdict(lambda: {'timestamps': [], 'count': 0})
        
        for via_node in via_nodes:
            if from_field not in via_node or to_field not in via_node:
                continue
            
            from_val = via_node[from_field]
            to_val = via_node[to_field]
            
            # Skip if either value is missing
            if from_val is None or pd.isna(from_val) or to_val is None or pd.isna(to_val):
                continue
            
            key = (str(from_val), str(to_val))
            edge_groups[key]['count'] += 1
            
            # Collect timestamps for aggregation
            if 'timestamp' in via_node:
                edge_groups[key]['timestamps'].append(via_node['timestamp'])
        
        # Create edges with aggregated properties
        edge_count = 0
        for (from_id, to_id), group_data in edge_groups.items():
            edge = {
                '~id': f"{edge_label}_{from_id}_{to_id}",
                '~from': from_id,
                '~to': to_id,
                '~label': edge_label
            }
            
            # Add aggregated properties
            for prop_name, prop_config in properties_config.items():
                aggregation = prop_config.get('aggregation')
                
                if aggregation == 'count':
                    edge[prop_name] = group_data['count']
                elif aggregation == 'min' and group_data['timestamps']:
                    edge[prop_name] = min(group_data['timestamps'])
                elif aggregation == 'max' and group_data['timestamps']:
                    edge[prop_name] = max(group_data['timestamps'])
            
            self.edges.append(edge)
            edge_count += 1
        
        logger.info(f"Generated {edge_count} aggregated edges for '{edge_label}'")
    
    def get_mapping_summary(self) -> Dict[str, Any]:
        """
        Get summary statistics of mapped data.
        
        Returns:
            Dictionary with node and edge counts
        """
        summary = {
            'nodes_by_type': {entity: len(nodes) for entity, nodes in self.nodes.items()},
            'total_nodes': sum(len(nodes) for nodes in self.nodes.values()),
            'total_edges': len(self.edges),
            'edge_types': {}
        }
        
        # Count edges by type
        from collections import Counter
        edge_labels = [edge['~label'] for edge in self.edges]
        summary['edge_types'] = dict(Counter(edge_labels))
        
        return summary
    
    def escape_csv_value(self, value: Any) -> str:
        """
        Escape value for Neptune CSV format.
        
        Handles special characters, quotes, and None values.
        
        Args:
            value: Value to escape
            
        Returns:
            Escaped string value
        """
        if value is None or pd.isna(value):
            return ''
        
        value_str = str(value)
        
        # If value contains comma, newline, or quote, wrap in quotes and escape internal quotes
        if ',' in value_str or '\n' in value_str or '"' in value_str:
            value_str = value_str.replace('"', '""')
            return f'"{value_str}"'
        
        return value_str
    
    def write_nodes_csv(self, output_file: str = 'nodes.csv'):
        """
        Write nodes to Neptune bulk load CSV format.
        
        Format: ~id, ~label, property1, property2, ...
        
        Args:
            output_file: Output filename (default: nodes.csv)
        """
        output_path = os.path.join(self.output_dir, output_file)
        
        logger.info(f"Writing nodes to {output_path}")
        
        # Collect all unique property names across all nodes
        all_properties = set()
        for nodes_list in self.nodes.values():
            for node in nodes_list:
                all_properties.update(node.keys())
        
        # Remove special Neptune properties
        all_properties.discard('~id')
        all_properties.discard('~label')
        
        # Sort properties for consistent output
        property_names = sorted(all_properties)
        
        # Write CSV
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
            
            # Write header
            header = ['~id', '~label'] + property_names
            writer.writerow(header)
            
            # Write all nodes
            node_count = 0
            for entity_name, nodes_list in self.nodes.items():
                for node in nodes_list:
                    row = [
                        self.escape_csv_value(node.get('~id')),
                        self.escape_csv_value(node.get('~label'))
                    ]
                    
                    # Add property values in order
                    for prop_name in property_names:
                        row.append(self.escape_csv_value(node.get(prop_name)))
                    
                    writer.writerow(row)
                    node_count += 1
        
        logger.info(f"Wrote {node_count} nodes to {output_path}")
        return output_path
    
    def write_edges_csv(self, output_file: str = 'edges.csv'):
        """
        Write edges to Neptune bulk load CSV format.
        
        Format: ~id, ~from, ~to, ~label, property1, property2, ...
        
        Args:
            output_file: Output filename (default: edges.csv)
        """
        output_path = os.path.join(self.output_dir, output_file)
        
        logger.info(f"Writing edges to {output_path}")
        
        if not self.edges:
            logger.warning("No edges to write")
            return None
        
        # Collect all unique property names across all edges
        all_properties = set()
        for edge in self.edges:
            all_properties.update(edge.keys())
        
        # Remove special Neptune properties
        all_properties.discard('~id')
        all_properties.discard('~from')
        all_properties.discard('~to')
        all_properties.discard('~label')
        
        # Sort properties for consistent output
        property_names = sorted(all_properties)
        
        # Write CSV
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
            
            # Write header
            header = ['~id', '~from', '~to', '~label'] + property_names
            writer.writerow(header)
            
            # Write all edges
            for edge in self.edges:
                row = [
                    self.escape_csv_value(edge.get('~id')),
                    self.escape_csv_value(edge.get('~from')),
                    self.escape_csv_value(edge.get('~to')),
                    self.escape_csv_value(edge.get('~label'))
                ]
                
                # Add property values in order
                for prop_name in property_names:
                    row.append(self.escape_csv_value(edge.get(prop_name)))
                
                writer.writerow(row)
        
        logger.info(f"Wrote {len(self.edges)} edges to {output_path}")
        return output_path
    
    def generate_bulk_load_files(self) -> Tuple[str, str]:
        """
        Generate both nodes and edges CSV files for Neptune bulk load.
        
        Returns:
            Tuple of (nodes_file_path, edges_file_path)
        """
        nodes_file = self.write_nodes_csv()
        edges_file = self.write_edges_csv()
        
        logger.info("Neptune bulk load files generated successfully")
        return nodes_file, edges_file


if __name__ == '__main__':
    import argparse
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Map CSV entities to Neptune bulk load format')
    parser.add_argument(
        '--schema',
        default='data/generated/schema_mapping.yaml',
        help='Path to schema mapping YAML file'
    )
    parser.add_argument(
        '--csv-dir',
        default='data/generated',
        help='Directory containing source CSV files'
    )
    parser.add_argument(
        '--output-dir',
        default='data/neptune_bulk_load',
        help='Directory for Neptune bulk load format files'
    )
    
    args = parser.parse_args()
    
    # Initialize mapper
    mapper = EntityMapper(
        schema_config_path=args.schema,
        csv_dir=args.csv_dir,
        output_dir=args.output_dir
    )
    
    # Map entities to nodes
    logger.info("Step 1: Mapping entities to nodes...")
    mapper.map_all_entities()
    
    # Generate edges from relationships
    logger.info("Step 2: Generating edges from relationships...")
    mapper.generate_edges_from_relationships()
    
    # Generate Neptune bulk load files
    logger.info("Step 3: Generating Neptune bulk load CSV files...")
    nodes_file, edges_file = mapper.generate_bulk_load_files()
    
    # Print summary
    summary = mapper.get_mapping_summary()
    print("\n" + "="*60)
    print("Entity Mapping Summary")
    print("="*60)
    print(f"\nTotal Nodes: {summary['total_nodes']:,}")
    print(f"\nNodes by Type:")
    for entity, count in sorted(summary['nodes_by_type'].items()):
        print(f"  {entity:20s}: {count:,}")
    print(f"\nTotal Edges: {summary['total_edges']:,}")
    print(f"\nEdges by Type:")
    for edge_type, count in sorted(summary['edge_types'].items()):
        print(f"  {edge_type:20s}: {count:,}")
    print("\n" + "="*60)
    print("Output Files:")
    print("="*60)
    print(f"  Nodes: {nodes_file}")
    print(f"  Edges: {edges_file}")
    print("="*60)
    print("\nEntity mapping completed successfully!")
    print("Files are ready for Neptune bulk load.")

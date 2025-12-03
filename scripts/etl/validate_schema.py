"""
Schema Validator Module
Validates CSV files against schema_mapping.yaml configuration.

This module implements comprehensive validation for CSV files including:
- File existence and readability checks
- Required field validation
- Data type validation
- Encoding detection and validation
- Missing value detection
- Allowed value validation for categorical fields
"""

import yaml
import pandas as pd
import chardet
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Any, Optional
import json


class SchemaValidator:
    """
    Validates CSV files against schema mapping configuration.
    
    This class performs comprehensive validation of CSV files to ensure they
    meet the requirements defined in schema_mapping.yaml before attempting
    to load them into Neptune graph database.
    """
    
    def __init__(self, schema_path: str, csv_dir: str):
        """
        Initialize SchemaValidator.
        
        Args:
            schema_path: Path to schema_mapping.yaml configuration file
            csv_dir: Directory containing CSV files to validate
        """
        self.schema_path = Path(schema_path)
        self.csv_dir = Path(csv_dir)
        self.schema = None
        self.validation_results = {
            'summary': {
                'total_files': 0,
                'files_validated': 0,
                'files_with_errors': 0,
                'files_with_warnings': 0,
                'validation_timestamp': None
            },
            'files': {},
            'errors': [],
            'warnings': []
        }
    
    def load_schema(self) -> bool:
        """
        Load schema mapping configuration from YAML file.
        
        Returns:
            bool: True if schema loaded successfully, False otherwise
        """
        try:
            if not self.schema_path.exists():
                self.validation_results['errors'].append({
                    'type': 'SCHEMA_NOT_FOUND',
                    'severity': 'CRITICAL',
                    'message': f"Schema mapping file not found: {self.schema_path}",
                    'file': None,
                    'row': None
                })
                return False
            
            with open(self.schema_path, 'r', encoding='utf-8') as f:
                self.schema = yaml.safe_load(f)
            
            # Validate schema structure
            if not self.schema or 'entities' not in self.schema:
                self.validation_results['errors'].append({
                    'type': 'INVALID_SCHEMA',
                    'severity': 'CRITICAL',
                    'message': "Schema mapping file is invalid or missing 'entities' section",
                    'file': None,
                    'row': None
                })
                return False
            
            return True
            
        except Exception as e:
            self.validation_results['errors'].append({
                'type': 'SCHEMA_LOAD_ERROR',
                'severity': 'CRITICAL',
                'message': f"Error loading schema: {str(e)}",
                'file': None,
                'row': None
            })
            return False
    
    def detect_encoding(self, file_path: Path) -> Tuple[Optional[str], float]:
        """
        Detect file encoding using chardet.
        
        Args:
            file_path: Path to CSV file
            
        Returns:
            Tuple of (encoding, confidence)
        """
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read(10000)  # Read first 10KB for detection
                result = chardet.detect(raw_data)
                return result['encoding'], result['confidence']
        except Exception as e:
            return None, 0.0
    
    def validate_encoding(self, file_path: Path, entity_name: str) -> bool:
        """
        Validate file encoding against supported encodings.
        
        Args:
            file_path: Path to CSV file
            entity_name: Name of entity being validated
            
        Returns:
            bool: True if encoding is valid, False otherwise
        """
        supported_encodings = self.schema.get('validation_rules', {}).get('encoding', {}).get(
            'supported_encodings', ['utf-8', 'utf-16', 'windows-1252']
        )
        
        detected_encoding, confidence = self.detect_encoding(file_path)
        
        if detected_encoding is None:
            self.validation_results['errors'].append({
                'type': 'ENCODING_DETECTION_FAILED',
                'severity': 'ERROR',
                'message': f"Could not detect file encoding",
                'file': entity_name,
                'row': None
            })
            return False
        
        # Normalize encoding names for comparison
        detected_normalized = detected_encoding.lower().replace('-', '').replace('_', '')
        supported_normalized = [enc.lower().replace('-', '').replace('_', '') for enc in supported_encodings]
        
        # ASCII is a subset of UTF-8, so it's always acceptable
        if detected_normalized == 'ascii':
            detected_normalized = 'utf8'
        
        if detected_normalized not in supported_normalized:
            self.validation_results['warnings'].append({
                'type': 'UNSUPPORTED_ENCODING',
                'severity': 'WARNING',
                'message': f"File encoding '{detected_encoding}' (confidence: {confidence:.2f}) may not be supported. Supported: {', '.join(supported_encodings)}",
                'file': entity_name,
                'row': None
            })
        
        return True
    
    def validate_file_exists(self, entity_name: str, entity_config: Dict) -> Tuple[bool, Optional[Path]]:
        """
        Check if CSV file exists and is readable.
        
        Args:
            entity_name: Name of entity
            entity_config: Entity configuration from schema
            
        Returns:
            Tuple of (exists, file_path)
        """
        source_file = entity_config.get('source_file')
        if not source_file:
            self.validation_results['errors'].append({
                'type': 'MISSING_SOURCE_FILE',
                'severity': 'ERROR',
                'message': f"No source_file specified in schema for entity '{entity_name}'",
                'file': entity_name,
                'row': None
            })
            return False, None
        
        file_path = self.csv_dir / source_file
        
        if not file_path.exists():
            self.validation_results['errors'].append({
                'type': 'FILE_NOT_FOUND',
                'severity': 'ERROR',
                'message': f"CSV file not found: {file_path}",
                'file': entity_name,
                'row': None
            })
            return False, None
        
        if not file_path.is_file():
            self.validation_results['errors'].append({
                'type': 'NOT_A_FILE',
                'severity': 'ERROR',
                'message': f"Path exists but is not a file: {file_path}",
                'file': entity_name,
                'row': None
            })
            return False, None
        
        # Check if file is readable
        try:
            with open(file_path, 'r') as f:
                f.read(1)
        except Exception as e:
            self.validation_results['errors'].append({
                'type': 'FILE_NOT_READABLE',
                'severity': 'ERROR',
                'message': f"File exists but cannot be read: {str(e)}",
                'file': entity_name,
                'row': None
            })
            return False, None
        
        return True, file_path
    
    def load_csv_file(self, file_path: Path, entity_name: str) -> Optional[pd.DataFrame]:
        """
        Load CSV file with encoding detection.
        
        Args:
            file_path: Path to CSV file
            entity_name: Name of entity
            
        Returns:
            DataFrame or None if loading fails
        """
        detected_encoding, confidence = self.detect_encoding(file_path)
        
        # Try detected encoding first
        encodings_to_try = [detected_encoding] if detected_encoding else []
        encodings_to_try.extend(['utf-8', 'utf-16', 'windows-1252', 'latin-1'])
        
        for encoding in encodings_to_try:
            try:
                df = pd.read_csv(file_path, encoding=encoding)
                return df
            except Exception:
                continue
        
        self.validation_results['errors'].append({
            'type': 'CSV_LOAD_ERROR',
            'severity': 'ERROR',
            'message': f"Could not load CSV file with any supported encoding",
            'file': entity_name,
            'row': None
        })
        return None
    
    def validate_required_fields(self, df: pd.DataFrame, entity_name: str, entity_config: Dict) -> bool:
        """
        Validate that all required fields are present in CSV.
        
        Args:
            df: DataFrame containing CSV data
            entity_name: Name of entity
            entity_config: Entity configuration from schema
            
        Returns:
            bool: True if all required fields present, False otherwise
        """
        fields_config = entity_config.get('fields', {})
        required_fields = [
            field_name for field_name, field_config in fields_config.items()
            if field_config.get('required', False)
        ]
        
        missing_fields = [field for field in required_fields if field not in df.columns]
        
        if missing_fields:
            for field in missing_fields:
                self.validation_results['errors'].append({
                    'type': 'MISSING_REQUIRED_FIELD',
                    'severity': 'ERROR',
                    'message': f"Required field '{field}' not found in CSV",
                    'file': entity_name,
                    'row': None,
                    'field': field
                })
            return False
        
        return True
    
    def validate_data_types(self, df: pd.DataFrame, entity_name: str, entity_config: Dict) -> bool:
        """
        Validate data types of fields match expected types.
        
        Args:
            df: DataFrame containing CSV data
            entity_name: Name of entity
            entity_config: Entity configuration from schema
            
        Returns:
            bool: True if validation passes, False otherwise
        """
        fields_config = entity_config.get('fields', {})
        has_errors = False
        
        for field_name, field_config in fields_config.items():
            if field_name not in df.columns:
                continue  # Skip missing optional fields
            
            expected_type = field_config.get('type')
            if not expected_type:
                continue
            
            # Get non-null values for validation
            non_null_values = df[field_name].dropna()
            if len(non_null_values) == 0:
                continue  # All values are null, will be caught by missing value check
            
            # Validate based on expected type
            if expected_type == 'string':
                # Strings are generally flexible, just check they can be converted
                try:
                    non_null_values.astype(str)
                except Exception as e:
                    self.validation_results['errors'].append({
                        'type': 'INVALID_DATA_TYPE',
                        'severity': 'ERROR',
                        'message': f"Field '{field_name}' contains values that cannot be converted to string: {str(e)}",
                        'file': entity_name,
                        'row': None,
                        'field': field_name
                    })
                    has_errors = True
            
            elif expected_type == 'integer':
                # Check if values can be converted to integer
                try:
                    pd.to_numeric(non_null_values, errors='raise', downcast='integer')
                except Exception:
                    invalid_count = sum(pd.to_numeric(df[field_name], errors='coerce').isna() & df[field_name].notna())
                    self.validation_results['errors'].append({
                        'type': 'INVALID_DATA_TYPE',
                        'severity': 'ERROR',
                        'message': f"Field '{field_name}' expected type 'integer' but found {invalid_count} invalid values",
                        'file': entity_name,
                        'row': None,
                        'field': field_name
                    })
                    has_errors = True
            
            elif expected_type == 'float':
                # Check if values can be converted to float
                try:
                    pd.to_numeric(non_null_values, errors='raise')
                except Exception:
                    invalid_count = sum(pd.to_numeric(df[field_name], errors='coerce').isna() & df[field_name].notna())
                    self.validation_results['errors'].append({
                        'type': 'INVALID_DATA_TYPE',
                        'severity': 'ERROR',
                        'message': f"Field '{field_name}' expected type 'float' but found {invalid_count} invalid values",
                        'file': entity_name,
                        'row': None,
                        'field': field_name
                    })
                    has_errors = True
            
            elif expected_type in ['date', 'datetime']:
                # Check if values can be parsed as dates
                date_formats = field_config.get('format', ['%Y-%m-%d'])
                if isinstance(date_formats, str):
                    date_formats = [date_formats]
                
                parsed_successfully = False
                for date_format in date_formats:
                    try:
                        pd.to_datetime(non_null_values, format=date_format, errors='raise')
                        parsed_successfully = True
                        break
                    except Exception:
                        continue
                
                if not parsed_successfully:
                    # Try pandas automatic parsing as fallback
                    try:
                        pd.to_datetime(non_null_values, errors='raise')
                        parsed_successfully = True
                    except Exception:
                        pass
                
                if not parsed_successfully:
                    invalid_count = sum(pd.to_datetime(df[field_name], errors='coerce').isna() & df[field_name].notna())
                    self.validation_results['errors'].append({
                        'type': 'INVALID_DATA_TYPE',
                        'severity': 'ERROR',
                        'message': f"Field '{field_name}' expected type '{expected_type}' but found {invalid_count} invalid date values",
                        'file': entity_name,
                        'row': None,
                        'field': field_name
                    })
                    has_errors = True
            
            elif expected_type == 'boolean':
                # Check if values are boolean-like
                valid_boolean_values = {True, False, 'true', 'false', 'True', 'False', 'TRUE', 'FALSE', 1, 0, '1', '0', 'yes', 'no', 'Yes', 'No'}
                invalid_values = [v for v in non_null_values if v not in valid_boolean_values]
                if invalid_values:
                    self.validation_results['errors'].append({
                        'type': 'INVALID_DATA_TYPE',
                        'severity': 'ERROR',
                        'message': f"Field '{field_name}' expected type 'boolean' but found {len(invalid_values)} invalid values",
                        'file': entity_name,
                        'row': None,
                        'field': field_name
                    })
                    has_errors = True
        
        return not has_errors
    
    def validate_allowed_values(self, df: pd.DataFrame, entity_name: str, entity_config: Dict) -> bool:
        """
        Validate categorical fields against allowed values.
        
        Args:
            df: DataFrame containing CSV data
            entity_name: Name of entity
            entity_config: Entity configuration from schema
            
        Returns:
            bool: True if validation passes, False otherwise
        """
        fields_config = entity_config.get('fields', {})
        has_errors = False
        
        for field_name, field_config in fields_config.items():
            if field_name not in df.columns:
                continue
            
            allowed_values = field_config.get('allowed_values')
            if not allowed_values:
                continue
            
            # Get unique values in the field (excluding nulls)
            unique_values = df[field_name].dropna().unique()
            invalid_values = [v for v in unique_values if v not in allowed_values]
            
            if invalid_values:
                self.validation_results['errors'].append({
                    'type': 'INVALID_ALLOWED_VALUE',
                    'severity': 'ERROR',
                    'message': f"Field '{field_name}' contains invalid values: {invalid_values}. Allowed: {allowed_values}",
                    'file': entity_name,
                    'row': None,
                    'field': field_name
                })
                has_errors = True
        
        return not has_errors
    
    def validate_missing_values(self, df: pd.DataFrame, entity_name: str, entity_config: Dict) -> bool:
        """
        Validate missing values in required fields.
        
        Args:
            df: DataFrame containing CSV data
            entity_name: Name of entity
            entity_config: Entity configuration from schema
            
        Returns:
            bool: True if validation passes, False otherwise
        """
        fields_config = entity_config.get('fields', {})
        validation_rules = self.schema.get('validation_rules', {})
        allowed_missing_rates = validation_rules.get('missing_values', {}).get('allowed_missing_rate', {})
        
        has_errors = False
        total_rows = len(df)
        
        for field_name, field_config in fields_config.items():
            if field_name not in df.columns:
                continue
            
            is_required = field_config.get('required', False)
            missing_count = df[field_name].isna().sum()
            missing_rate = missing_count / total_rows if total_rows > 0 else 0
            
            if is_required and missing_count > 0:
                self.validation_results['errors'].append({
                    'type': 'MISSING_REQUIRED_VALUES',
                    'severity': 'ERROR',
                    'message': f"Required field '{field_name}' has {missing_count} missing values ({missing_rate:.2%})",
                    'file': entity_name,
                    'row': None,
                    'field': field_name,
                    'missing_count': int(missing_count),
                    'missing_rate': float(missing_rate)
                })
                has_errors = True
            elif not is_required and missing_count > 0:
                # Check if missing rate exceeds allowed threshold
                allowed_rate = allowed_missing_rates.get(field_name, 1.0)  # Default to 100% for optional fields
                
                if missing_rate > allowed_rate:
                    self.validation_results['warnings'].append({
                        'type': 'EXCESSIVE_MISSING_VALUES',
                        'severity': 'WARNING',
                        'message': f"Optional field '{field_name}' has {missing_count} missing values ({missing_rate:.2%}), exceeds allowed rate of {allowed_rate:.2%}",
                        'file': entity_name,
                        'row': None,
                        'field': field_name,
                        'missing_count': int(missing_count),
                        'missing_rate': float(missing_rate)
                    })
                else:
                    # Just log info about missing optional values
                    self.validation_results['warnings'].append({
                        'type': 'MISSING_OPTIONAL_VALUES',
                        'severity': 'INFO',
                        'message': f"Optional field '{field_name}' has {missing_count} missing values ({missing_rate:.2%})",
                        'file': entity_name,
                        'row': None,
                        'field': field_name,
                        'missing_count': int(missing_count),
                        'missing_rate': float(missing_rate)
                    })
        
        return not has_errors
    
    def validate_entity(self, entity_name: str, entity_config: Dict) -> bool:
        """
        Validate a single entity's CSV file.
        
        Args:
            entity_name: Name of entity
            entity_config: Entity configuration from schema
            
        Returns:
            bool: True if validation passes, False otherwise
        """
        print(f"\nValidating entity: {entity_name}")
        
        # Initialize file results
        self.validation_results['files'][entity_name] = {
            'status': 'PENDING',
            'row_count': 0,
            'column_count': 0,
            'errors': 0,
            'warnings': 0
        }
        
        # Check file exists and is readable
        exists, file_path = self.validate_file_exists(entity_name, entity_config)
        if not exists:
            self.validation_results['files'][entity_name]['status'] = 'FAILED'
            return False
        
        # Validate encoding
        self.validate_encoding(file_path, entity_name)
        
        # Load CSV file
        df = self.load_csv_file(file_path, entity_name)
        if df is None:
            self.validation_results['files'][entity_name]['status'] = 'FAILED'
            return False
        
        # Update file stats
        self.validation_results['files'][entity_name]['row_count'] = len(df)
        self.validation_results['files'][entity_name]['column_count'] = len(df.columns)
        
        print(f"  Loaded {len(df)} rows, {len(df.columns)} columns")
        
        # Run validations
        validations_passed = True
        
        # Validate required fields
        if not self.validate_required_fields(df, entity_name, entity_config):
            validations_passed = False
        
        # Validate data types
        if not self.validate_data_types(df, entity_name, entity_config):
            validations_passed = False
        
        # Validate allowed values
        if not self.validate_allowed_values(df, entity_name, entity_config):
            validations_passed = False
        
        # Validate missing values
        if not self.validate_missing_values(df, entity_name, entity_config):
            validations_passed = False
        
        # Count errors and warnings for this file
        file_errors = sum(1 for e in self.validation_results['errors'] if e.get('file') == entity_name)
        file_warnings = sum(1 for w in self.validation_results['warnings'] if w.get('file') == entity_name and w.get('severity') in ['WARNING', 'INFO'])
        
        self.validation_results['files'][entity_name]['errors'] = file_errors
        self.validation_results['files'][entity_name]['warnings'] = file_warnings
        self.validation_results['files'][entity_name]['status'] = 'PASSED' if validations_passed else 'FAILED'
        
        print(f"  Status: {self.validation_results['files'][entity_name]['status']}")
        print(f"  Errors: {file_errors}, Warnings: {file_warnings}")
        
        return validations_passed
    
    def validate_all(self) -> bool:
        """
        Validate all entities defined in schema.
        
        Returns:
            bool: True if all validations pass, False otherwise
        """
        print("=" * 70)
        print("SCHEMA VALIDATION")
        print("=" * 70)
        
        # Load schema
        if not self.load_schema():
            print("\nERROR Failed to load schema mapping configuration")
            return False
        
        print(f"\nSchema loaded: {self.schema.get('version', 'unknown')}")
        print(f"CSV directory: {self.csv_dir}")
        
        # Validate each entity
        entities = self.schema.get('entities', {})
        self.validation_results['summary']['total_files'] = len(entities)
        
        all_passed = True
        for entity_name, entity_config in entities.items():
            if not self.validate_entity(entity_name, entity_config):
                all_passed = False
                self.validation_results['summary']['files_with_errors'] += 1
            else:
                self.validation_results['summary']['files_validated'] += 1
                
                # Check if file has warnings
                file_warnings = self.validation_results['files'][entity_name]['warnings']
                if file_warnings > 0:
                    self.validation_results['summary']['files_with_warnings'] += 1
        
        # Update summary
        self.validation_results['summary']['validation_timestamp'] = datetime.now().isoformat()
        
        return all_passed
    
    def get_results(self) -> Dict:
        """
        Get validation results.
        
        Returns:
            Dictionary containing validation results
        """
        return self.validation_results
    
    def print_summary(self):
        """Print validation summary to console."""
        print("\n" + "=" * 70)
        print("VALIDATION SUMMARY")
        print("=" * 70)
        
        summary = self.validation_results['summary']
        print(f"\nTotal files: {summary['total_files']}")
        print(f"Files validated: {summary['files_validated']}")
        print(f"Files with errors: {summary['files_with_errors']}")
        print(f"Files with warnings: {summary['files_with_warnings']}")
        
        print(f"\nTotal errors: {len(self.validation_results['errors'])}")
        print(f"Total warnings: {len(self.validation_results['warnings'])}")
        
        # Print file-by-file status
        print("\nFile Status:")
        for entity_name, file_info in self.validation_results['files'].items():
            status_symbol = "OK" if file_info['status'] == 'PASSED' else "ERROR"
            print(f"  {status_symbol} {entity_name}: {file_info['status']} "
                  f"({file_info['row_count']} rows, "
                  f"{file_info['errors']} errors, "
                  f"{file_info['warnings']} warnings)")
        
        # Print errors
        if self.validation_results['errors']:
            print("\n" + "=" * 70)
            print("ERRORS")
            print("=" * 70)
            for i, error in enumerate(self.validation_results['errors'][:20], 1):  # Limit to first 20
                print(f"\n{i}. [{error['type']}] {error['message']}")
                if error.get('file'):
                    print(f"   File: {error['file']}")
                if error.get('field'):
                    print(f"   Field: {error['field']}")
            
            if len(self.validation_results['errors']) > 20:
                print(f"\n... and {len(self.validation_results['errors']) - 20} more errors")
        
        # Print warnings (limit to first 10)
        warnings_to_show = [w for w in self.validation_results['warnings'] if w.get('severity') == 'WARNING']
        if warnings_to_show:
            print("\n" + "=" * 70)
            print("WARNINGS")
            print("=" * 70)
            for i, warning in enumerate(warnings_to_show[:10], 1):
                print(f"\n{i}. [{warning['type']}] {warning['message']}")
                if warning.get('file'):
                    print(f"   File: {warning['file']}")
                if warning.get('field'):
                    print(f"   Field: {warning['field']}")
            
            if len(warnings_to_show) > 10:
                print(f"\n... and {len(warnings_to_show) - 10} more warnings")


if __name__ == "__main__":
    import sys
    
    # Default paths
    schema_path = "../data/generated/schema_mapping.yaml"
    csv_dir = "../data/generated"
    
    # Allow command-line arguments
    if len(sys.argv) > 1:
        schema_path = sys.argv[1]
    if len(sys.argv) > 2:
        csv_dir = sys.argv[2]
    
    # Create validator and run validation
    validator = SchemaValidator(schema_path, csv_dir)
    success = validator.validate_all()
    
    # Print summary
    validator.print_summary()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)

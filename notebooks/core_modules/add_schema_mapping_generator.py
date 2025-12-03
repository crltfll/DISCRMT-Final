# Schema Mapping Configuration Generator
# This script generates a YAML configuration file that defines how CSV columns map to graph properties

import yaml
from pathlib import Path

# Configuration
OUTPUT_DIR = Path('../data/generated')

print("=" * 70)
print("SCHEMA MAPPING CONFIGURATION GENERATOR")
print("=" * 70)
print("\nThis script generates schema_mapping.yaml that defines:")
print("  - CSV column to graph property mappings")
print("  - Field types (string, integer, float, datetime, boolean)")
print("  - Required/optional flags")
print("  - Default values for missing fields")
print("\n" + "=" * 70)


class SchemaMappingGenerator:
    """Generate schema mapping configuration for CSV to graph conversion."""
    
    def __init__(self, output_dir):
        """
        Initialize SchemaMappingGenerator.
        
        Args:
            output_dir: Path to directory for output file
        """
        self.output_dir = Path(output_dir)
    
    def generate_schema_mapping(self):
        """
        Generate complete schema mapping configuration.
        
        Returns:
            dict: Schema mapping configuration
        """
        schema_mapping = {
            'version': '1.0',
            'description': 'Schema mapping configuration for Southern Cebu Rural Bank fraud detection data',
            'generated_by': 'schema_mapping_generator.py',
            
            'entities': {
                'accounts': {
                    'source_file': 'accounts.csv',
                    'node_label': 'Account',
                    'primary_key': 'account_id',
                    'fields': {
                        'account_id': {
                            'type': 'string',
                            'required': True,
                            'description': 'Unique account identifier'
                        },
                        'member_id': {
                            'type': 'string',
                            'required': True,
                            'description': 'Member identifier'
                        },
                        'account_type': {
                            'type': 'string',
                            'required': True,
                            'allowed_values': ['SAVINGS', 'TIME_DEPOSIT', 'DEMAND'],
                            'description': 'Type of account'
                        },
                        'branch_code': {
                            'type': 'string',
                            'required': True,
                            'description': 'Branch where account was opened'
                        },
                        'opening_date': {
                            'type': 'date',
                            'required': True,
                            'format': '%Y-%m-%d',
                            'description': 'Date account was opened'
                        },
                        'balance': {
                            'type': 'float',
                            'required': True,
                            'description': 'Current account balance in PHP'
                        }
                    }
                },
                
                'transactions': {
                    'source_file': 'transactions.csv',
                    'node_label': 'Transaction',
                    'primary_key': 'txn_id',
                    'fields': {
                        'txn_id': {
                            'type': 'string',
                            'required': True,
                            'description': 'Unique transaction identifier'
                        },
                        'account_id': {
                            'type': 'string',
                            'required': True,
                            'description': 'Account associated with transaction'
                        },
                        'type': {
                            'type': 'string',
                            'required': True,
                            'allowed_values': ['DEPOSIT', 'WITHDRAWAL', 'TRANSFER'],
                            'description': 'Type of transaction'
                        },
                        'amount': {
                            'type': 'float',
                            'required': True,
                            'description': 'Transaction amount in PHP'
                        },
                        'timestamp': {
                            'type': 'datetime',
                            'required': True,
                            'format': ['%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S.%f', '%Y-%m-%dT%H:%M:%S%z', '%Y-%m-%dT%H:%M:%SZ'],
                            'description': 'Transaction timestamp (supports multiple ISO 8601 formats)'
                        },
                        'device_id': {
                            'type': 'string',
                            'required': False,
                            'default': None,
                            'description': 'Device used for transaction (optional)'
                        },
                        'ip_address': {
                            'type': 'string',
                            'required': False,
                            'default': None,
                            'description': 'IP address of transaction origin (optional)'
                        },
                        'branch_code': {
                            'type': 'string',
                            'required': False,
                            'default': None,
                            'description': 'Branch where transaction occurred (optional)'
                        },
                        'employee_id': {
                            'type': 'string',
                            'required': False,
                            'default': None,
                            'description': 'Employee who processed transaction (optional)'
                        },
                        'is_fraud': {
                            'type': 'boolean',
                            'required': False,
                            'default': False,
                            'description': 'Ground truth fraud label (for validation)'
                        },
                        'fraud_type': {
                            'type': 'string',
                            'required': False,
                            'default': None,
                            'description': 'Type of fraud pattern or edge case (for validation)'
                        }
                    }
                },
                
                'loans': {
                    'source_file': 'loans.csv',
                    'node_label': 'Loan',
                    'primary_key': 'loan_id',
                    'fields': {
                        'loan_id': {
                            'type': 'string',
                            'required': True,
                            'description': 'Unique loan identifier'
                        },
                        'account_id': {
                            'type': 'string',
                            'required': True,
                            'description': 'Account associated with loan'
                        },
                        'sector': {
                            'type': 'string',
                            'required': True,
                            'allowed_values': ['AGRICULTURE', 'RETAIL', 'MANUFACTURING', 'CONSUMER'],
                            'description': 'Loan sector'
                        },
                        'amount': {
                            'type': 'float',
                            'required': True,
                            'description': 'Loan amount in PHP'
                        },
                        'interest_rate': {
                            'type': 'float',
                            'required': True,
                            'description': 'Annual interest rate (percentage)'
                        },
                        'term_months': {
                            'type': 'integer',
                            'required': True,
                            'description': 'Loan term in months'
                        },
                        'disbursement_date': {
                            'type': 'date',
                            'required': True,
                            'format': '%Y-%m-%d',
                            'description': 'Date loan was disbursed'
                        },
                        'status': {
                            'type': 'string',
                            'required': True,
                            'allowed_values': ['ACTIVE', 'PAID', 'DEFAULTED'],
                            'description': 'Current loan status'
                        }
                    }
                },
                
                'employees': {
                    'source_file': 'employees.csv',
                    'node_label': 'Employee',
                    'primary_key': 'emp_id',
                    'fields': {
                        'emp_id': {
                            'type': 'string',
                            'required': True,
                            'description': 'Unique employee identifier'
                        },
                        'name': {
                            'type': 'string',
                            'required': True,
                            'encoding': ['utf-8', 'utf-16', 'windows-1252'],
                            'description': 'Employee full name (may contain accented characters)'
                        },
                        'role': {
                            'type': 'string',
                            'required': True,
                            'allowed_values': ['TELLER', 'LOAN_OFFICER', 'BRANCH_MANAGER', 'SECURITY'],
                            'description': 'Employee job role'
                        },
                        'branch_code': {
                            'type': 'string',
                            'required': True,
                            'description': 'Branch where employee works'
                        },
                        'hire_date': {
                            'type': 'date',
                            'required': True,
                            'format': '%Y-%m-%d',
                            'description': 'Date employee was hired'
                        }
                    }
                },
                
                'devices': {
                    'source_file': 'devices.csv',
                    'node_label': 'Device',
                    'primary_key': 'device_id',
                    'fields': {
                        'device_id': {
                            'type': 'string',
                            'required': True,
                            'description': 'Unique device identifier'
                        },
                        'device_type': {
                            'type': 'string',
                            'required': True,
                            'allowed_values': ['MOBILE_ANDROID', 'MOBILE_IOS', 'DESKTOP'],
                            'description': 'Type of device'
                        },
                        'first_seen': {
                            'type': 'date',
                            'required': True,
                            'format': '%Y-%m-%d',
                            'description': 'First time device was used'
                        },
                        'last_seen': {
                            'type': 'date',
                            'required': True,
                            'format': '%Y-%m-%d',
                            'description': 'Last time device was used'
                        }
                    }
                },
                
                'branches': {
                    'source_file': 'branches.csv',
                    'node_label': 'Branch',
                    'primary_key': 'branch_code',
                    'fields': {
                        'branch_code': {
                            'type': 'string',
                            'required': True,
                            'description': 'Unique branch identifier'
                        },
                        'name': {
                            'type': 'string',
                            'required': True,
                            'description': 'Branch name'
                        },
                        'location': {
                            'type': 'string',
                            'required': True,
                            'description': 'Branch location'
                        },
                        'latitude': {
                            'type': 'float',
                            'required': True,
                            'description': 'Geographic latitude'
                        },
                        'longitude': {
                            'type': 'float',
                            'required': True,
                            'description': 'Geographic longitude'
                        }
                    }
                },
                
                'events': {
                    'source_file': 'events.csv',
                    'node_label': 'Event',
                    'primary_key': 'event_id',
                    'fields': {
                        'event_id': {
                            'type': 'string',
                            'required': True,
                            'description': 'Unique event identifier'
                        },
                        'event_name': {
                            'type': 'string',
                            'required': True,
                            'description': 'Event name'
                        },
                        'start_date': {
                            'type': 'date',
                            'required': True,
                            'format': '%Y-%m-%d',
                            'description': 'Event start date'
                        },
                        'end_date': {
                            'type': 'date',
                            'required': True,
                            'format': '%Y-%m-%d',
                            'description': 'Event end date'
                        },
                        'impact_type': {
                            'type': 'string',
                            'required': True,
                            'description': 'Type of impact on transactions'
                        },
                        'multiplier': {
                            'type': 'float',
                            'required': True,
                            'description': 'Impact multiplier on transaction volume'
                        }
                    }
                }
            },
            
            'relationships': {
                'SENT': {
                    'description': 'Account sent transaction',
                    'from_entity': 'accounts',
                    'to_entity': 'transactions',
                    'from_field': 'account_id',
                    'to_field': 'account_id',
                    'properties': {
                        'timestamp': {
                            'source': 'transactions.timestamp',
                            'type': 'datetime'
                        }
                    }
                },
                
                'RECEIVED': {
                    'description': 'Transaction received by account',
                    'from_entity': 'transactions',
                    'to_entity': 'accounts',
                    'from_field': 'account_id',
                    'to_field': 'account_id',
                    'properties': {
                        'timestamp': {
                            'source': 'transactions.timestamp',
                            'type': 'datetime'
                        }
                    }
                },
                
                'USES_DEVICE': {
                    'description': 'Account uses device',
                    'from_entity': 'accounts',
                    'to_entity': 'devices',
                    'from_field': 'account_id',
                    'to_field': 'device_id',
                    'via': 'transactions',
                    'properties': {
                        'first_used': {
                            'aggregation': 'min',
                            'source': 'transactions.timestamp',
                            'type': 'datetime'
                        },
                        'last_used': {
                            'aggregation': 'max',
                            'source': 'transactions.timestamp',
                            'type': 'datetime'
                        },
                        'frequency': {
                            'aggregation': 'count',
                            'source': 'transactions.txn_id',
                            'type': 'integer'
                        }
                    }
                },
                
                'PROCESSED_BY': {
                    'description': 'Transaction processed by employee',
                    'from_entity': 'transactions',
                    'to_entity': 'employees',
                    'from_field': 'employee_id',
                    'to_field': 'emp_id',
                    'properties': {
                        'timestamp': {
                            'source': 'transactions.timestamp',
                            'type': 'datetime'
                        }
                    }
                },
                
                'EMPLOYED_AT': {
                    'description': 'Employee works at branch',
                    'from_entity': 'employees',
                    'to_entity': 'branches',
                    'from_field': 'branch_code',
                    'to_field': 'branch_code',
                    'properties': {
                        'start_date': {
                            'source': 'employees.hire_date',
                            'type': 'date'
                        }
                    }
                },
                
                'LOCATED_AT': {
                    'description': 'Account located at branch',
                    'from_entity': 'accounts',
                    'to_entity': 'branches',
                    'from_field': 'branch_code',
                    'to_field': 'branch_code',
                    'properties': {
                        'opening_date': {
                            'source': 'accounts.opening_date',
                            'type': 'date'
                        }
                    }
                },
                
                'HAS_LOAN': {
                    'description': 'Account has loan',
                    'from_entity': 'accounts',
                    'to_entity': 'loans',
                    'from_field': 'account_id',
                    'to_field': 'account_id',
                    'properties': {
                        'disbursement_date': {
                            'source': 'loans.disbursement_date',
                            'type': 'date'
                        }
                    }
                }
            },
            
            'validation_rules': {
                'encoding': {
                    'supported_encodings': ['utf-8', 'utf-16', 'windows-1252', 'ascii'],
                    'default_encoding': 'utf-8'
                },
                'missing_values': {
                    'allowed_missing_rate': {
                        'device_id': 0.85,  # Allow up to 85% missing (18% digital adoption rate)
                        'ip_address': 1.0,  # Allow 100% missing (not currently populated)
                        'branch_code': 0.05,  # Allow up to 5% missing
                        'employee_id': 0.05
                    }
                },
                'date_formats': {
                    'supported_formats': [
                        '%Y-%m-%d',
                        '%Y-%m-%dT%H:%M:%S',
                        '%Y-%m-%d %H:%M:%S',
                        '%Y-%m-%dT%H:%M:%S.%f',
                        '%Y-%m-%dT%H:%M:%S%z',
                        '%Y-%m-%dT%H:%M:%SZ'
                    ]
                }
            }
        }
        
        return schema_mapping
    
    def save_schema_mapping(self, schema_mapping):
        """
        Save schema mapping to YAML file.
        
        Args:
            schema_mapping: Schema mapping configuration dictionary
        """
        output_path = self.output_dir / 'schema_mapping.yaml'
        
        with open(output_path, 'w', encoding='utf-8') as f:
            yaml.dump(schema_mapping, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
        
        print(f"\n✓ Saved schema mapping to {output_path}")
        print(f"  Version: {schema_mapping['version']}")
        print(f"  Entities: {len(schema_mapping['entities'])}")
        print(f"  Relationships: {len(schema_mapping['relationships'])}")
    
    def display_summary(self, schema_mapping):
        """
        Display summary of schema mapping.
        
        Args:
            schema_mapping: Schema mapping configuration dictionary
        """
        print("\n" + "=" * 70)
        print("SCHEMA MAPPING SUMMARY")
        print("=" * 70)
        
        print(f"\nEntities ({len(schema_mapping['entities'])}):")
        for entity_name, entity_config in schema_mapping['entities'].items():
            num_fields = len(entity_config['fields'])
            required_fields = sum(1 for f in entity_config['fields'].values() if f.get('required', False))
            print(f"  - {entity_name}: {num_fields} fields ({required_fields} required)")
        
        print(f"\nRelationships ({len(schema_mapping['relationships'])}):")
        for rel_name, rel_config in schema_mapping['relationships'].items():
            from_entity = rel_config['from_entity']
            to_entity = rel_config['to_entity']
            print(f"  - {rel_name}: {from_entity} → {to_entity}")
        
        print(f"\nValidation Rules:")
        print(f"  - Supported encodings: {', '.join(schema_mapping['validation_rules']['encoding']['supported_encodings'])}")
        print(f"  - Supported date formats: {len(schema_mapping['validation_rules']['date_formats']['supported_formats'])}")
        print(f"  - Missing value tolerances defined for optional fields")


# Main execution
if __name__ == "__main__":
    generator = SchemaMappingGenerator(OUTPUT_DIR)
    
    print("\nGenerating schema mapping configuration...")
    schema_mapping = generator.generate_schema_mapping()
    
    generator.save_schema_mapping(schema_mapping)
    generator.display_summary(schema_mapping)
    
    print("\n" + "=" * 70)
    print("✅ SCHEMA MAPPING CONFIGURATION GENERATED SUCCESSFULLY")
    print("=" * 70)
    print("\nThe schema_mapping.yaml file defines:")
    print("  ✓ CSV column to graph property mappings")
    print("  ✓ Field types (string, integer, float, datetime, boolean)")
    print("  ✓ Required/optional flags")
    print("  ✓ Default values for missing fields")
    print("  ✓ Allowed values for categorical fields")
    print("  ✓ Relationship definitions between entities")
    print("  ✓ Validation rules for data quality")
    print("\nThis configuration will be used by the ETL module in Milestone 2")
    print("to convert CSV files into Neptune graph database.")
    print("=" * 70)

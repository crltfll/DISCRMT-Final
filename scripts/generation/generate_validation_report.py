"""
Validation Report Generator
Generates detailed validation reports in JSON and human-readable text formats.

This module extends the SchemaValidator to produce comprehensive reports
that can be used for debugging and documentation purposes.
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict
from validate_schema import SchemaValidator


class ValidationReportGenerator:
    """
    Generates validation reports in multiple formats.
    
    This class takes validation results from SchemaValidator and produces
    detailed reports in JSON and human-readable text formats.
    """
    
    def __init__(self, validator: SchemaValidator, output_dir: str = "../data/generated"):
        """
        Initialize ValidationReportGenerator.
        
        Args:
            validator: SchemaValidator instance with validation results
            output_dir: Directory to save report files
        """
        self.validator = validator
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_json_report(self, output_path: str = None) -> str:
        """
        Generate validation report in JSON format.
        
        Args:
            output_path: Optional custom output path
            
        Returns:
            Path to generated JSON report
        """
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.output_dir / f"validation_report_{timestamp}.json"
        else:
            output_path = Path(output_path)
        
        results = self.validator.get_results()
        
        # Convert to JSON-serializable format
        json_results = self._make_json_serializable(results)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(json_results, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ JSON report saved to: {output_path}")
        return str(output_path)
    
    def generate_text_report(self, output_path: str = None) -> str:
        """
        Generate validation report in human-readable text format.
        
        Args:
            output_path: Optional custom output path
            
        Returns:
            Path to generated text report
        """
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.output_dir / f"validation_report_{timestamp}.txt"
        else:
            output_path = Path(output_path)
        
        results = self.validator.get_results()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            self._write_text_report(f, results)
        
        print(f"✓ Text report saved to: {output_path}")
        return str(output_path)
    
    def _make_json_serializable(self, obj):
        """
        Convert objects to JSON-serializable format.
        
        Args:
            obj: Object to convert
            
        Returns:
            JSON-serializable version of object
        """
        if isinstance(obj, dict):
            return {k: self._make_json_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._make_json_serializable(item) for item in obj]
        elif isinstance(obj, (int, float, str, bool, type(None))):
            return obj
        else:
            return str(obj)
    
    def _write_text_report(self, f, results: Dict):
        """
        Write validation report in text format.
        
        Args:
            f: File handle to write to
            results: Validation results dictionary
        """
        # Header
        f.write("=" * 80 + "\n")
        f.write("CSV SCHEMA VALIDATION REPORT\n")
        f.write("=" * 80 + "\n\n")
        
        # Metadata
        summary = results.get('summary', {})
        f.write(f"Validation Timestamp: {summary.get('validation_timestamp', 'N/A')}\n")
        f.write(f"Schema Version: {self.validator.schema.get('version', 'unknown')}\n")
        f.write(f"CSV Directory: {self.validator.csv_dir}\n")
        f.write(f"Schema File: {self.validator.schema_path}\n\n")
        
        # Summary Statistics
        f.write("=" * 80 + "\n")
        f.write("SUMMARY STATISTICS\n")
        f.write("=" * 80 + "\n\n")
        
        f.write(f"Total Files:           {summary.get('total_files', 0)}\n")
        f.write(f"Files Validated:       {summary.get('files_validated', 0)}\n")
        f.write(f"Files with Errors:     {summary.get('files_with_errors', 0)}\n")
        f.write(f"Files with Warnings:   {summary.get('files_with_warnings', 0)}\n\n")
        
        f.write(f"Total Errors:          {len(results.get('errors', []))}\n")
        f.write(f"Total Warnings:        {len([w for w in results.get('warnings', []) if w.get('severity') == 'WARNING'])}\n")
        f.write(f"Total Info Messages:   {len([w for w in results.get('warnings', []) if w.get('severity') == 'INFO'])}\n\n")
        
        # Overall Status
        overall_status = "PASSED" if summary.get('files_with_errors', 0) == 0 else "FAILED"
        status_symbol = "✓" if overall_status == "PASSED" else "✗"
        f.write(f"Overall Status: {status_symbol} {overall_status}\n\n")
        
        # File-by-File Results
        f.write("=" * 80 + "\n")
        f.write("FILE VALIDATION RESULTS\n")
        f.write("=" * 80 + "\n\n")
        
        files = results.get('files', {})
        for entity_name, file_info in files.items():
            status = file_info.get('status', 'UNKNOWN')
            status_symbol = "✓" if status == 'PASSED' else "✗"
            
            f.write(f"{status_symbol} {entity_name}\n")
            f.write(f"  Status:       {status}\n")
            f.write(f"  Rows:         {file_info.get('row_count', 0):,}\n")
            f.write(f"  Columns:      {file_info.get('column_count', 0)}\n")
            f.write(f"  Errors:       {file_info.get('errors', 0)}\n")
            f.write(f"  Warnings:     {file_info.get('warnings', 0)}\n")
            f.write("\n")
        
        # Detailed Errors
        errors = results.get('errors', [])
        if errors:
            f.write("=" * 80 + "\n")
            f.write("DETAILED ERRORS\n")
            f.write("=" * 80 + "\n\n")
            
            # Group errors by file
            errors_by_file = {}
            for error in errors:
                file_name = error.get('file', 'GENERAL')
                if file_name not in errors_by_file:
                    errors_by_file[file_name] = []
                errors_by_file[file_name].append(error)
            
            for file_name, file_errors in errors_by_file.items():
                f.write(f"File: {file_name}\n")
                f.write("-" * 80 + "\n\n")
                
                for i, error in enumerate(file_errors, 1):
                    f.write(f"{i}. [{error.get('type', 'UNKNOWN')}] {error.get('severity', 'ERROR')}\n")
                    f.write(f"   Message: {error.get('message', 'No message')}\n")
                    
                    if error.get('field'):
                        f.write(f"   Field: {error.get('field')}\n")
                    
                    if error.get('row') is not None:
                        f.write(f"   Row: {error.get('row')}\n")
                    
                    if error.get('missing_count') is not None:
                        f.write(f"   Missing Count: {error.get('missing_count')}\n")
                        f.write(f"   Missing Rate: {error.get('missing_rate', 0):.2%}\n")
                    
                    f.write("\n")
                
                f.write("\n")
        
        # Detailed Warnings
        warnings = [w for w in results.get('warnings', []) if w.get('severity') == 'WARNING']
        if warnings:
            f.write("=" * 80 + "\n")
            f.write("DETAILED WARNINGS\n")
            f.write("=" * 80 + "\n\n")
            
            # Group warnings by file
            warnings_by_file = {}
            for warning in warnings:
                file_name = warning.get('file', 'GENERAL')
                if file_name not in warnings_by_file:
                    warnings_by_file[file_name] = []
                warnings_by_file[file_name].append(warning)
            
            for file_name, file_warnings in warnings_by_file.items():
                f.write(f"File: {file_name}\n")
                f.write("-" * 80 + "\n\n")
                
                for i, warning in enumerate(file_warnings, 1):
                    f.write(f"{i}. [{warning.get('type', 'UNKNOWN')}]\n")
                    f.write(f"   Message: {warning.get('message', 'No message')}\n")
                    
                    if warning.get('field'):
                        f.write(f"   Field: {warning.get('field')}\n")
                    
                    if warning.get('missing_count') is not None:
                        f.write(f"   Missing Count: {warning.get('missing_count')}\n")
                        f.write(f"   Missing Rate: {warning.get('missing_rate', 0):.2%}\n")
                    
                    f.write("\n")
                
                f.write("\n")
        
        # Info Messages
        info_messages = [w for w in results.get('warnings', []) if w.get('severity') == 'INFO']
        if info_messages:
            f.write("=" * 80 + "\n")
            f.write("INFORMATIONAL MESSAGES\n")
            f.write("=" * 80 + "\n\n")
            
            for i, info in enumerate(info_messages, 1):
                f.write(f"{i}. [{info.get('type', 'UNKNOWN')}] {info.get('file', 'N/A')}\n")
                f.write(f"   {info.get('message', 'No message')}\n")
                
                if info.get('field'):
                    f.write(f"   Field: {info.get('field')}\n")
                
                if info.get('missing_count') is not None:
                    f.write(f"   Missing Count: {info.get('missing_count')}\n")
                    f.write(f"   Missing Rate: {info.get('missing_rate', 0):.2%}\n")
                
                f.write("\n")
        
        # Recommendations
        f.write("=" * 80 + "\n")
        f.write("RECOMMENDATIONS\n")
        f.write("=" * 80 + "\n\n")
        
        if summary.get('files_with_errors', 0) > 0:
            f.write("⚠ CRITICAL ISSUES FOUND\n\n")
            f.write("The following actions are recommended:\n\n")
            
            # Analyze errors and provide recommendations
            error_types = {}
            for error in errors:
                error_type = error.get('type', 'UNKNOWN')
                error_types[error_type] = error_types.get(error_type, 0) + 1
            
            if 'FILE_NOT_FOUND' in error_types:
                f.write("1. Missing CSV Files:\n")
                f.write("   - Ensure all required CSV files are present in the data directory\n")
                f.write("   - Check file names match schema configuration\n\n")
            
            if 'MISSING_REQUIRED_FIELD' in error_types:
                f.write("2. Missing Required Fields:\n")
                f.write("   - Add missing columns to CSV files\n")
                f.write("   - Verify column names match schema exactly (case-sensitive)\n\n")
            
            if 'INVALID_DATA_TYPE' in error_types:
                f.write("3. Invalid Data Types:\n")
                f.write("   - Review data type mismatches in error details\n")
                f.write("   - Correct data format in source CSV files\n")
                f.write("   - Ensure dates follow expected format patterns\n\n")
            
            if 'MISSING_REQUIRED_VALUES' in error_types:
                f.write("4. Missing Required Values:\n")
                f.write("   - Fill in missing values for required fields\n")
                f.write("   - Consider data imputation strategies if appropriate\n\n")
            
            if 'INVALID_ALLOWED_VALUE' in error_types:
                f.write("5. Invalid Categorical Values:\n")
                f.write("   - Review allowed values in schema configuration\n")
                f.write("   - Correct invalid values in CSV files\n")
                f.write("   - Ensure consistent value formatting (case, spacing)\n\n")
            
            f.write("After addressing these issues, re-run validation before proceeding to ETL.\n\n")
        
        else:
            f.write("✓ All validations passed successfully!\n\n")
            f.write("The CSV files are ready for ETL processing and loading into Neptune.\n\n")
            
            if warnings:
                f.write("Note: There are warnings that should be reviewed, but they do not\n")
                f.write("prevent ETL processing. Consider addressing warnings for optimal\n")
                f.write("data quality.\n\n")
        
        # Footer
        f.write("=" * 80 + "\n")
        f.write("END OF REPORT\n")
        f.write("=" * 80 + "\n")
    
    def generate_all_reports(self) -> Dict[str, str]:
        """
        Generate both JSON and text reports.
        
        Returns:
            Dictionary with paths to generated reports
        """
        json_path = self.generate_json_report()
        text_path = self.generate_text_report()
        
        return {
            'json': json_path,
            'text': text_path
        }


def main():
    """Main function to run validation and generate reports."""
    import sys
    
    # Default paths
    schema_path = "../data/generated/schema_mapping.yaml"
    csv_dir = "../data/generated"
    output_dir = "../data/generated"
    
    # Allow command-line arguments
    if len(sys.argv) > 1:
        schema_path = sys.argv[1]
    if len(sys.argv) > 2:
        csv_dir = sys.argv[2]
    if len(sys.argv) > 3:
        output_dir = sys.argv[3]
    
    print("=" * 70)
    print("CSV SCHEMA VALIDATION WITH REPORT GENERATION")
    print("=" * 70)
    print(f"\nSchema: {schema_path}")
    print(f"CSV Directory: {csv_dir}")
    print(f"Output Directory: {output_dir}")
    
    # Create validator and run validation
    validator = SchemaValidator(schema_path, csv_dir)
    success = validator.validate_all()
    
    # Print console summary
    validator.print_summary()
    
    # Generate reports
    print("\n" + "=" * 70)
    print("GENERATING VALIDATION REPORTS")
    print("=" * 70)
    
    report_generator = ValidationReportGenerator(validator, output_dir)
    report_paths = report_generator.generate_all_reports()
    
    print("\n" + "=" * 70)
    print("VALIDATION COMPLETE")
    print("=" * 70)
    print(f"\nOverall Status: {'✓ PASSED' if success else '✗ FAILED'}")
    print(f"\nReports generated:")
    print(f"  - JSON: {report_paths['json']}")
    print(f"  - Text: {report_paths['text']}")
    print("\n" + "=" * 70)
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

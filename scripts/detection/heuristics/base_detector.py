#!/usr/bin/env python3
"""
Base Fraud Detector Class

Provides Neptune connection management and common utilities for fraud detection rules.
All specific fraud detection rules inherit from this base class.

Requirements: 3.1, 7.2
"""

import json
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import yaml

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('fraud_detector')


class NeptuneConnectionHelper:
    """
    Helper class for managing Neptune Gremlin connections.
    
    Provides connection pooling, retry logic, and error handling
    for Neptune graph database operations.
    """
    
    def __init__(
        self,
        neptune_endpoint: str,
        port: int = 8182,
        max_retries: int = 3,
        timeout_seconds: int = 30
    ):
        """
        Initialize Neptune connection helper.
        
        Args:
            neptune_endpoint: Neptune cluster endpoint
            port: Neptune port (default: 8182)
            max_retries: Maximum connection retry attempts
            timeout_seconds: Query timeout in seconds
        """
        self.neptune_endpoint = neptune_endpoint
        self.port = port
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds
        self.client = None
        self._connected = False
        
        logger.info(f"Neptune connection helper initialized for {neptune_endpoint}:{port}")
    
    def connect(self) -> bool:
        """
        Establish connection to Neptune using Gremlin client.
        
        Returns:
            True if connection successful, False otherwise
        """
        if self._connected and self.client:
            logger.debug("Already connected to Neptune")
            return True
        
        try:
            from gremlin_python.driver import client, serializer
            
            # Build Neptune WebSocket URL
            neptune_url = f'wss://{self.neptune_endpoint}:{self.port}/gremlin'
            
            logger.info(f"Connecting to Neptune: {neptune_url}")
            
            # Create Gremlin client with serializer
            self.client = client.Client(
                neptune_url,
                'g',
                message_serializer=serializer.GraphSONSerializersV2d0()
            )
            
            # Test connection with simple query
            result = self.execute_query('g.V().limit(1).count()')
            
            if result is not None:
                logger.info("✓ Neptune connection established successfully")
                self._connected = True
                return True
            else:
                logger.error("Connection test query failed")
                return False
                
        except ImportError:
            logger.error("gremlinpython package not installed")
            logger.error("Install with: pip install gremlinpython")
            return False
            
        except Exception as e:
            logger.error(f"Failed to connect to Neptune: {e}")
            logger.error("Ensure Neptune is accessible from your network")
            return False
    
    def execute_query(
        self,
        query: str,
        bindings: Optional[Dict[str, Any]] = None
    ) -> Optional[List[Any]]:
        """
        Execute Gremlin query with retry logic.
        
        Args:
            query: Gremlin query string
            bindings: Optional query parameter bindings
            
        Returns:
            Query results as list, or None on failure
        """
        if not self.client:
            logger.error("Not connected to Neptune. Call connect() first.")
            return None
        
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.debug(f"Executing query (attempt {attempt}): {query[:100]}...")
                
                # Submit query with optional bindings
                if bindings:
                    result_set = self.client.submit(query, bindings)
                else:
                    result_set = self.client.submit(query)
                
                # Get results with timeout
                results = result_set.all().result(timeout=self.timeout_seconds)
                
                logger.debug(f"Query returned {len(results)} results")
                return results
                
            except Exception as e:
                logger.warning(f"Query attempt {attempt} failed: {e}")
                
                if attempt < self.max_retries:
                    # Exponential backoff
                    wait_time = 2 ** attempt
                    logger.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Query failed after {self.max_retries} attempts")
                    logger.error(f"Query: {query}")
                    return None
        
        return None
    
    def execute_query_with_timing(
        self,
        query: str,
        bindings: Optional[Dict[str, Any]] = None
    ) -> Tuple[Optional[List[Any]], float]:
        """
        Execute query and measure execution time.
        
        Args:
            query: Gremlin query string
            bindings: Optional query parameter bindings
            
        Returns:
            Tuple of (results, execution_time_seconds)
        """
        start_time = time.time()
        results = self.execute_query(query, bindings)
        execution_time = time.time() - start_time
        
        return results, execution_time
    
    def close(self):
        """Close Neptune connection."""
        if self.client:
            try:
                self.client.close()
                logger.info("Neptune connection closed")
            except Exception as e:
                logger.warning(f"Error closing connection: {e}")
            finally:
                self.client = None
                self._connected = False
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


class BaseFraudDetector:
    """
    Base class for fraud detection rules.
    
    Provides common functionality for all fraud detection implementations:
    - Neptune connection management
    - Configuration loading
    - Result formatting
    - Logging and metrics
    
    Subclasses should implement the detect() method with specific fraud logic.
    """
    
    def __init__(
        self,
        neptune_endpoint: str,
        config_path: Optional[str] = None,
        port: int = 8182,
        historical_mode: bool = False
    ):
        """
        Initialize base fraud detector.
        
        Args:
            neptune_endpoint: Neptune cluster endpoint
            config_path: Path to configuration file (optional)
            port: Neptune port (default: 8182)
            historical_mode: If True, analyze all historical data (2020-2025) instead of recent windows
        """
        self.neptune_endpoint = neptune_endpoint
        self.port = port
        self.historical_mode = historical_mode
        self.historical_start_date = datetime(2020, 1, 1)
        
        # Initialize Neptune connection helper
        self.neptune = NeptuneConnectionHelper(
            neptune_endpoint=neptune_endpoint,
            port=port
        )
        
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Detection results
        self.results = {
            'detector_name': self.__class__.__name__,
            'timestamp': datetime.now().isoformat(),
            'neptune_endpoint': neptune_endpoint,
            'flagged_transactions': [],
            'metrics': {
                'total_checked': 0,
                'total_flagged': 0,
                'execution_time_seconds': 0.0,
                'queries_executed': 0
            },
            'status': 'NOT_STARTED'
        }
        
        logger.info(f"{self.__class__.__name__} initialized")
        if self.historical_mode:
            logger.info(f"  Historical mode: ENABLED (analyzing from {self.historical_start_date.date()})")
    
    def _load_config(self, config_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Load detection configuration from YAML file.
        
        Args:
            config_path: Path to config file (optional)
            
        Returns:
            Configuration dictionary
        """
        if config_path is None:
            # Default config path
            config_path = Path(__file__).parent / 'config.yaml'
        else:
            config_path = Path(config_path)
        
        if not config_path.exists():
            logger.warning(f"Config file not found: {config_path}")
            logger.info("Using default configuration")
            return self._get_default_config()
        
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            
            logger.info(f"Configuration loaded from {config_path}")
            return config
            
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            logger.info("Using default configuration")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """
        Get default configuration values.
        
        Returns:
            Default configuration dictionary
        """
        return {
            'thresholds': {
                'structuring': {
                    'time_window_days': 7,
                    'amount_threshold_php': 500000,
                    'transaction_threshold': 500000
                },
                'dormant_reactivation': {
                    'dormancy_days': 90,
                    'amount_multiplier': 3.0,
                    'min_amount_php': 100000
                },
                'device_anomaly': {
                    'time_window_hours': 24,
                    'account_threshold': 10
                },
                'ofw_remittance': {
                    'min_monthly_occurrences': 3,
                    'amount_min_php': 20000,
                    'amount_max_php': 60000,
                    'regularity_tolerance_days': 5,
                    'amount_variance_percent': 20
                }
            },
            'risk_weights': {
                'structuring': 0.6,
                'dormant_reactivation': 0.5,
                'device_anomaly': 0.7,
                'employee_collusion': 0.8
            },
            'risk_adjustments': {
                'ofw_pattern': -0.3,
                'remote_worker': -0.2,
                'pandemic_period': -0.1
            },
            'pandemic_period': {
                'start_date': '2020-03-01',
                'end_date': '2021-12-31'
            },
            'query_limits': {
                'max_results': 10000,
                'batch_size': 1000
            }
        }
    
    def connect(self) -> bool:
        """
        Connect to Neptune database.
        
        Returns:
            True if connection successful, False otherwise
        """
        return self.neptune.connect()
    
    def get_time_window_start(self, days_back: int) -> datetime:
        """
        Get start date for time window based on detection mode.
        
        Args:
            days_back: Number of days to look back (for realtime mode)
            
        Returns:
            Start datetime for the time window
        """
        if self.historical_mode:
            logger.debug(f"Historical mode: using start date {self.historical_start_date}")
            return self.historical_start_date
        else:
            start_date = datetime.now() - timedelta(days=days_back)
            logger.debug(f"Realtime mode: looking back {days_back} days to {start_date}")
            return start_date
    
    def detect(self) -> Dict[str, Any]:
        """
        Execute fraud detection logic.
        
        This method should be implemented by subclasses with specific
        fraud detection rules.
        
        Returns:
            Detection results dictionary
        """
        raise NotImplementedError("Subclasses must implement detect() method")
    
    def run(self) -> Dict[str, Any]:
        """
        Run complete fraud detection workflow.
        
        Returns:
            Detection results dictionary
        """
        logger.info(f"Starting {self.__class__.__name__}...")
        start_time = time.time()
        
        try:
            # Connect to Neptune
            if not self.connect():
                self.results['status'] = 'CONNECTION_FAILED'
                return self.results
            
            # Execute detection logic
            self.results = self.detect()
            
            # Calculate execution time
            execution_time = time.time() - start_time
            self.results['metrics']['execution_time_seconds'] = execution_time
            
            # Update status
            if self.results['status'] == 'NOT_STARTED':
                self.results['status'] = 'COMPLETED'
            
            logger.info(f"Detection completed in {execution_time:.2f} seconds")
            logger.info(f"Flagged {self.results['metrics']['total_flagged']} transactions")
            
        except Exception as e:
            logger.error(f"Detection failed: {e}", exc_info=True)
            self.results['status'] = 'FAILED'
            self.results['error'] = str(e)
        
        finally:
            # Close connection
            self.neptune.close()
        
        return self.results
    
    def save_results(self, output_path: str):
        """
        Save detection results to JSON file.
        
        Args:
            output_path: Path to output JSON file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(output_path, 'w') as f:
                json.dump(self.results, f, indent=2)
            
            logger.info(f"Results saved to {output_path}")
            
        except Exception as e:
            logger.error(f"Failed to save results: {e}")
    
    def format_transaction_result(
        self,
        txn_id: str,
        matched_rule: str,
        risk_score: float,
        details: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Format a flagged transaction result.
        
        Args:
            txn_id: Transaction ID
            matched_rule: Name of matched fraud rule
            risk_score: Risk score (0.0 to 1.0)
            details: Additional details about the match
            
        Returns:
            Formatted transaction result dictionary
        """
        return {
            'txn_id': txn_id,
            'matched_rule': matched_rule,
            'risk_score': risk_score,
            'details': details,
            'flagged_at': datetime.now().isoformat()
        }
    
    def is_pandemic_period(self, date_str: str) -> bool:
        """
        Check if a date falls within the pandemic period.
        
        Args:
            date_str: Date string in ISO format
            
        Returns:
            True if date is in pandemic period, False otherwise
        """
        try:
            date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            start = datetime.fromisoformat(self.config['pandemic_period']['start_date'])
            end_date_str = self.config['pandemic_period']['end_date']
            
            # Parse end date and add one day to make it inclusive of the entire end date
            end = datetime.fromisoformat(end_date_str)
            # If end date has no time component, add 1 day to include the entire end date
            if 'T' not in end_date_str:
                end = end + timedelta(days=1)
            
            return start <= date < end
            
        except Exception as e:
            logger.warning(f"Failed to parse date {date_str}: {e}")
            return False
    
    def calculate_risk_score(
        self,
        base_score: float,
        adjustments: List[str]
    ) -> float:
        """
        Calculate final risk score with adjustments.
        
        Args:
            base_score: Base risk score from rule match
            adjustments: List of adjustment keys to apply
            
        Returns:
            Final risk score clamped to [0.0, 1.0]
        """
        final_score = base_score
        
        for adjustment_key in adjustments:
            if adjustment_key in self.config['risk_adjustments']:
                adjustment = self.config['risk_adjustments'][adjustment_key]
                final_score += adjustment
                logger.debug(f"Applied {adjustment_key} adjustment: {adjustment}")
        
        # Clamp to valid range
        final_score = max(0.0, min(1.0, final_score))
        
        return final_score

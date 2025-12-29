"""
Analytics Engine - Main Entry Point

Orchestrates:
- Telemetry validation
- Feature extraction
- Anomaly detection
- Feature storage

Defensive Guarantees:
- No partial processing
- Full error context preserved
- Structured logging
- Immutable outputs
"""

from datetime import datetime, timedelta
from typing import List, Optional
from pydantic import ValidationError as PydanticValidationError

from .models import TelemetryRecord, FeatureOutput, ValidationError
from .feature_extraction import FeatureExtractor
from .anomaly_detection import AnomalyDetector
from .feature_store import FeatureStore, InvalidDataStore
from .logger import get_logger, with_trace_id

logger = get_logger(__name__)


class AnalyticsEngine:
    """
    Main analytics orchestrator
    
    Responsibilities:
    - Read raw telemetry
    - Validate with Pydantic
    - Extract features
    - Detect anomalies
    - Store results
    """
    
    def __init__(
        self,
        feature_store_path: str = "./data/features",
        invalid_store_path: str = "./data/invalid",
        window_size_sec: int = 300  # 5 minutes default
    ):
        self.feature_store = FeatureStore(feature_store_path)
        self.invalid_store = InvalidDataStore(invalid_store_path)
        self.feature_extractor = FeatureExtractor(window_size_sec)
        self.anomaly_detector = AnomalyDetector()
        self.window_size_sec = window_size_sec
        
        logger.info(
            f"AnalyticsEngine initialized",
            extra={"window_size_sec": window_size_sec, "trace_id": "INIT"}
        )
    
    def process_telemetry_batch(
        self,
        telemetry_data: List[dict],
        trace_id: str,
        baseline_features: Optional[FeatureOutput] = None
    ) -> Optional[FeatureOutput]:
        """
        Process a batch of telemetry data
        
        Args:
            telemetry_data: List of telemetry records (dict)
            trace_id: Correlation ID
            baseline_features: Optional baseline for anomaly detection
        
        Returns:
            FeatureOutput on success, None on failure
        
        Defensive:
        - Invalid records are stored separately
        - No partial processing
        - Full error context logged
        """
        ctx_logger = with_trace_id(logger, trace_id)
        ctx_logger.info(f"Processing telemetry batch of {len(telemetry_data)} records")
        
        # Step 1: Validate telemetry data
        validated_records, invalid_count = self._validate_telemetry(
            telemetry_data, trace_id
        )
        
        if not validated_records:
            ctx_logger.error("No valid telemetry records after validation")
            return None
        
        ctx_logger.info(
            f"Validation complete: {len(validated_records)} valid, {invalid_count} invalid"
        )
        
        try:
            # Step 2: Extract features
            features = self.feature_extractor.extract_features(
                validated_records, trace_id
            )
            
            # Step 3: Detect anomalies
            baseline_win_features = baseline_features.features if baseline_features else None
            anomalies = self.anomaly_detector.detect_anomalies(
                features, baseline_win_features, trace_id
            )
            
            # Step 4: Store results (immutable, atomic)
            feature_output = self.feature_store.store_features(
                features, anomalies, validated_records, trace_id
            )
            
            ctx_logger.info("Analytics processing complete")
            
            return feature_output
            
        except Exception as e:
            ctx_logger.error(f"Analytics processing failed: {e}")
            return None
    
    def _validate_telemetry(
        self,
        telemetry_data: List[dict],
        trace_id: str
    ) -> tuple[List[TelemetryRecord], int]:
        """
        Validate telemetry data using Pydantic
        
        Args:
            telemetry_data: Raw telemetry records
            trace_id: Correlation ID
        
        Returns:
            (valid_records, invalid_count)
        
        Defensive:
        - Invalid records stored with error context
        - Never silently drop data
        """
        valid_records = []
        invalid_count = 0
        
        for record_data in telemetry_data:
            try:
                # Pydantic validation
                record = TelemetryRecord(**record_data)
                valid_records.append(record)
                
            except PydanticValidationError as e:
                # Store invalid data with error details
                invalid_count += 1
                error_message = f"Pydantic validation failed: {str(e)}"
                
                self.invalid_store.store_invalid(
                    data=record_data,
                    error_message=error_message,
                    trace_id=record_data.get('trace_id', trace_id)
                )
                
                logger.warning(
                    f"Invalid telemetry record: {error_message}",
                    extra={"trace_id": trace_id}
                )
            
            except Exception as e:
                # Unexpected error
                invalid_count += 1
                error_message = f"Unexpected validation error: {str(e)}"
                
                self.invalid_store.store_invalid(
                    data=record_data,
                    error_message=error_message,
                    trace_id=record_data.get('trace_id', trace_id)
                )
                
                logger.error(
                    f"Unexpected error during validation: {e}",
                    extra={"trace_id": trace_id}
                )
        
        return valid_records, invalid_count
    
    def get_latest_features(self, limit: int = 10) -> List[FeatureOutput]:
        """
        Get latest computed features
        
        Args:
            limit: Maximum number of features to return
        
        Returns:
            List of FeatureOutput objects
        """
        return self.feature_store.list_features(limit=limit)
    
    def get_features_by_trace_id(self, trace_id: str) -> Optional[FeatureOutput]:
        """
        Get features by trace_id
        
        Args:
            trace_id: Correlation ID
        
        Returns:
            FeatureOutput if found, None otherwise
        """
        return self.feature_store.load_features(trace_id)

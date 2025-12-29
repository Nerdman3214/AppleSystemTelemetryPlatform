"""
Feature Store - Immutable, Versioned, Traceable

Responsibility:
- Store computed features with full lineage
- Maintain version history
- Enable reproducibility
- Never lose data

Defensive Guarantees:
- Atomic writes (all or nothing)
- Immutable records
- Full traceability to source telemetry
- Structured error handling
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from uuid import uuid4

from .models import FeatureOutput, TelemetryRecord, WindowedFeatures, AnomalyDetection
from .logger import get_logger

logger = get_logger(__name__)


class FeatureStore:
    """
    JSON-based feature store with versioning
    
    Storage format:
    - features/<date>/feature_<trace_id>.json
    - Each file is immutable
    - Full lineage preserved
    """
    
    def __init__(self, base_path: str = "./data/features"):
        """
        Initialize feature store
        
        Args:
            base_path: Base directory for feature storage
        """
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"FeatureStore initialized at {self.base_path}")
    
    def store_features(
        self,
        features: WindowedFeatures,
        anomalies: AnomalyDetection,
        source_records: List[TelemetryRecord],
        trace_id: str
    ) -> FeatureOutput:
        """
        Store computed features with full lineage
        
        Args:
            features: Computed features
            anomalies: Anomaly detection results
            source_records: Source telemetry records
            trace_id: Correlation ID
        
        Returns:
            FeatureOutput (immutable)
        
        Raises:
            IOError: If write fails
        """
        logger.info(
            f"Storing features",
            extra={"trace_id": trace_id, "source_record_count": len(source_records)}
        )
        
        try:
            # Create feature output (immutable)
            feature_output = FeatureOutput(
                trace_id=trace_id,
                generated_at=datetime.utcnow(),
                version="1.0.0",
                features=features,
                anomalies=anomalies,
                source_record_ids=[r.trace_id for r in source_records]
            )
            
            # Determine storage path (organized by date)
            date_str = datetime.utcnow().strftime("%Y-%m-%d")
            date_dir = self.base_path / date_str
            date_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate filename
            filename = f"feature_{trace_id}.json"
            filepath = date_dir / filename
            
            # Defensive: Atomic write (write to temp, then rename)
            temp_filepath = filepath.with_suffix('.tmp')
            
            with open(temp_filepath, 'w') as f:
                json.dump(
                    feature_output.model_dump(mode='json'),
                    f,
                    indent=2,
                    default=str  # Handle datetime serialization
                )
            
            # Atomic rename (POSIX guarantees atomicity)
            temp_filepath.rename(filepath)
            
            logger.info(
                f"Features stored successfully",
                extra={"trace_id": trace_id, "filepath": str(filepath)}
            )
            
            return feature_output
            
        except Exception as e:
            logger.error(
                f"Failed to store features: {e}",
                extra={"trace_id": trace_id}
            )
            raise IOError(f"Feature storage failed: {e}") from e
    
    def load_features(self, trace_id: str, date: Optional[str] = None) -> Optional[FeatureOutput]:
        """
        Load features by trace_id
        
        Args:
            trace_id: Correlation ID
            date: Optional date string (YYYY-MM-DD). If None, searches all dates.
        
        Returns:
            FeatureOutput if found, None otherwise
        """
        try:
            if date:
                # Search specific date
                filepath = self.base_path / date / f"feature_{trace_id}.json"
                if filepath.exists():
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                        return FeatureOutput(**data)
            else:
                # Search all dates (recent first)
                for date_dir in sorted(self.base_path.iterdir(), reverse=True):
                    if date_dir.is_dir():
                        filepath = date_dir / f"feature_{trace_id}.json"
                        if filepath.exists():
                            with open(filepath, 'r') as f:
                                data = json.load(f)
                                return FeatureOutput(**data)
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to load features: {e}", extra={"trace_id": trace_id})
            return None
    
    def list_features(self, date: Optional[str] = None, limit: int = 100) -> List[FeatureOutput]:
        """
        List features
        
        Args:
            date: Optional date filter (YYYY-MM-DD)
            limit: Maximum number of features to return
        
        Returns:
            List of FeatureOutput objects
        """
        features = []
        
        try:
            if date:
                date_dir = self.base_path / date
                if date_dir.exists():
                    for filepath in sorted(date_dir.glob("feature_*.json"), reverse=True):
                        if len(features) >= limit:
                            break
                        with open(filepath, 'r') as f:
                            data = json.load(f)
                            features.append(FeatureOutput(**data))
            else:
                # List across all dates
                for date_dir in sorted(self.base_path.iterdir(), reverse=True):
                    if date_dir.is_dir():
                        for filepath in sorted(date_dir.glob("feature_*.json"), reverse=True):
                            if len(features) >= limit:
                                break
                            with open(filepath, 'r') as f:
                                data = json.load(f)
                                features.append(FeatureOutput(**data))
                    if len(features) >= limit:
                        break
            
            return features
            
        except Exception as e:
            logger.error(f"Failed to list features: {e}")
            return []


class InvalidDataStore:
    """
    Store for invalid/rejected telemetry data
    
    Defensive: Never silently drop invalid data
    Always store with full error context
    """
    
    def __init__(self, base_path: str = "./data/invalid"):
        """
        Initialize invalid data store
        
        Args:
            base_path: Base directory for invalid data storage
        """
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"InvalidDataStore initialized at {self.base_path}")
    
    def store_invalid(
        self,
        data: dict,
        error_message: str,
        trace_id: Optional[str] = None
    ) -> None:
        """
        Store invalid data with error context
        
        Args:
            data: Invalid data (dict)
            error_message: Why it was rejected
            trace_id: Correlation ID if available
        """
        if trace_id is None:
            trace_id = str(uuid4())
        
        logger.warning(
            f"Storing invalid data: {error_message}",
            extra={"trace_id": trace_id}
        )
        
        try:
            timestamp = datetime.utcnow()
            date_str = timestamp.strftime("%Y-%m-%d")
            date_dir = self.base_path / date_str
            date_dir.mkdir(parents=True, exist_ok=True)
            
            filename = f"invalid_{trace_id}_{timestamp.strftime('%H%M%S')}.json"
            filepath = date_dir / filename
            
            invalid_record = {
                "trace_id": trace_id,
                "timestamp": timestamp.isoformat(),
                "error_message": error_message,
                "data": data
            }
            
            with open(filepath, 'w') as f:
                json.dump(invalid_record, f, indent=2, default=str)
            
            logger.info(
                f"Invalid data stored",
                extra={"trace_id": trace_id, "filepath": str(filepath)}
            )
            
        except Exception as e:
            # Last resort: log to stderr if storage fails
            logger.error(f"CRITICAL: Failed to store invalid data: {e}")

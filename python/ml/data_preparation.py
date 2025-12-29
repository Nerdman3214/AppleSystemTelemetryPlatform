"""
ML Data Preparation Module

Defensive Principles:
- Time-aware splits (NO random shuffle - prevents leakage)
- Label creation from anomaly detection
- Feature version tracking
- Data quality validation

Apple-Grade: Respects temporal ordering in time-series data
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd
from loguru import logger
from pydantic import BaseModel, Field

from analytics.models import FeatureOutput, WindowedFeatures, AnomalyDetection


class DataSplit(BaseModel):
    """Defensive: Explicit train/val/test split with metadata"""
    train_start: datetime
    train_end: datetime
    val_start: datetime
    val_end: datetime
    test_start: datetime
    test_end: datetime
    feature_version: str = "1.0.0"
    
    def validate_temporal_ordering(self) -> None:
        """Defensive: Ensure no time leakage"""
        assert self.train_end <= self.val_start, "Train must end before validation starts"
        assert self.val_end <= self.test_start, "Validation must end before test starts"
        logger.info("✓ Time-aware split validated (no leakage)")


@dataclass
class MLDataset:
    """
    Defensive ML Dataset Container
    
    All data includes:
    - Feature matrix (X)
    - Labels (y) 
    - Trace IDs for lineage
    - Timestamps for drift detection
    """
    X_train: pd.DataFrame
    y_train: np.ndarray
    X_val: pd.DataFrame
    y_val: np.ndarray
    X_test: pd.DataFrame
    y_test: np.ndarray
    
    # Metadata for traceability
    train_trace_ids: List[str]
    val_trace_ids: List[str]
    test_trace_ids: List[str]
    
    train_timestamps: List[datetime]
    val_timestamps: List[datetime]
    test_timestamps: List[datetime]
    
    feature_names: List[str]
    feature_version: str
    
    def validate(self) -> None:
        """Defensive: Ensure dataset integrity"""
        assert len(self.X_train) == len(self.y_train), "Train features/labels mismatch"
        assert len(self.X_val) == len(self.y_val), "Val features/labels mismatch"
        assert len(self.X_test) == len(self.y_test), "Test features/labels mismatch"
        
        # Check for NaN (defensive)
        if self.X_train.isnull().any().any():
            logger.warning("NaN values detected in training data")
        
        # Check feature consistency
        assert list(self.X_train.columns) == list(self.X_val.columns) == list(self.X_test.columns), \
            "Feature columns must match across splits"
        
        logger.info(f"✓ Dataset validated: {len(self.X_train)} train, {len(self.X_val)} val, {len(self.X_test)} test")


class MLDataPreparation:
    """
    Apple-Grade ML Data Preparation
    
    Responsibilities:
    1. Load features from Phase 3 feature store
    2. Create labels from anomaly detection
    3. Time-aware train/val/test split
    4. Feature selection and validation
    5. Data quality checks
    
    Defensive:
    - NO random shuffle (time-series data)
    - NO data leakage
    - Explicit versioning
    - Full traceability
    """
    
    def __init__(
        self,
        feature_store_path: Path,
        train_ratio: float = 0.6,
        val_ratio: float = 0.2,
        test_ratio: float = 0.2
    ):
        """
        Initialize data preparation pipeline
        
        Args:
            feature_store_path: Path to Phase 3 feature outputs
            train_ratio: Training set proportion (default 60%)
            val_ratio: Validation set proportion (default 20%)
            test_ratio: Test set proportion (default 20%)
        """
        self.feature_store_path = Path(feature_store_path)
        
        # Defensive: Validate splits sum to 1.0
        assert abs(train_ratio + val_ratio + test_ratio - 1.0) < 1e-6, \
            "Split ratios must sum to 1.0"
        
        self.train_ratio = train_ratio
        self.val_ratio = val_ratio
        self.test_ratio = test_ratio
        
        logger.info(f"Initialized MLDataPreparation: train={train_ratio}, val={val_ratio}, test={test_ratio}")
    
    def load_features(self, start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[FeatureOutput]:
        """
        Load feature outputs from store
        
        Defensive:
        - Validates JSON schema with Pydantic
        - Skips corrupted files (logs errors)
        - Returns only valid features
        
        Args:
            start_date: Optional filter (YYYY-MM-DD)
            end_date: Optional filter (YYYY-MM-DD)
        
        Returns:
            List of validated FeatureOutput objects
        """
        logger.info(f"Loading features from: {self.feature_store_path}")
        
        features = []
        corrupted_count = 0
        
        # Scan date directories
        if not self.feature_store_path.exists():
            logger.error(f"Feature store does not exist: {self.feature_store_path}")
            return []
        
        for date_dir in sorted(self.feature_store_path.iterdir()):
            if not date_dir.is_dir():
                continue
            
            date_str = date_dir.name
            
            # Optional date filtering
            if start_date and date_str < start_date:
                continue
            if end_date and date_str > end_date:
                continue
            
            # Load all JSON files in date directory
            for json_file in date_dir.glob("*.json"):
                try:
                    feature_output = FeatureOutput.model_validate_json(json_file.read_text())
                    features.append(feature_output)
                except Exception as e:
                    logger.error(f"Failed to load {json_file}: {e}")
                    corrupted_count += 1
        
        logger.info(f"Loaded {len(features)} valid features, {corrupted_count} corrupted")
        return features
    
    def create_labels(self, features: List[FeatureOutput], problem_type: str = "degradation") -> np.ndarray:
        """
        Create labels from anomaly detection
        
        Defensive Label Creation:
        - Binary classification: any anomaly detected = 1 (degrading)
        - Regression: risk score based on anomaly severity
        
        Args:
            features: List of FeatureOutput objects
            problem_type: "degradation" (binary) or "risk" (regression)
        
        Returns:
            numpy array of labels
        """
        labels = []
        
        for feature_output in features:
            anomalies = feature_output.anomalies
            
            if problem_type == "degradation":
                # Binary: any anomaly = degrading (1), else healthy (0)
                is_degrading = (
                    anomalies.latency_spike_detected or
                    anomalies.memory_leak_detected or
                    anomalies.cpu_anomaly_detected or
                    anomalies.battery_regression_detected or
                    anomalies.crash_spike_detected
                )
                labels.append(1 if is_degrading else 0)
                
            elif problem_type == "risk":
                # Regression: risk score [0, 1] based on anomaly severity
                risk_score = 0.0
                
                if anomalies.latency_spike_detected:
                    risk_score += 0.3  # High impact
                if anomalies.memory_leak_detected:
                    risk_score += 0.25
                if anomalies.cpu_anomaly_detected:
                    risk_score += 0.2
                if anomalies.battery_regression_detected:
                    risk_score += 0.15
                if anomalies.crash_spike_detected:
                    risk_score += 0.3  # Critical
                
                labels.append(min(risk_score, 1.0))  # Cap at 1.0
            
            else:
                raise ValueError(f"Unknown problem_type: {problem_type}")
        
        labels_array = np.array(labels)
        logger.info(f"Created {len(labels_array)} labels for problem: {problem_type}")
        logger.info(f"  Label distribution: {np.bincount(labels_array.astype(int)) if problem_type == 'degradation' else 'continuous'}")
        
        return labels_array
    
    def features_to_dataframe(self, features: List[FeatureOutput]) -> Tuple[pd.DataFrame, List[str], List[datetime]]:
        """
        Convert FeatureOutput to pandas DataFrame
        
        Defensive:
        - Handles missing features (fills with NaN)
        - Preserves trace IDs for lineage
        - Tracks timestamps for drift detection
        
        Returns:
            (DataFrame, trace_ids, timestamps)
        """
        rows = []
        trace_ids = []
        timestamps = []
        
        for feature_output in features:
            wf = feature_output.features
            
            # Extract all feature values (handles None gracefully)
            row = {
                'latency_mean': wf.latency_mean,
                'latency_median': wf.latency_median,
                'latency_p95': wf.latency_p95,
                'latency_p99': wf.latency_p99,
                'latency_min': wf.latency_min,
                'latency_max': wf.latency_max,
                'memory_mean_mb': wf.memory_mean_mb,
                'memory_max_mb': wf.memory_max_mb,
                'memory_growth_slope_mb_per_min': wf.memory_growth_slope_mb_per_min,
                'cpu_mean_percent': wf.cpu_mean_percent,
                'cpu_max_percent': wf.cpu_max_percent,
                'cpu_volatility': wf.cpu_volatility,
                'battery_mean_percent': wf.battery_mean_percent,
                'battery_min_percent': wf.battery_min_percent,
                'battery_drain_rate_percent_per_hour': wf.battery_drain_rate_percent_per_hour,
                'crash_count': wf.crash_count,
                'crash_rate': wf.crash_rate,
            }
            
            rows.append(row)
            trace_ids.extend(feature_output.source_record_ids)  # Preserve lineage
            timestamps.append(datetime.fromisoformat(feature_output.feature_extraction_timestamp.replace('Z', '+00:00')))
        
        df = pd.DataFrame(rows)
        logger.info(f"Converted {len(df)} features to DataFrame with {len(df.columns)} columns")
        
        return df, trace_ids, timestamps
    
    def time_aware_split(
        self,
        features: List[FeatureOutput],
        labels: np.ndarray
    ) -> MLDataset:
        """
        Time-aware train/val/test split
        
        CRITICAL: NO random shuffle for time-series data
        
        Defensive:
        - Sorts by timestamp before splitting
        - Validates temporal ordering
        - Preserves trace IDs for debugging
        - Tracks timestamps for drift detection
        
        Returns:
            MLDataset with full metadata
        """
        logger.info("Performing time-aware split (NO shuffle)")
        
        # Defensive: Validate inputs
        assert len(features) == len(labels), "Features and labels must have same length"
        
        # Sort by timestamp (defensive: explicit ordering)
        sorted_indices = sorted(range(len(features)), 
                               key=lambda i: features[i].feature_extraction_timestamp)
        features_sorted = [features[i] for i in sorted_indices]
        labels_sorted = labels[sorted_indices]
        
        # Convert to DataFrame
        X, all_trace_ids, all_timestamps = self.features_to_dataframe(features_sorted)
        y = labels_sorted
        
        # Calculate split indices (time-aware)
        n = len(X)
        train_end_idx = int(n * self.train_ratio)
        val_end_idx = int(n * (self.train_ratio + self.val_ratio))
        
        # Split data
        X_train = X.iloc[:train_end_idx]
        y_train = y[:train_end_idx]
        train_trace_ids = all_trace_ids[:train_end_idx]
        train_timestamps = all_timestamps[:train_end_idx]
        
        X_val = X.iloc[train_end_idx:val_end_idx]
        y_val = y[train_end_idx:val_end_idx]
        val_trace_ids = all_trace_ids[train_end_idx:val_end_idx]
        val_timestamps = all_timestamps[train_end_idx:val_end_idx]
        
        X_test = X.iloc[val_end_idx:]
        y_test = y[val_end_idx:]
        test_trace_ids = all_trace_ids[val_end_idx:]
        test_timestamps = all_timestamps[val_end_idx:]
        
        # Create dataset
        dataset = MLDataset(
            X_train=X_train,
            y_train=y_train,
            X_val=X_val,
            y_val=y_val,
            X_test=X_test,
            y_test=y_test,
            train_trace_ids=train_trace_ids,
            val_trace_ids=val_trace_ids,
            test_trace_ids=test_trace_ids,
            train_timestamps=train_timestamps,
            val_timestamps=val_timestamps,
            test_timestamps=test_timestamps,
            feature_names=list(X.columns),
            feature_version="1.0.0"
        )
        
        # Defensive validation
        dataset.validate()
        
        logger.info(f"Split summary:")
        logger.info(f"  Train: {len(X_train)} samples ({train_timestamps[0]} to {train_timestamps[-1]})")
        logger.info(f"  Val:   {len(X_val)} samples ({val_timestamps[0]} to {val_timestamps[-1]})")
        logger.info(f"  Test:  {len(X_test)} samples ({test_timestamps[0]} to {test_timestamps[-1]})")
        
        return dataset
    
    def prepare_classification_dataset(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> MLDataset:
        """
        Prepare dataset for binary classification (healthy vs degrading)
        
        End-to-end pipeline:
        1. Load features
        2. Create binary labels
        3. Time-aware split
        4. Validate
        
        Returns:
            MLDataset ready for training
        """
        logger.info("Preparing classification dataset")
        
        features = self.load_features(start_date, end_date)
        if len(features) == 0:
            raise ValueError("No features loaded - cannot prepare dataset")
        
        labels = self.create_labels(features, problem_type="degradation")
        dataset = self.time_aware_split(features, labels)
        
        logger.info("✓ Classification dataset ready")
        return dataset
    
    def prepare_regression_dataset(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> MLDataset:
        """
        Prepare dataset for regression (risk scoring)
        
        Returns:
            MLDataset with continuous risk scores
        """
        logger.info("Preparing regression dataset")
        
        features = self.load_features(start_date, end_date)
        if len(features) == 0:
            raise ValueError("No features loaded - cannot prepare dataset")
        
        labels = self.create_labels(features, problem_type="risk")
        dataset = self.time_aware_split(features, labels)
        
        logger.info("✓ Regression dataset ready")
        return dataset

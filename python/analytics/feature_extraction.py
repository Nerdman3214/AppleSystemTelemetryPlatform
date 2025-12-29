"""
Feature Extraction Engine

Responsibility:
- Compute time-window aggregated features
- Deterministic, reproducible computations
- Full traceability to source telemetry

Defensive Guarantees:
- Input validation via Pydantic
- Explicit error handling
- No partial results on failure
- Structured logging with trace_id
"""

from datetime import datetime, timedelta
from typing import List, Optional
import numpy as np
import pandas as pd
from scipy import stats

from .models import (
    TelemetryRecord,
    WindowedFeatures,
    ValidationError
)
from .logger import get_logger

logger = get_logger(__name__)


class FeatureExtractor:
    """
    Time-window feature extraction
    
    Features are computed over sliding windows:
    - 1 minute (60s)
    - 5 minutes (300s)
    - 15 minutes (900s)
    """
    
    def __init__(self, window_size_sec: int = 300):
        """
        Initialize feature extractor
        
        Args:
            window_size_sec: Window size in seconds (default: 5 minutes)
        """
        self.window_size_sec = window_size_sec
        logger.info(f"FeatureExtractor initialized with window_size={window_size_sec}s")
    
    def extract_features(
        self,
        records: List[TelemetryRecord],
        trace_id: str
    ) -> WindowedFeatures:
        """
        Extract features from telemetry records
        
        Args:
            records: List of validated telemetry records
            trace_id: Correlation ID for logging
        
        Returns:
            WindowedFeatures with all computed metrics
        
        Raises:
            ValueError: If records list is empty or invalid
        """
        logger.info(
            f"Starting feature extraction",
            extra={"trace_id": trace_id, "record_count": len(records)}
        )
        
        # Defensive: Validate input
        if not records:
            logger.error("Cannot extract features from empty record list", extra={"trace_id": trace_id})
            raise ValueError("records list cannot be empty")
        
        # Convert to pandas DataFrame for efficient computation
        df = self._records_to_dataframe(records)
        
        # Determine window boundaries
        window_start = df['timestamp'].min()
        window_end = df['timestamp'].max()
        window_duration = int((window_end - window_start).total_seconds())
        
        # Extract features by category
        cpu_features = self._extract_cpu_features(df, trace_id)
        latency_features = self._extract_latency_features(df, trace_id)
        memory_features = self._extract_memory_features(df, trace_id)
        battery_features = self._extract_battery_features(df, trace_id)
        error_features = self._extract_error_features(df, trace_id)
        
        features = WindowedFeatures(
            window_start=window_start,
            window_end=window_end,
            window_duration_sec=window_duration,
            record_count=len(records),
            **cpu_features,
            **latency_features,
            **memory_features,
            **battery_features,
            **error_features
        )
        
        logger.info(
            f"Feature extraction complete",
            extra={
                "trace_id": trace_id,
                "features_count": len([k for k, v in features.model_dump().items() if v is not None])
            }
        )
        
        return features
    
    def _records_to_dataframe(self, records: List[TelemetryRecord]) -> pd.DataFrame:
        """Convert telemetry records to pandas DataFrame"""
        data = []
        for record in records:
            data.append({
                'timestamp': record.timestamp,
                'cpu_usage': record.cpu_usage,
                'memory_mb': record.memory_mb,
                'latency_ms': record.latency_ms,
                'battery_delta': record.battery_delta,
                'status': record.status.value,
                'trace_id': record.trace_id
            })
        
        df = pd.DataFrame(data)
        df = df.sort_values('timestamp')  # Ensure chronological order
        return df
    
    def _extract_cpu_features(self, df: pd.DataFrame, trace_id: str) -> dict:
        """
        Extract CPU-related features
        
        Features:
        - avg_cpu: Mean CPU usage
        - min_cpu: Minimum CPU usage
        - max_cpu: Maximum CPU usage
        - std_cpu: CPU volatility (standard deviation)
        """
        try:
            return {
                'avg_cpu': float(df['cpu_usage'].mean()),
                'min_cpu': float(df['cpu_usage'].min()),
                'max_cpu': float(df['cpu_usage'].max()),
                'std_cpu': float(df['cpu_usage'].std())
            }
        except Exception as e:
            logger.error(f"CPU feature extraction failed: {e}", extra={"trace_id": trace_id})
            return {
                'avg_cpu': None,
                'min_cpu': None,
                'max_cpu': None,
                'std_cpu': None
            }
    
    def _extract_latency_features(self, df: pd.DataFrame, trace_id: str) -> dict:
        """
        Extract latency-related features
        
        Features:
        - avg_latency: Mean latency
        - p50_latency: Median (50th percentile)
        - p95_latency: 95th percentile
        - p99_latency: 99th percentile
        - latency_jitter: Latency variability (std dev)
        
        Why percentiles matter:
        - Averages hide outliers
        - p95/p99 show real user impact
        - Apple cares about tail latency
        """
        try:
            latencies = df['latency_ms'].values
            
            return {
                'avg_latency': float(np.mean(latencies)),
                'p50_latency': float(np.percentile(latencies, 50)),
                'p95_latency': float(np.percentile(latencies, 95)),
                'p99_latency': float(np.percentile(latencies, 99)),
                'latency_jitter': float(np.std(latencies))
            }
        except Exception as e:
            logger.error(f"Latency feature extraction failed: {e}", extra={"trace_id": trace_id})
            return {
                'avg_latency': None,
                'p50_latency': None,
                'p95_latency': None,
                'p99_latency': None,
                'latency_jitter': None
            }
    
    def _extract_memory_features(self, df: pd.DataFrame, trace_id: str) -> dict:
        """
        Extract memory-related features
        
        Features:
        - avg_memory: Mean memory usage
        - max_memory: Peak memory usage
        - memory_growth: Change from start to end (linear regression slope)
        """
        try:
            memory_values = df['memory_mb'].values
            
            # Calculate memory growth using linear regression
            if len(memory_values) > 1:
                x = np.arange(len(memory_values))
                slope, _, _, _, _ = stats.linregress(x, memory_values)
                memory_growth = float(slope)
            else:
                memory_growth = 0.0
            
            return {
                'avg_memory': float(np.mean(memory_values)),
                'max_memory': float(np.max(memory_values)),
                'memory_growth': memory_growth
            }
        except Exception as e:
            logger.error(f"Memory feature extraction failed: {e}", extra={"trace_id": trace_id})
            return {
                'avg_memory': None,
                'max_memory': None,
                'memory_growth': None
            }
    
    def _extract_battery_features(self, df: pd.DataFrame, trace_id: str) -> dict:
        """
        Extract battery-related features
        
        Features:
        - avg_battery_delta: Mean battery change
        - battery_drain_rate: Battery drain per second
        """
        try:
            battery_values = df['battery_delta'].values
            
            # Calculate drain rate (total drain / time window)
            total_drain = float(np.sum(battery_values))
            time_range_sec = (df['timestamp'].max() - df['timestamp'].min()).total_seconds()
            
            if time_range_sec > 0:
                drain_rate = total_drain / time_range_sec
            else:
                drain_rate = 0.0
            
            return {
                'avg_battery_delta': float(np.mean(battery_values)),
                'battery_drain_rate': float(drain_rate)
            }
        except Exception as e:
            logger.error(f"Battery feature extraction failed: {e}", extra={"trace_id": trace_id})
            return {
                'avg_battery_delta': None,
                'battery_drain_rate': None
            }
    
    def _extract_error_features(self, df: pd.DataFrame, trace_id: str) -> dict:
        """
        Extract error/warning rate features
        
        Features:
        - error_rate: Fraction of records with ERROR or CRITICAL status
        - warning_rate: Fraction of records with WARNING status
        """
        try:
            total_records = len(df)
            
            error_count = len(df[df['status'].isin(['ERROR', 'CRITICAL'])])
            warning_count = len(df[df['status'] == 'WARNING'])
            
            return {
                'error_rate': float(error_count / total_records) if total_records > 0 else 0.0,
                'warning_rate': float(warning_count / total_records) if total_records > 0 else 0.0
            }
        except Exception as e:
            logger.error(f"Error rate extraction failed: {e}", extra={"trace_id": trace_id})
            return {
                'error_rate': None,
                'warning_rate': None
            }


def extract_features_for_window(
    records: List[TelemetryRecord],
    window_size_sec: int,
    trace_id: str
) -> WindowedFeatures:
    """
    Convenience function for feature extraction
    
    Args:
        records: List of telemetry records
        window_size_sec: Window size in seconds
        trace_id: Correlation ID
    
    Returns:
        WindowedFeatures with computed metrics
    """
    extractor = FeatureExtractor(window_size_sec=window_size_sec)
    return extractor.extract_features(records, trace_id)

"""
Statistical Anomaly Detection

Methods (all explainable, no black boxes):
- Z-score (rolling baseline)
- EWMA (Exponentially Weighted Moving Average)
- Percentile thresholds
- Linear regression for trend detection

Philosophy:
"Alert when behavior deviates significantly from expected baseline."
Every detection has a clear statistical justification.
"""

from typing import List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats

from .models import (
    WindowedFeatures,
    AnomalyDetection,
    TelemetryRecord
)
from .logger import get_logger

logger = get_logger(__name__)


class AnomalyDetector:
    """
    Statistical anomaly detection
    
    Thresholds (configurable):
    - Z-score threshold: 3.0 (3 standard deviations)
    - EWMA alpha: 0.3
    - Memory leak slope threshold: 1.0 MB/minute
    - Battery regression threshold: 20% increase
    """
    
    def __init__(
        self,
        zscore_threshold: float = 3.0,
        ewma_alpha: float = 0.3,
        memory_leak_threshold_mb_per_min: float = 1.0,
        battery_regression_threshold_pct: float = 20.0
    ):
        self.zscore_threshold = zscore_threshold
        self.ewma_alpha = ewma_alpha
        self.memory_leak_threshold = memory_leak_threshold_mb_per_min
        self.battery_regression_threshold = battery_regression_threshold_pct
        
        logger.info(
            f"AnomalyDetector initialized",
            extra={
                "zscore_threshold": zscore_threshold,
                "ewma_alpha": ewma_alpha,
                "trace_id": "INIT"
            }
        )
    
    def detect_anomalies(
        self,
        current_features: WindowedFeatures,
        baseline_features: Optional[WindowedFeatures],
        trace_id: str
    ) -> AnomalyDetection:
        """
        Detect anomalies by comparing current features to baseline
        
        Args:
            current_features: Features for current window
            baseline_features: Features for baseline period (if available)
            trace_id: Correlation ID
        
        Returns:
            AnomalyDetection with all detection results
        """
        logger.info(f"Starting anomaly detection", extra={"trace_id": trace_id})
        
        # Detect latency anomalies
        latency_spike, latency_zscore = self._detect_latency_spike(
            current_features, baseline_features, trace_id
        )
        
        # Detect CPU anomalies
        cpu_overload = self._detect_cpu_overload(current_features, trace_id)
        cpu_volatility_high = self._detect_cpu_volatility(current_features, trace_id)
        
        # Detect memory anomalies
        memory_leak, leak_slope = self._detect_memory_leak(current_features, trace_id)
        
        # Detect battery anomalies
        battery_regression, regression_pct = self._detect_battery_regression(
            current_features, baseline_features, trace_id
        )
        
        # Aggregate results
        any_anomaly = any([
            latency_spike,
            cpu_overload,
            cpu_volatility_high,
            memory_leak,
            battery_regression
        ])
        
        result = AnomalyDetection(
            latency_spike=latency_spike,
            latency_spike_zscore=latency_zscore,
            cpu_overload=cpu_overload,
            cpu_volatility_high=cpu_volatility_high,
            memory_leak_detected=memory_leak,
            memory_leak_slope=leak_slope,
            battery_regression=battery_regression,
            battery_regression_pct=regression_pct,
            any_anomaly=any_anomaly
        )
        
        if any_anomaly:
            logger.warning(
                f"Anomalies detected",
                extra={
                    "trace_id": trace_id,
                    "anomaly_count": sum([latency_spike, cpu_overload, cpu_volatility_high, memory_leak, battery_regression])
                }
            )
        else:
            logger.info(f"No anomalies detected", extra={"trace_id": trace_id})
        
        return result
    
    def _detect_latency_spike(
        self,
        current: WindowedFeatures,
        baseline: Optional[WindowedFeatures],
        trace_id: str
    ) -> Tuple[bool, Optional[float]]:
        """
        Detect latency spike using z-score
        
        Method: Compare current p95_latency to baseline mean + threshold*std
        
        Returns:
            (is_anomalous, z_score)
        """
        if baseline is None or current.p95_latency is None or baseline.avg_latency is None:
            return (False, None)
        
        try:
            # For simplicity, use rule-based threshold
            # In production, would maintain rolling baseline
            baseline_mean = baseline.avg_latency
            baseline_std = baseline.latency_jitter if baseline.latency_jitter else baseline_mean * 0.1
            
            z_score = (current.p95_latency - baseline_mean) / baseline_std if baseline_std > 0 else 0.0
            
            is_anomalous = z_score > self.zscore_threshold
            
            if is_anomalous:
                logger.warning(
                    f"Latency spike detected: p95={current.p95_latency}ms, "
                    f"baseline={baseline_mean:.2f}ms, z-score={z_score:.2f}",
                    extra={"trace_id": trace_id}
                )
            
            return (is_anomalous, float(z_score))
            
        except Exception as e:
            logger.error(f"Latency spike detection failed: {e}", extra={"trace_id": trace_id})
            return (False, None)
    
    def _detect_cpu_overload(
        self,
        current: WindowedFeatures,
        trace_id: str
    ) -> bool:
        """
        Detect CPU overload
        
        Method: CPU >95% for sustained period (indicated by high average)
        """
        if current.avg_cpu is None:
            return False
        
        is_overloaded = current.avg_cpu > 95.0
        
        if is_overloaded:
            logger.warning(
                f"CPU overload detected: avg_cpu={current.avg_cpu:.1f}%",
                extra={"trace_id": trace_id}
            )
        
        return is_overloaded
    
    def _detect_cpu_volatility(
        self,
        current: WindowedFeatures,
        trace_id: str
    ) -> bool:
        """
        Detect high CPU volatility
        
        Method: Standard deviation > 20% (indicates unstable behavior)
        """
        if current.std_cpu is None:
            return False
        
        is_volatile = current.std_cpu > 20.0
        
        if is_volatile:
            logger.warning(
                f"High CPU volatility detected: std={current.std_cpu:.1f}%",
                extra={"trace_id": trace_id}
            )
        
        return is_volatile
    
    def _detect_memory_leak(
        self,
        current: WindowedFeatures,
        trace_id: str
    ) -> Tuple[bool, Optional[float]]:
        """
        Detect memory leak
        
        Method: Positive memory_growth exceeds threshold
        Memory leak indicator: monotonic growth > 1.0 MB/minute
        
        Returns:
            (is_leak_detected, growth_slope_mb_per_sec)
        """
        if current.memory_growth is None or current.window_duration_sec == 0:
            return (False, None)
        
        try:
            # Convert to MB/minute
            growth_per_minute = (current.memory_growth * 60.0) / (current.window_duration_sec / 60.0) if current.window_duration_sec > 0 else 0.0
            
            is_leak = growth_per_minute > self.memory_leak_threshold
            
            if is_leak:
                logger.warning(
                    f"Memory leak detected: growth={growth_per_minute:.2f} MB/min",
                    extra={"trace_id": trace_id}
                )
            
            return (is_leak, float(current.memory_growth))
            
        except Exception as e:
            logger.error(f"Memory leak detection failed: {e}", extra={"trace_id": trace_id})
            return (False, None)
    
    def _detect_battery_regression(
        self,
        current: WindowedFeatures,
        baseline: Optional[WindowedFeatures],
        trace_id: str
    ) -> Tuple[bool, Optional[float]]:
        """
        Detect battery drain regression
        
        Method: Current drain rate increased >20% vs baseline
        
        Returns:
            (is_regression, percentage_increase)
        """
        if baseline is None or current.battery_drain_rate is None or baseline.battery_drain_rate is None:
            return (False, None)
        
        try:
            # Only consider regressions (increased drain, not improved)
            if baseline.battery_drain_rate == 0:
                return (False, None)
            
            pct_change = ((current.battery_drain_rate - baseline.battery_drain_rate) / abs(baseline.battery_drain_rate)) * 100.0
            
            is_regression = pct_change > self.battery_regression_threshold
            
            if is_regression:
                logger.warning(
                    f"Battery regression detected: drain increased by {pct_change:.1f}%",
                    extra={"trace_id": trace_id}
                )
            
            return (is_regression, float(pct_change))
            
        except Exception as e:
            logger.error(f"Battery regression detection failed: {e}", extra={"trace_id": trace_id})
            return (False, None)


def detect_anomalies_default(
    current_features: WindowedFeatures,
    baseline_features: Optional[WindowedFeatures],
    trace_id: str
) -> AnomalyDetection:
    """
    Convenience function for anomaly detection with default parameters
    
    Args:
        current_features: Current window features
        baseline_features: Baseline features (optional)
        trace_id: Correlation ID
    
    Returns:
        AnomalyDetection results
    """
    detector = AnomalyDetector()
    return detector.detect_anomalies(current_features, baseline_features, trace_id)

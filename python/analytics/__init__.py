"""
Python Analytics Package

Apple Telemetry Platform - Phase 3
Statistical feature extraction and anomaly detection
"""

__version__ = "1.0.0"

from .models import (
    TelemetryRecord,
    FeatureOutput,
    WindowedFeatures,
    AnomalyDetection,
    ValidationError
)

from .feature_extraction import FeatureExtractor, extract_features_for_window
from .anomaly_detection import AnomalyDetector, detect_anomalies_default
from .feature_store import FeatureStore, InvalidDataStore
from .engine import AnalyticsEngine
from .logger import get_logger, with_trace_id

__all__ = [
    'TelemetryRecord',
    'FeatureOutput',
    'WindowedFeatures',
    'AnomalyDetection',
    'ValidationError',
    'FeatureExtractor',
    'extract_features_for_window',
    'AnomalyDetector',
    'detect_anomalies_default',
    'FeatureStore',
    'InvalidDataStore',
    'AnalyticsEngine',
    'get_logger',
    'with_trace_id',
]

"""
ML Package - Apple-Grade Machine Learning

Phase 4 Components:
- data_preparation: Time-aware splits, label creation
- evaluation: Metrics, calibration, feature importance
- model_registry: Versioned model storage
- training: Pipeline for Logistic Regression, Random Forest, XGBoost
- explainability: SHAP values for global/local explanations
- drift_detection: Feature distribution monitoring with statistical tests
- inference: Offline prediction engine with SHAP and drift detection
"""

from ml.data_preparation import MLDataPreparation, MLDataset
from ml.drift_detection import DriftDetector, DriftReport
from ml.evaluation import ClassificationMetrics, ModelEvaluator, RegressionMetrics
from ml.explainability import SHAPExplainer
from ml.inference import OfflineInferenceEngine, PredictionResult
from ml.model_registry import ModelMetadata, ModelRegistry

__all__ = [
    "MLDataPreparation",
    "MLDataset",
    "ClassificationMetrics",
    "RegressionMetrics",
    "ModelEvaluator",
    "ModelRegistry",
    "ModelMetadata",
    "SHAPExplainer",
    "DriftDetector",
    "DriftReport",
    "OfflineInferenceEngine",
    "PredictionResult",
]

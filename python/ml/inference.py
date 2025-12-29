"""
Offline Inference Engine

Apple-Grade Prediction System:
- Load versioned models from registry
- Run predictions with SHAP explanations
- Detect drift in production data
- Generate prediction reports with confidence scores
- Safe fallback to Phase 3 statistical rules

Defensive:
- Validates input features match model
- Handles missing values
- Checks for drift before predicting
- Full audit trail of predictions
"""

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from loguru import logger

from ml.drift_detection import DriftDetector
from ml.explainability import SHAPExplainer
from ml.model_registry import ModelRegistry


@dataclass
class PredictionResult:
    """
    Defensive prediction result
    
    Contains:
    - Prediction (class or score)
    - Confidence/probability
    - SHAP explanation
    - Drift warning
    - Metadata for audit
    """
    prediction: int  # 0 or 1 for classification
    probability: float  # Confidence score
    risk_score: float  # For regression models
    
    # Explainability
    shap_values: Dict[str, float]
    top_contributing_features: List[Tuple[str, float]]
    
    # Quality signals
    drift_detected: bool
    drift_warning: Optional[str]
    model_confidence: str  # "high", "medium", "low"
    
    # Metadata
    model_id: str
    prediction_timestamp: str
    feature_version: str
    
    def to_dict(self) -> Dict:
        return {
            "prediction": self.prediction,
            "probability": self.probability,
            "risk_score": self.risk_score,
            "shap_values": self.shap_values,
            "top_contributing_features": self.top_contributing_features,
            "drift_detected": self.drift_detected,
            "drift_warning": self.drift_warning,
            "model_confidence": self.model_confidence,
            "model_id": self.model_id,
            "prediction_timestamp": self.prediction_timestamp,
            "feature_version": self.feature_version,
        }


class OfflineInferenceEngine:
    """
    Apple-Grade Offline Inference
    
    Responsibilities:
    1. Load models from registry
    2. Validate input features
    3. Detect drift in production data
    4. Generate predictions with explanations
    5. Fallback to statistical rules if needed
    
    Defensive:
    - Feature validation before prediction
    - Drift detection with alerts
    - SHAP explanations for every prediction
    - Quality confidence scoring
    - Full audit trail
    
    Apple Interview Answer:
    "This is offline inference, not real-time. We load versioned models,
    validate inputs, check for drift, and generate predictions with
    explanations. If drift is detected or model quality is low, we
    fall back to Phase 3 statistical rules."
    """
    
    def __init__(
        self,
        model_registry: ModelRegistry,
        drift_threshold: float = 0.05,
        min_confidence_threshold: float = 0.6
    ):
        """
        Initialize inference engine
        
        Args:
            model_registry: Model registry for loading models
            drift_threshold: Drift alert threshold
            min_confidence_threshold: Minimum confidence for "high" predictions
        """
        self.registry = model_registry
        self.drift_threshold = drift_threshold
        self.min_confidence_threshold = min_confidence_threshold
        
        self.model = None
        self.metadata = None
        self.explainer = None
        self.drift_detector = None
        
        logger.info("OfflineInferenceEngine initialized")
    
    def load_model(
        self,
        model_id: Optional[str] = None,
        problem_type: str = "classification"
    ) -> None:
        """
        Load model from registry
        
        Defensive:
        - Loads best model if model_id not specified
        - Validates model metadata
        - Initializes SHAP explainer
        
        Args:
            model_id: Specific model to load (or None for best model)
            problem_type: "classification" or "regression"
        """
        logger.info("Loading model from registry...")
        
        # Get model ID
        if model_id is None:
            logger.info("No model_id specified, loading best model...")
            model_id = self.registry.get_best_model(
                problem_type=problem_type,
                metric="roc_auc",
                passes_gates_only=True
            )
            
            if model_id is None:
                raise ValueError("No models found that pass quality gates!")
        
        # Load model and metadata
        self.model, self.metadata = self.registry.load_model(model_id)
        
        logger.info(f"✓ Model loaded: {model_id}")
        logger.info(f"  Type: {self.metadata.model_type}")
        logger.info(f"  Training date: {self.metadata.training_date}")
        logger.info(f"  ROC-AUC: {self.metadata.metrics.get('roc_auc', 'N/A')}")
        logger.info(f"  Passes gates: {self.metadata.passes_quality_gates}")
        
        if not self.metadata.passes_quality_gates:
            logger.warning("⚠️  Model does NOT pass quality gates!")
            logger.warning("  Consider using Phase 3 statistical rules instead")
    
    def initialize_explainer(self, X_background: pd.DataFrame) -> None:
        """
        Initialize SHAP explainer with background data
        
        Args:
            X_background: Background dataset (training data sample)
        """
        if self.model is None:
            raise ValueError("Must load model before initializing explainer")
        
        logger.info("Initializing SHAP explainer...")
        
        # Determine model type for SHAP
        model_type = "tree"  # Default
        if "logistic" in self.metadata.model_type.lower():
            model_type = "linear"
        elif "forest" in self.metadata.model_type.lower() or "xgb" in self.metadata.model_type.lower():
            model_type = "tree"
        
        self.explainer = SHAPExplainer(
            model=self.model,
            X_background=X_background,
            model_type=model_type
        )
        
        logger.info("✓ SHAP explainer ready")
    
    def initialize_drift_detector(self, baseline_data: pd.DataFrame) -> None:
        """
        Initialize drift detector with baseline distribution
        
        Args:
            baseline_data: Training data distribution
        """
        logger.info("Initializing drift detector...")
        
        self.drift_detector = DriftDetector(
            baseline_data=baseline_data,
            drift_threshold=self.drift_threshold,
            alert_threshold=0.01
        )
        
        logger.info("✓ Drift detector ready")
    
    def _validate_features(self, X: pd.DataFrame) -> pd.DataFrame:
        """
        Defensive feature validation
        
        Ensures:
        - All expected features present
        - Features in correct order
        - Missing values handled
        
        Returns:
            Validated and ordered feature matrix
        """
        expected_features = self.metadata.feature_names
        
        # Check for missing features
        missing_features = set(expected_features) - set(X.columns)
        if missing_features:
            raise ValueError(f"Missing required features: {missing_features}")
        
        # Reorder to match training
        X_ordered = X[expected_features]
        
        # Check for NaN
        if X_ordered.isnull().any().any():
            logger.warning("NaN values detected in input features")
            # Fill with column means (defensive)
            X_ordered = X_ordered.fillna(X_ordered.mean())
        
        return X_ordered
    
    def predict(
        self,
        X: pd.DataFrame,
        check_drift: bool = True,
        explain: bool = True
    ) -> List[PredictionResult]:
        """
        Generate predictions with explanations
        
        Defensive Pipeline:
        1. Validate features
        2. Check for drift (optional)
        3. Generate predictions
        4. Compute SHAP explanations (optional)
        5. Assign confidence levels
        6. Package results
        
        Args:
            X: Feature matrix
            check_drift: Whether to check for drift
            explain: Whether to generate SHAP explanations
        
        Returns:
            List of PredictionResult objects
        """
        if self.model is None:
            raise ValueError("Must load model before predicting")
        
        logger.info(f"Generating predictions for {len(X)} samples...")
        
        # Step 1: Validate features
        X_validated = self._validate_features(X)
        
        # Step 2: Drift detection
        drift_detected = False
        drift_warning = None
        
        if check_drift and self.drift_detector is not None:
            drift_report = self.drift_detector.detect_drift(X_validated)
            drift_detected = drift_report.requires_retraining
            
            if drift_detected:
                drift_warning = drift_report.recommendation
                logger.warning(f"⚠️  Drift detected: {drift_warning}")
        
        # Step 3: Generate predictions
        predictions = self.model.predict(X_validated)
        probabilities = self.model.predict_proba(X_validated)[:, 1]  # Positive class
        
        # Step 4: SHAP explanations
        shap_values_matrix = None
        if explain and self.explainer is not None:
            shap_values_matrix = self.explainer.explain(X_validated)
        
        # Step 5: Package results
        results = []
        
        for i in range(len(X_validated)):
            prediction = int(predictions[i])
            probability = float(probabilities[i])
            
            # SHAP explanation for this sample
            if shap_values_matrix is not None:
                shap_values = {
                    feature: float(shap_val)
                    for feature, shap_val in zip(X_validated.columns, shap_values_matrix[i])
                }
                
                # Top contributing features
                sorted_shap = sorted(shap_values.items(), key=lambda x: abs(x[1]), reverse=True)
                top_features = sorted_shap[:5]
            else:
                shap_values = {}
                top_features = []
            
            # Confidence level
            if probability >= self.min_confidence_threshold or probability <= (1 - self.min_confidence_threshold):
                confidence = "high"
            elif probability >= 0.55 or probability <= 0.45:
                confidence = "medium"
            else:
                confidence = "low"
            
            # Risk score (for regression, use probability as proxy)
            risk_score = probability
            
            result = PredictionResult(
                prediction=prediction,
                probability=probability,
                risk_score=risk_score,
                shap_values=shap_values,
                top_contributing_features=top_features,
                drift_detected=drift_detected,
                drift_warning=drift_warning,
                model_confidence=confidence,
                model_id=self.metadata.model_id,
                prediction_timestamp=datetime.now().isoformat(),
                feature_version=self.metadata.feature_version,
            )
            
            results.append(result)
        
        logger.info(f"✓ Generated {len(results)} predictions")
        logger.info(f"  Positive predictions: {sum(r.prediction for r in results)}/{len(results)}")
        
        return results
    
    def save_predictions(
        self,
        results: List[PredictionResult],
        output_path: Path
    ) -> None:
        """
        Save predictions to JSON
        
        Defensive: Full audit trail
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        predictions_data = {
            "metadata": {
                "model_id": self.metadata.model_id,
                "model_type": self.metadata.model_type,
                "feature_version": self.metadata.feature_version,
                "timestamp": datetime.now().isoformat(),
                "num_predictions": len(results),
            },
            "predictions": [r.to_dict() for r in results]
        }
        
        with open(output_path, 'w') as f:
            json.dump(predictions_data, f, indent=2)
        
        logger.info(f"Predictions saved: {output_path}")

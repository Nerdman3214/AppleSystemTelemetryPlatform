"""
ML Model Evaluation & Metrics

Apple-Grade Requirements:
- Precision/Recall (not just accuracy)
- ROC-AUC for classification
- Calibration curves (are probabilities reliable?)
- Feature importance (explainability)
- Defensive validation gates

This is what separates production ML from toy projects.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from loguru import logger
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score,
    auc,
    classification_report,
    confusion_matrix,
    mean_absolute_error,
    mean_squared_error,
    precision_recall_curve,
    r2_score,
    roc_auc_score,
    roc_curve,
)


@dataclass
class ClassificationMetrics:
    """
    Defensive classification metrics container
    
    Apple cares about:
    - Precision (how many predicted positives are correct)
    - Recall (how many actual positives did we find)
    - ROC-AUC (overall discrimination ability)
    - Calibration (are probabilities trustworthy?)
    """
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    roc_auc: float
    confusion_matrix: np.ndarray
    
    # Calibration quality
    calibration_error: float
    
    # Feature importance
    feature_importance: Dict[str, float]
    
    # Metadata
    model_name: str
    dataset_split: str  # "train", "val", or "test"
    
    def to_dict(self) -> Dict:
        """Defensive: Serializable representation"""
        return {
            "accuracy": self.accuracy,
            "precision": self.precision,
            "recall": self.recall,
            "f1_score": self.f1_score,
            "roc_auc": self.roc_auc,
            "calibration_error": self.calibration_error,
            "confusion_matrix": self.confusion_matrix.tolist(),
            "feature_importance": self.feature_importance,
            "model_name": self.model_name,
            "dataset_split": self.dataset_split,
        }
    
    def passes_quality_gates(self, min_precision: float = 0.7, min_recall: float = 0.7, min_roc_auc: float = 0.75) -> bool:
        """
        Defensive validation gates
        
        Apple Interview Answer:
        "We don't deploy models that fail quality gates. If precision or recall
        falls below thresholds, we revert to statistical rules from Phase 3."
        
        Returns:
            True if model meets minimum quality standards
        """
        passes = (
            self.precision >= min_precision and
            self.recall >= min_recall and
            self.roc_auc >= min_roc_auc
        )
        
        if not passes:
            logger.warning(f"Model {self.model_name} failed quality gates:")
            logger.warning(f"  Precision: {self.precision:.3f} (min: {min_precision})")
            logger.warning(f"  Recall: {self.recall:.3f} (min: {min_recall})")
            logger.warning(f"  ROC-AUC: {self.roc_auc:.3f} (min: {min_roc_auc})")
        
        return passes


@dataclass
class RegressionMetrics:
    """Regression metrics for risk scoring"""
    mae: float  # Mean Absolute Error
    mse: float  # Mean Squared Error
    rmse: float
    r2_score: float
    
    feature_importance: Dict[str, float]
    model_name: str
    dataset_split: str
    
    def to_dict(self) -> Dict:
        return {
            "mae": self.mae,
            "mse": self.mse,
            "rmse": self.rmse,
            "r2_score": self.r2_score,
            "feature_importance": self.feature_importance,
            "model_name": self.model_name,
            "dataset_split": self.dataset_split,
        }


class ModelEvaluator:
    """
    Apple-Grade Model Evaluation
    
    Responsibilities:
    1. Compute comprehensive metrics
    2. Generate calibration curves
    3. Extract feature importance
    4. Validate against quality gates
    5. Produce explanatory plots
    
    Defensive:
    - Never assume model is good
    - Validate probabilities are calibrated
    - Require minimum performance standards
    """
    
    def __init__(self, output_dir: Path):
        """
        Args:
            output_dir: Directory for plots and reports
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"ModelEvaluator initialized, outputs to: {self.output_dir}")
    
    def evaluate_classifier(
        self,
        model,
        X: pd.DataFrame,
        y_true: np.ndarray,
        model_name: str,
        dataset_split: str = "test"
    ) -> ClassificationMetrics:
        """
        Comprehensive classification evaluation
        
        Computes:
        - Accuracy, Precision, Recall, F1
        - ROC-AUC
        - Confusion matrix
        - Calibration error
        - Feature importance
        
        Args:
            model: Trained sklearn-compatible model
            X: Feature matrix
            y_true: True labels
            model_name: Name for logging
            dataset_split: "train", "val", or "test"
        
        Returns:
            ClassificationMetrics with all metrics
        """
        logger.info(f"Evaluating classifier: {model_name} on {dataset_split}")
        
        # Get predictions
        y_pred = model.predict(X)
        y_prob = model.predict_proba(X)[:, 1]  # Probability of positive class
        
        # Basic metrics
        accuracy = accuracy_score(y_true, y_pred)
        
        # Classification report (precision, recall, f1 for each class)
        report = classification_report(y_true, y_pred, output_dict=True, zero_division=0)
        precision = report['1']['precision'] if '1' in report else 0.0
        recall = report['1']['recall'] if '1' in report else 0.0
        f1_score = report['1']['f1-score'] if '1' in report else 0.0
        
        # ROC-AUC
        roc_auc = roc_auc_score(y_true, y_prob) if len(np.unique(y_true)) > 1 else 0.0
        
        # Confusion matrix
        cm = confusion_matrix(y_true, y_pred)
        
        # Calibration error (defensive: are probabilities trustworthy?)
        calibration_error = self._compute_calibration_error(y_true, y_prob)
        
        # Feature importance (explainability)
        feature_importance = self._extract_feature_importance(model, X.columns)
        
        # Package metrics
        metrics = ClassificationMetrics(
            accuracy=accuracy,
            precision=precision,
            recall=recall,
            f1_score=f1_score,
            roc_auc=roc_auc,
            confusion_matrix=cm,
            calibration_error=calibration_error,
            feature_importance=feature_importance,
            model_name=model_name,
            dataset_split=dataset_split,
        )
        
        # Log summary
        logger.info(f"  Accuracy:  {accuracy:.3f}")
        logger.info(f"  Precision: {precision:.3f}")
        logger.info(f"  Recall:    {recall:.3f}")
        logger.info(f"  F1:        {f1_score:.3f}")
        logger.info(f"  ROC-AUC:   {roc_auc:.3f}")
        logger.info(f"  Calibration Error: {calibration_error:.3f}")
        
        return metrics
    
    def evaluate_regressor(
        self,
        model,
        X: pd.DataFrame,
        y_true: np.ndarray,
        model_name: str,
        dataset_split: str = "test"
    ) -> RegressionMetrics:
        """
        Comprehensive regression evaluation
        
        Computes:
        - MAE, MSE, RMSE
        - R² score
        - Feature importance
        """
        logger.info(f"Evaluating regressor: {model_name} on {dataset_split}")
        
        y_pred = model.predict(X)
        
        mae = mean_absolute_error(y_true, y_pred)
        mse = mean_squared_error(y_true, y_pred)
        rmse = np.sqrt(mse)
        r2 = r2_score(y_true, y_pred)
        
        feature_importance = self._extract_feature_importance(model, X.columns)
        
        metrics = RegressionMetrics(
            mae=mae,
            mse=mse,
            rmse=rmse,
            r2_score=r2,
            feature_importance=feature_importance,
            model_name=model_name,
            dataset_split=dataset_split,
        )
        
        logger.info(f"  MAE:  {mae:.3f}")
        logger.info(f"  RMSE: {rmse:.3f}")
        logger.info(f"  R²:   {r2:.3f}")
        
        return metrics
    
    def _compute_calibration_error(self, y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
        """
        Compute calibration error (Expected Calibration Error)
        
        Defensive: Are predicted probabilities reliable?
        
        If a model predicts 70% probability, do 70% of those predictions come true?
        
        Returns:
            Calibration error (lower is better, 0 is perfect)
        """
        if len(np.unique(y_true)) < 2:
            return 0.0  # Can't compute calibration for single class
        
        try:
            fraction_of_positives, mean_predicted_value = calibration_curve(
                y_true, y_prob, n_bins=n_bins, strategy='uniform'
            )
            
            # Expected Calibration Error (ECE)
            ece = np.mean(np.abs(fraction_of_positives - mean_predicted_value))
            return ece
        except:
            logger.warning("Failed to compute calibration error")
            return 0.0
    
    def _extract_feature_importance(self, model, feature_names: List[str]) -> Dict[str, float]:
        """
        Extract feature importance from model
        
        Defensive: Different models expose importance differently
        - Tree models: feature_importances_
        - Linear models: coef_
        - Others: return empty dict
        
        Returns:
            Dict mapping feature names to importance scores
        """
        importance_dict = {}
        
        try:
            if hasattr(model, 'feature_importances_'):
                # Tree-based models (RandomForest, XGBoost, LightGBM)
                importances = model.feature_importances_
                importance_dict = {name: float(imp) for name, imp in zip(feature_names, importances)}
                
            elif hasattr(model, 'coef_'):
                # Linear models (LogisticRegression, LinearRegression)
                coef = model.coef_
                if coef.ndim > 1:
                    coef = coef[0]  # For binary classification
                importance_dict = {name: float(abs(c)) for name, c in zip(feature_names, coef)}
            
            else:
                logger.warning(f"Model {type(model)} does not expose feature importance")
        
        except Exception as e:
            logger.error(f"Failed to extract feature importance: {e}")
        
        return importance_dict
    
    def plot_roc_curve(
        self,
        model,
        X: pd.DataFrame,
        y_true: np.ndarray,
        model_name: str,
        save_path: Optional[Path] = None
    ) -> None:
        """
        Plot ROC curve
        
        Apple Interview Point:
        "ROC-AUC shows discrimination ability across all thresholds,
        not just at one decision boundary."
        """
        y_prob = model.predict_proba(X)[:, 1]
        
        fpr, tpr, _ = roc_curve(y_true, y_prob)
        roc_auc = auc(fpr, tpr)
        
        plt.figure(figsize=(8, 6))
        plt.plot(fpr, tpr, label=f'{model_name} (AUC = {roc_auc:.3f})', linewidth=2)
        plt.plot([0, 1], [0, 1], 'k--', label='Random Classifier')
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title(f'ROC Curve - {model_name}')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        if save_path is None:
            save_path = self.output_dir / f"{model_name}_roc_curve.png"
        
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Saved ROC curve: {save_path}")
    
    def plot_precision_recall_curve(
        self,
        model,
        X: pd.DataFrame,
        y_true: np.ndarray,
        model_name: str,
        save_path: Optional[Path] = None
    ) -> None:
        """
        Plot Precision-Recall curve
        
        Apple uses this for imbalanced datasets.
        """
        y_prob = model.predict_proba(X)[:, 1]
        
        precision, recall, _ = precision_recall_curve(y_true, y_prob)
        pr_auc = auc(recall, precision)
        
        plt.figure(figsize=(8, 6))
        plt.plot(recall, precision, label=f'{model_name} (AUC = {pr_auc:.3f})', linewidth=2)
        plt.xlabel('Recall')
        plt.ylabel('Precision')
        plt.title(f'Precision-Recall Curve - {model_name}')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        if save_path is None:
            save_path = self.output_dir / f"{model_name}_pr_curve.png"
        
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Saved PR curve: {save_path}")
    
    def plot_calibration_curve(
        self,
        model,
        X: pd.DataFrame,
        y_true: np.ndarray,
        model_name: str,
        save_path: Optional[Path] = None,
        n_bins: int = 10
    ) -> None:
        """
        Plot calibration curve
        
        Apple Interview Answer:
        "Calibration shows if predicted probabilities are trustworthy.
        Perfect calibration means if we predict 70%, exactly 70% of those are true positives."
        """
        y_prob = model.predict_proba(X)[:, 1]
        
        fraction_of_positives, mean_predicted_value = calibration_curve(
            y_true, y_prob, n_bins=n_bins, strategy='uniform'
        )
        
        plt.figure(figsize=(8, 6))
        plt.plot(mean_predicted_value, fraction_of_positives, 's-', label=model_name, linewidth=2)
        plt.plot([0, 1], [0, 1], 'k--', label='Perfectly Calibrated')
        plt.xlabel('Mean Predicted Probability')
        plt.ylabel('Fraction of Positives')
        plt.title(f'Calibration Curve - {model_name}')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        if save_path is None:
            save_path = self.output_dir / f"{model_name}_calibration_curve.png"
        
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Saved calibration curve: {save_path}")
    
    def plot_feature_importance(
        self,
        feature_importance: Dict[str, float],
        model_name: str,
        top_n: int = 15,
        save_path: Optional[Path] = None
    ) -> None:
        """
        Plot feature importance
        
        Apple Interview Point:
        "Feature importance shows which signals drive predictions.
        This is critical for debugging and trust."
        """
        # Sort by importance
        sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
        top_features = sorted_features[:top_n]
        
        features, importances = zip(*top_features)
        
        plt.figure(figsize=(10, 6))
        plt.barh(range(len(features)), importances)
        plt.yticks(range(len(features)), features)
        plt.xlabel('Importance')
        plt.title(f'Top {top_n} Feature Importances - {model_name}')
        plt.gca().invert_yaxis()  # Highest at top
        plt.grid(True, alpha=0.3, axis='x')
        
        if save_path is None:
            save_path = self.output_dir / f"{model_name}_feature_importance.png"
        
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Saved feature importance: {save_path}")
    
    def plot_confusion_matrix(
        self,
        model,
        X: pd.DataFrame,
        y_true: np.ndarray,
        model_name: str,
        save_path: Optional[Path] = None
    ) -> None:
        """Plot confusion matrix heatmap"""
        y_pred = model.predict(X)
        cm = confusion_matrix(y_true, y_pred)
        
        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues')
        plt.xlabel('Predicted')
        plt.ylabel('True')
        plt.title(f'Confusion Matrix - {model_name}')
        
        if save_path is None:
            save_path = self.output_dir / f"{model_name}_confusion_matrix.png"
        
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Saved confusion matrix: {save_path}")

"""
SHAP Explainability Module

Apple Requirement: "If you can't explain it, it doesn't ship."

SHAP (SHapley Additive exPlanations):
- Model-agnostic explanations
- Global feature importance
- Local per-prediction explanations
- Trustworthy and mathematically grounded

This is what separates production ML from black boxes.
"""

from pathlib import Path
from typing import Dict, List, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from loguru import logger


class SHAPExplainer:
    """
    Apple-Grade Model Explainability
    
    Responsibilities:
    1. Generate SHAP values for predictions
    2. Global feature importance (which features matter most overall)
    3. Local explanations (why this specific prediction?)
    4. Visualization of explanations
    
    Defensive:
    - Works with any sklearn-compatible model
    - Handles missing values gracefully
    - Provides both global and local insights
    
    Apple Interview Answer:
    "We use SHAP values to explain every prediction. SHAP is mathematically 
    grounded in game theory and provides consistent, reliable explanations.
    We can show engineers exactly which features drove a decision."
    """
    
    def __init__(self, model, X_background: pd.DataFrame, model_type: str = "tree"):
        """
        Initialize SHAP explainer
        
        Args:
            model: Trained sklearn-compatible model
            X_background: Background dataset for SHAP (typically training data sample)
            model_type: "tree" for tree models, "linear" for linear, "kernel" for others
        """
        self.model = model
        self.model_type = model_type
        
        logger.info(f"Initializing SHAP explainer (type={model_type})")
        
        # Sample background data if too large (defensive: memory management)
        if len(X_background) > 100:
            logger.info(f"Sampling {len(X_background)} → 100 for SHAP background")
            X_background = X_background.sample(n=100, random_state=42)
        
        # Create explainer based on model type
        if model_type == "tree":
            # Fast explainer for tree-based models (Random Forest, XGBoost)
            self.explainer = shap.TreeExplainer(model)
        elif model_type == "linear":
            # Explainer for linear models (Logistic Regression)
            self.explainer = shap.LinearExplainer(model, X_background)
        else:
            # General explainer (slower but works for any model)
            self.explainer = shap.KernelExplainer(model.predict_proba, X_background)
        
        logger.info("✓ SHAP explainer initialized")
    
    def explain(self, X: pd.DataFrame) -> np.ndarray:
        """
        Compute SHAP values for dataset
        
        Returns:
            SHAP values array (n_samples, n_features)
        """
        logger.info(f"Computing SHAP values for {len(X)} samples...")
        
        try:
            shap_values = self.explainer.shap_values(X)
            
            # Handle multi-class output (take positive class for binary)
            if isinstance(shap_values, list):
                shap_values = shap_values[1]  # Positive class
            
            logger.info(f"✓ SHAP values computed: shape={shap_values.shape}")
            return shap_values
        
        except Exception as e:
            logger.error(f"SHAP computation failed: {e}")
            raise
    
    def get_global_importance(self, X: pd.DataFrame, top_n: int = 15) -> Dict[str, float]:
        """
        Global feature importance using SHAP
        
        Apple Interview Answer:
        "SHAP gives us global feature importance by averaging the absolute
        SHAP values across all predictions. This shows which features
        contribute most to model decisions overall."
        
        Args:
            X: Feature dataset
            top_n: Number of top features to return
        
        Returns:
            Dict mapping feature names to importance scores
        """
        shap_values = self.explain(X)
        
        # Global importance = mean absolute SHAP value per feature
        importance = np.abs(shap_values).mean(axis=0)
        
        # Map to feature names
        feature_importance = {
            feature: float(imp) 
            for feature, imp in zip(X.columns, importance)
        }
        
        # Sort and take top N
        sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
        top_features = dict(sorted_features[:top_n])
        
        logger.info(f"Top {top_n} features by SHAP importance:")
        for i, (feature, imp) in enumerate(sorted_features[:top_n], 1):
            logger.info(f"  {i}. {feature}: {imp:.4f}")
        
        return top_features
    
    def explain_prediction(
        self,
        X_sample: pd.DataFrame,
        sample_idx: int = 0
    ) -> Dict[str, float]:
        """
        Local explanation for a single prediction
        
        Apple Interview Answer:
        "Local SHAP values explain individual predictions. We can show
        exactly which features pushed this prediction toward positive or
        negative, and by how much."
        
        Args:
            X_sample: Feature dataset (can be single row or multiple)
            sample_idx: Index of sample to explain
        
        Returns:
            Dict mapping features to their SHAP contributions
        """
        shap_values = self.explain(X_sample)
        
        # Get SHAP values for specific sample
        local_shap = shap_values[sample_idx]
        
        # Map to features
        explanation = {
            feature: float(shap_val)
            for feature, shap_val in zip(X_sample.columns, local_shap)
        }
        
        # Sort by absolute contribution
        sorted_explanation = sorted(explanation.items(), key=lambda x: abs(x[1]), reverse=True)
        
        logger.info(f"Local explanation for sample {sample_idx}:")
        for feature, contribution in sorted_explanation[:10]:
            direction = "↑" if contribution > 0 else "↓"
            logger.info(f"  {feature}: {contribution:+.4f} {direction}")
        
        return explanation
    
    def plot_summary(
        self,
        X: pd.DataFrame,
        save_path: Optional[Path] = None,
        max_display: int = 15
    ) -> None:
        """
        SHAP summary plot (global feature importance with distribution)
        
        Shows:
        - Which features are most important
        - How feature values affect predictions
        - Distribution of impacts
        """
        shap_values = self.explain(X)
        
        plt.figure(figsize=(10, 8))
        shap.summary_plot(shap_values, X, max_display=max_display, show=False)
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Saved SHAP summary plot: {save_path}")
        
        plt.close()
    
    def plot_waterfall(
        self,
        X_sample: pd.DataFrame,
        sample_idx: int = 0,
        save_path: Optional[Path] = None
    ) -> None:
        """
        SHAP waterfall plot (local explanation visualization)
        
        Shows:
        - Base value (model's average prediction)
        - How each feature pushes prediction up or down
        - Final prediction value
        
        Apple loves this - shows decision logic clearly.
        """
        shap_values = self.explain(X_sample)
        
        # Get expected value (base value)
        expected_value = self.explainer.expected_value
        if isinstance(expected_value, np.ndarray):
            expected_value = expected_value[1]  # Positive class
        
        plt.figure(figsize=(10, 6))
        shap.waterfall_plot(
            shap.Explanation(
                values=shap_values[sample_idx],
                base_values=expected_value,
                data=X_sample.iloc[sample_idx].values,
                feature_names=X_sample.columns.tolist()
            ),
            show=False
        )
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Saved SHAP waterfall plot: {save_path}")
        
        plt.close()
    
    def plot_force(
        self,
        X_sample: pd.DataFrame,
        sample_idx: int = 0,
        save_path: Optional[Path] = None
    ) -> None:
        """
        SHAP force plot (interactive visualization of prediction)
        
        Shows:
        - Features pushing prediction higher (red)
        - Features pushing prediction lower (blue)
        - Magnitude of each contribution
        """
        shap_values = self.explain(X_sample)
        
        expected_value = self.explainer.expected_value
        if isinstance(expected_value, np.ndarray):
            expected_value = expected_value[1]
        
        # Force plot
        shap.force_plot(
            expected_value,
            shap_values[sample_idx],
            X_sample.iloc[sample_idx],
            matplotlib=True,
            show=False
        )
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Saved SHAP force plot: {save_path}")
        
        plt.close()
    
    def plot_dependence(
        self,
        X: pd.DataFrame,
        feature_name: str,
        save_path: Optional[Path] = None
    ) -> None:
        """
        SHAP dependence plot (how one feature affects predictions)
        
        Shows:
        - Relationship between feature value and SHAP value
        - Interaction effects with other features
        
        Apple Interview Answer:
        "Dependence plots show if relationships are linear or non-linear,
        and reveal interaction effects between features."
        """
        shap_values = self.explain(X)
        
        plt.figure(figsize=(10, 6))
        shap.dependence_plot(
            feature_name,
            shap_values,
            X,
            show=False
        )
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Saved SHAP dependence plot: {save_path}")
        
        plt.close()

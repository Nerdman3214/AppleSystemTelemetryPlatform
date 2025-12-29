"""
Data Drift Detection Module

Apple Requirement: "Models degrade over time. Monitor and alert."

Drift Types:
1. Feature Drift: Input distribution changes
2. Label Drift: Target distribution changes
3. Concept Drift: Relationship between features and labels changes

Defensive:
- Statistical tests (Kolmogorov-Smirnov, Chi-Square)
- Distribution comparison
- Alert thresholds
- Automatic retraining triggers
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from loguru import logger
from scipy.stats import chisquare, ks_2samp


@dataclass
class DriftReport:
    """
    Defensive drift detection report
    
    Contains:
    - Which features drifted
    - Severity of drift
    - Statistical test p-values
    - Recommendation (retrain or not)
    """
    timestamp: str
    features_drifted: List[str]
    drift_scores: Dict[str, float]
    p_values: Dict[str, float]
    recommendation: str
    requires_retraining: bool
    
    def to_dict(self) -> Dict:
        return {
            "timestamp": self.timestamp,
            "features_drifted": self.features_drifted,
            "drift_scores": self.drift_scores,
            "p_values": self.p_values,
            "recommendation": self.recommendation,
            "requires_retraining": self.requires_retraining,
        }


class DriftDetector:
    """
    Apple-Grade Drift Detection
    
    Responsibilities:
    1. Compare current data distribution to baseline (training data)
    2. Detect statistically significant drift
    3. Alert when drift exceeds thresholds
    4. Recommend retraining
    
    Defensive:
    - Statistical significance testing
    - Multiple drift metrics
    - Configurable thresholds
    - Full audit trail
    
    Apple Interview Answer:
    "We monitor feature distributions continuously. If input data drifts
    significantly from training distribution, model performance degrades.
    We use Kolmogorov-Smirnov test for continuous features and detect
    drift before it impacts production."
    """
    
    def __init__(
        self,
        baseline_data: pd.DataFrame,
        drift_threshold: float = 0.05,
        alert_threshold: float = 0.01
    ):
        """
        Initialize drift detector with baseline distribution
        
        Args:
            baseline_data: Training data distribution (reference)
            drift_threshold: p-value threshold for drift warning (0.05)
            alert_threshold: p-value threshold for critical drift (0.01)
        """
        self.baseline_data = baseline_data
        self.drift_threshold = drift_threshold
        self.alert_threshold = alert_threshold
        
        # Compute baseline statistics
        self.baseline_stats = self._compute_statistics(baseline_data)
        
        logger.info(f"DriftDetector initialized:")
        logger.info(f"  Baseline samples: {len(baseline_data)}")
        logger.info(f"  Features: {len(baseline_data.columns)}")
        logger.info(f"  Drift threshold: {drift_threshold}")
        logger.info(f"  Alert threshold: {alert_threshold}")
    
    def _compute_statistics(self, data: pd.DataFrame) -> Dict[str, Dict]:
        """
        Compute distribution statistics for each feature
        
        Returns:
            Dict mapping feature names to statistics
        """
        stats = {}
        
        for col in data.columns:
            col_data = data[col].dropna()
            
            stats[col] = {
                "mean": float(col_data.mean()),
                "std": float(col_data.std()),
                "min": float(col_data.min()),
                "max": float(col_data.max()),
                "median": float(col_data.median()),
                "q25": float(col_data.quantile(0.25)),
                "q75": float(col_data.quantile(0.75)),
            }
        
        return stats
    
    def detect_drift(
        self,
        current_data: pd.DataFrame,
        method: str = "ks_test"
    ) -> DriftReport:
        """
        Detect drift between baseline and current data
        
        Defensive:
        - Uses statistical tests (not just mean/std comparison)
        - Handles missing values
        - Reports both p-values and drift scores
        
        Args:
            current_data: Current production data
            method: "ks_test" (Kolmogorov-Smirnov) or "chi_square"
        
        Returns:
            DriftReport with detected drift
        """
        logger.info(f"Detecting drift using {method}...")
        logger.info(f"  Baseline: {len(self.baseline_data)} samples")
        logger.info(f"  Current:  {len(current_data)} samples")
        
        features_drifted = []
        drift_scores = {}
        p_values = {}
        
        for feature in self.baseline_data.columns:
            if feature not in current_data.columns:
                logger.warning(f"Feature {feature} missing in current data")
                continue
            
            baseline_values = self.baseline_data[feature].dropna()
            current_values = current_data[feature].dropna()
            
            if len(baseline_values) == 0 or len(current_values) == 0:
                logger.warning(f"Insufficient data for {feature}")
                continue
            
            # Compute drift
            if method == "ks_test":
                # Kolmogorov-Smirnov test (continuous distributions)
                statistic, p_value = ks_2samp(baseline_values, current_values)
                drift_score = statistic  # KS statistic in [0, 1]
            
            elif method == "chi_square":
                # Chi-square test (categorical/binned)
                # Bin continuous data
                bins = 10
                baseline_hist, _ = np.histogram(baseline_values, bins=bins)
                current_hist, _ = np.histogram(current_values, bins=bins)
                
                # Avoid division by zero
                baseline_hist = baseline_hist + 1
                current_hist = current_hist + 1
                
                statistic, p_value = chisquare(current_hist, baseline_hist)
                drift_score = statistic / len(current_values)  # Normalized
            
            else:
                raise ValueError(f"Unknown drift detection method: {method}")
            
            drift_scores[feature] = float(drift_score)
            p_values[feature] = float(p_value)
            
            # Check if drift is significant
            if p_value < self.drift_threshold:
                features_drifted.append(feature)
                
                severity = "CRITICAL" if p_value < self.alert_threshold else "WARNING"
                logger.warning(f"  [{severity}] {feature}: p={p_value:.4f}, score={drift_score:.4f}")
        
        # Determine if retraining is needed
        critical_drift_count = sum(1 for p in p_values.values() if p < self.alert_threshold)
        requires_retraining = critical_drift_count > 0
        
        if requires_retraining:
            recommendation = f"RETRAIN: {critical_drift_count} features show critical drift"
        elif features_drifted:
            recommendation = f"MONITOR: {len(features_drifted)} features show moderate drift"
        else:
            recommendation = "OK: No significant drift detected"
        
        report = DriftReport(
            timestamp=datetime.now().isoformat(),
            features_drifted=features_drifted,
            drift_scores=drift_scores,
            p_values=p_values,
            recommendation=recommendation,
            requires_retraining=requires_retraining,
        )
        
        logger.info(f"\nDrift Detection Summary:")
        logger.info(f"  Features drifted: {len(features_drifted)}/{len(self.baseline_data.columns)}")
        logger.info(f"  Recommendation: {recommendation}")
        
        return report
    
    def save_report(self, report: DriftReport, output_path: Path) -> None:
        """Save drift report to JSON"""
        import json
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(report.to_dict(), f, indent=2)
        
        logger.info(f"Drift report saved: {output_path}")
    
    def plot_feature_distributions(
        self,
        current_data: pd.DataFrame,
        feature_name: str,
        save_path: Optional[Path] = None
    ) -> None:
        """
        Plot baseline vs current distribution for a feature
        
        Visual drift detection
        """
        import matplotlib.pyplot as plt
        
        baseline_values = self.baseline_data[feature_name].dropna()
        current_values = current_data[feature_name].dropna()
        
        plt.figure(figsize=(10, 6))
        
        # Histograms
        plt.hist(baseline_values, bins=30, alpha=0.5, label='Baseline (Training)', density=True)
        plt.hist(current_values, bins=30, alpha=0.5, label='Current (Production)', density=True)
        
        plt.xlabel(feature_name)
        plt.ylabel('Density')
        plt.title(f'Distribution Comparison: {feature_name}')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # Add statistics
        baseline_mean = baseline_values.mean()
        current_mean = current_values.mean()
        plt.axvline(baseline_mean, color='blue', linestyle='--', alpha=0.7, label=f'Baseline μ={baseline_mean:.2f}')
        plt.axvline(current_mean, color='orange', linestyle='--', alpha=0.7, label=f'Current μ={current_mean:.2f}')
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Saved distribution plot: {save_path}")
        
        plt.close()

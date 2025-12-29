#!/usr/bin/env python3
"""
Offline Inference Runner

Called by Java MLInferenceService to generate predictions.

Usage:
    python run_inference.py \\
        --model-id <model_id> \\
        --feature-date <YYYY-MM-DD> \\
        --check-drift <true|false> \\
        --include-shap <true|false>

Output:
    JSON array of PredictionResult objects to stdout

Defensive:
- Validates model exists
- Validates features exist
- Handles missing values
- Returns structured JSON
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
from loguru import logger

from ml.inference import OfflineInferenceEngine
from ml.model_registry import ModelRegistry


def load_features(feature_date: str, features_dir: str = "python/data/features") -> pd.DataFrame:
    """
    Load features from Phase 3 feature store
    
    Args:
        feature_date: YYYY-MM-DD
        features_dir: Feature store directory
    
    Returns:
        DataFrame with features
    """
    features_path = Path(features_dir) / feature_date
    
    if not features_path.exists():
        logger.error(f"Features not found for date: {feature_date}")
        sys.exit(1)
    
    # Load all feature JSON files
    features_list = []
    
    for feature_file in features_path.glob("*.json"):
        with open(feature_file, 'r') as f:
            feature_data = json.load(f)
            
            # Extract windowed features
            if "windowed_features" in feature_data:
                features_list.append(feature_data["windowed_features"])
    
    if not features_list:
        logger.error(f"No feature files found in {features_path}")
        sys.exit(1)
    
    df = pd.DataFrame(features_list)
    
    logger.info(f"Loaded {len(df)} feature records from {feature_date}")
    
    return df


def main():
    parser = argparse.ArgumentParser(description="Run offline ML inference")
    
    parser.add_argument("--model-id", required=True, help="Model ID to use")
    parser.add_argument("--feature-date", required=True, help="Feature date (YYYY-MM-DD)")
    parser.add_argument("--check-drift", default="true", help="Check for drift")
    parser.add_argument("--include-shap", default="true", help="Include SHAP explanations")
    parser.add_argument("--registry-dir", default="python/models", help="Model registry directory")
    parser.add_argument("--features-dir", default="python/data/features", help="Features directory")
    
    args = parser.parse_args()
    
    # Parse boolean flags
    check_drift = args.check_drift.lower() == "true"
    include_shap = args.include_shap.lower() == "true"
    
    logger.info(f"Running inference:")
    logger.info(f"  Model ID: {args.model_id}")
    logger.info(f"  Feature date: {args.feature_date}")
    logger.info(f"  Check drift: {check_drift}")
    logger.info(f"  Include SHAP: {include_shap}")
    
    try:
        # Step 1: Load features
        X = load_features(args.feature_date, args.features_dir)
        
        # Step 2: Initialize inference engine
        registry = ModelRegistry(registry_dir=args.registry_dir)
        engine = OfflineInferenceEngine(registry)
        
        # Step 3: Load model
        engine.load_model(model_id=args.model_id)
        
        # Step 4: Initialize explainer and drift detector
        if include_shap:
            # Use same data as background (ideally would use training data)
            engine.initialize_explainer(X.head(100))  # Sample for efficiency
        
        if check_drift:
            # Use same data as baseline (ideally would use training data)
            engine.initialize_drift_detector(X)
        
        # Step 5: Run inference
        predictions = engine.predict(
            X=X,
            check_drift=check_drift,
            explain=include_shap
        )
        
        # Step 6: Convert to JSON
        predictions_json = [p.to_dict() for p in predictions]
        
        # Output to stdout (Java will parse this)
        print(json.dumps(predictions_json, indent=2))
        
        logger.info("Inference complete")
        
    except Exception as e:
        logger.error(f"Inference failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

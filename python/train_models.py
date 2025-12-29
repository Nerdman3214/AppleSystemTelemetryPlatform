#!/usr/bin/env python3
"""
ML Training Pipeline - Apple-Grade Defensive ML

This script demonstrates:
1. Time-aware data preparation (NO shuffle)
2. Multiple model training (Logistic Regression, Random Forest, XGBoost)
3. Comprehensive evaluation (Precision/Recall, ROC-AUC, Calibration)
4. Quality gates (reject bad models)
5. Model registry (versioned storage)
6. Feature importance (explainability)

Apple Interview Answer:
"This is an offline training pipeline with defensive validation gates.
We train multiple models, evaluate comprehensively, and only deploy models
that pass quality thresholds. If all models fail, we fall back to Phase 3
statistical rules."
"""

import argparse
from pathlib import Path

from loguru import logger
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier

# Phase 4 ML components
from ml.data_preparation import MLDataPreparation
from ml.evaluation import ModelEvaluator
from ml.model_registry import ModelRegistry


def train_classification_models(
    feature_store_path: Path,
    model_registry_path: Path,
    output_dir: Path,
    author: str = "system"
):
    """
    End-to-end classification training pipeline
    
    Steps:
    1. Prepare dataset (time-aware split)
    2. Train multiple models
    3. Evaluate with comprehensive metrics
    4. Apply quality gates
    5. Register passing models
    6. Generate explanatory plots
    """
    logger.info("=" * 80)
    logger.info("PHASE 4: ML TRAINING PIPELINE")
    logger.info("=" * 80)
    
    # =========================================================================
    # Step 1: Data Preparation (Time-Aware)
    # =========================================================================
    logger.info("\n[Step 1] Preparing dataset...")
    
    data_prep = MLDataPreparation(
        feature_store_path=feature_store_path,
        train_ratio=0.6,
        val_ratio=0.2,
        test_ratio=0.2
    )
    
    try:
        dataset = data_prep.prepare_classification_dataset()
    except ValueError as e:
        logger.error(f"Failed to prepare dataset: {e}")
        logger.error("Make sure you have run Phase 3 analytics to generate features!")
        return
    
    logger.info(f"✓ Dataset prepared:")
    logger.info(f"  Train: {len(dataset.X_train)} samples")
    logger.info(f"  Val:   {len(dataset.X_val)} samples")
    logger.info(f"  Test:  {len(dataset.X_test)} samples")
    logger.info(f"  Features: {len(dataset.feature_names)}")
    
    # Check class balance
    train_positive = sum(dataset.y_train)
    logger.info(f"  Train class balance: {train_positive}/{len(dataset.y_train)} positive ({train_positive/len(dataset.y_train)*100:.1f}%)")
    
    # =========================================================================
    # Step 2: Model Training
    # =========================================================================
    logger.info("\n[Step 2] Training models...")
    
    # Apple-Approved Models (interpretable, production-ready)
    models = {
        "logistic_regression": LogisticRegression(
            max_iter=1000,
            random_state=42,
            class_weight='balanced'  # Defensive: handle imbalance
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            class_weight='balanced',
            n_jobs=-1
        ),
        "xgboost": XGBClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            random_state=42,
            eval_metric='logloss',
            use_label_encoder=False
        ),
    }
    
    trained_models = {}
    
    for model_name, model in models.items():
        logger.info(f"\nTraining {model_name}...")
        
        try:
            model.fit(dataset.X_train, dataset.y_train)
            trained_models[model_name] = model
            logger.info(f"  ✓ {model_name} trained successfully")
        except Exception as e:
            logger.error(f"  ✗ {model_name} training failed: {e}")
    
    if not trained_models:
        logger.error("No models trained successfully!")
        return
    
    # =========================================================================
    # Step 3: Model Evaluation
    # =========================================================================
    logger.info("\n[Step 3] Evaluating models...")
    
    evaluator = ModelEvaluator(output_dir=output_dir)
    registry = ModelRegistry(registry_path=model_registry_path)
    
    all_metrics = {}
    
    for model_name, model in trained_models.items():
        logger.info(f"\nEvaluating {model_name}...")
        
        # Evaluate on validation set
        val_metrics = evaluator.evaluate_classifier(
            model=model,
            X=dataset.X_val,
            y_true=dataset.y_val,
            model_name=model_name,
            dataset_split="validation"
        )
        
        # Evaluate on test set
        test_metrics = evaluator.evaluate_classifier(
            model=model,
            X=dataset.X_test,
            y_true=dataset.y_test,
            model_name=model_name,
            dataset_split="test"
        )
        
        all_metrics[model_name] = {
            "val": val_metrics,
            "test": test_metrics
        }
        
        # =====================================================================
        # Step 4: Quality Gates (Defensive)
        # =====================================================================
        logger.info(f"\n[Quality Gates] {model_name}")
        
        passes_gates = test_metrics.passes_quality_gates(
            min_precision=0.7,
            min_recall=0.7,
            min_roc_auc=0.75
        )
        
        if passes_gates:
            logger.info(f"  ✓ {model_name} PASSES quality gates")
        else:
            logger.warning(f"  ✗ {model_name} FAILS quality gates")
            logger.warning("  → Would NOT deploy to production")
            logger.warning("  → Fallback to Phase 3 statistical rules")
        
        # =====================================================================
        # Step 5: Model Registration
        # =====================================================================
        logger.info(f"\n[Registration] {model_name}")
        
        metadata = registry.register_model(
            model=model,
            model_name=model_name,
            model_type=model_name,
            problem_type="classification",
            feature_version=dataset.feature_version,
            dataset_version="1.0.0",
            metrics=test_metrics.to_dict(),
            feature_names=dataset.feature_names,
            train_size=len(dataset.X_train),
            val_size=len(dataset.X_val),
            test_size=len(dataset.X_test),
            author=author,
            passes_quality_gates=passes_gates
        )
        
        logger.info(f"  ✓ Model registered: {metadata.model_id}")
        
        # =====================================================================
        # Step 6: Generate Plots (Explainability)
        # =====================================================================
        logger.info(f"\n[Plots] Generating visualizations for {model_name}...")
        
        try:
            # ROC Curve
            evaluator.plot_roc_curve(
                model=model,
                X=dataset.X_test,
                y_true=dataset.y_test,
                model_name=model_name
            )
            
            # Precision-Recall Curve
            evaluator.plot_precision_recall_curve(
                model=model,
                X=dataset.X_test,
                y_true=dataset.y_test,
                model_name=model_name
            )
            
            # Calibration Curve
            evaluator.plot_calibration_curve(
                model=model,
                X=dataset.X_test,
                y_true=dataset.y_test,
                model_name=model_name
            )
            
            # Feature Importance
            evaluator.plot_feature_importance(
                feature_importance=test_metrics.feature_importance,
                model_name=model_name,
                top_n=15
            )
            
            # Confusion Matrix
            evaluator.plot_confusion_matrix(
                model=model,
                X=dataset.X_test,
                y_true=dataset.y_test,
                model_name=model_name
            )
            
            logger.info(f"  ✓ Plots saved to: {output_dir}")
            
        except Exception as e:
            logger.error(f"  ✗ Plot generation failed: {e}")
    
    # =========================================================================
    # Step 7: Summary Report
    # =========================================================================
    logger.info("\n" + "=" * 80)
    logger.info("TRAINING SUMMARY")
    logger.info("=" * 80)
    
    logger.info("\nTest Set Performance:")
    logger.info("-" * 80)
    logger.info(f"{'Model':<20} {'Precision':<12} {'Recall':<12} {'F1':<12} {'ROC-AUC':<12} {'Gates':<10}")
    logger.info("-" * 80)
    
    for model_name, metrics_dict in all_metrics.items():
        test_m = metrics_dict["test"]
        gates = "PASS" if test_m.passes_quality_gates() else "FAIL"
        
        logger.info(
            f"{model_name:<20} "
            f"{test_m.precision:<12.3f} "
            f"{test_m.recall:<12.3f} "
            f"{test_m.f1_score:<12.3f} "
            f"{test_m.roc_auc:<12.3f} "
            f"{gates:<10}"
        )
    
    logger.info("-" * 80)
    
    # Find best model
    best_model_id = registry.get_best_model(
        problem_type="classification",
        metric="roc_auc",
        passes_gates_only=True
    )
    
    if best_model_id:
        logger.info(f"\n✓ Best model (by ROC-AUC): {best_model_id}")
    else:
        logger.warning("\n✗ No models pass quality gates!")
        logger.warning("→ Recommendation: Use Phase 3 statistical rules")
    
    logger.info("\n" + "=" * 80)
    logger.info("Training complete!")
    logger.info(f"Models saved to: {model_registry_path}")
    logger.info(f"Plots saved to: {output_dir}")
    logger.info("=" * 80)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Train ML models for telemetry platform")
    parser.add_argument(
        "--feature-store",
        type=Path,
        default=Path("python/data/features"),
        help="Path to Phase 3 feature store"
    )
    parser.add_argument(
        "--model-registry",
        type=Path,
        default=Path("python/models"),
        help="Path for model registry"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("python/ml_outputs"),
        help="Output directory for plots"
    )
    parser.add_argument(
        "--author",
        type=str,
        default="system",
        help="Author name for model metadata"
    )
    
    args = parser.parse_args()
    
    # Configure logging
    logger.add("python/logs/ml_training_{time}.log", rotation="10 MB")
    
    # Run training pipeline
    train_classification_models(
        feature_store_path=args.feature_store,
        model_registry_path=args.model_registry,
        output_dir=args.output,
        author=args.author
    )


if __name__ == "__main__":
    main()

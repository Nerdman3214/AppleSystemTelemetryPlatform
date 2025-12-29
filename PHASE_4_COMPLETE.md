# Phase 4 ML System - COMPLETE ✅

## Overview

Phase 4 adds **Apple-caliber ML capabilities** with defensive practices:
- ✅ Offline training only (NO real-time learning)
- ✅ Explainability first (SHAP for every prediction)
- ✅ Quality gates (models must pass metrics thresholds)
- ✅ Drift detection (alerts when distribution shifts)
- ✅ Versioned model registry (NO "latest_model.pkl")
- ✅ Java integration (read-only access, orchestration)

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Phase 4 ML Pipeline                        │
└─────────────────────────────────────────────────────────────────┘

Feature Store (Phase 3)
   ↓
┌──────────────────┐
│ Data Preparation │  ← Time-aware splits (NO random shuffle)
└──────────────────┘
   ↓
┌──────────────────┐
│ Model Training   │  ← LogReg, RandomForest, XGBoost
└──────────────────┘
   ↓
┌──────────────────┐
│ Evaluation       │  ← Quality gates (precision/recall/ROC-AUC)
└──────────────────┘
   ↓
   Pass? ──NO──→ [Reject Model]
   ↓ YES
┌──────────────────┐
│ Model Registry   │  ← Versioned storage with metadata
└──────────────────┘
   ↓
┌──────────────────┐
│ Inference Engine │  ← Load model → Predict → SHAP → Drift
└──────────────────┘
   ↓
┌──────────────────┐
│ Java REST API    │  ← Read-only access, orchestration
└──────────────────┘
```

---

## Components Implemented

### 1. Data Preparation (`python/ml/data_preparation.py`)
- **MLDataPreparation** class
- Time-aware splits (60/20/20 train/val/test)
- **NO random shuffle** - preserves temporal order
- Label creation from Phase 3 anomaly detection
- Defensive: Validates date ordering, checks for leakage

**Interview Answer:**
*"We use time-aware splits to prevent data leakage. In telemetry, future data cannot predict the past. Random shuffle would leak future information into training, causing overfitting."*

---

### 2. Training Pipeline (`python/train_models.py`)
- Trains 3 models: Logistic Regression, Random Forest, XGBoost
- Class balancing with `class_weight='balanced'`
- Generates 5 plots per model (ROC, PR, calibration, feature importance, confusion matrix)
- Quality gate enforcement per model
- Safe fallback recommendation if all models fail

**Interview Answer:**
*"We train simple interpretable models first (LogReg) before complex ones (XGBoost). Each model must pass quality gates. If all fail, we fall back to Phase 3 statistical rules."*

---

### 3. Evaluation (`python/ml/evaluation.py`)
- **ClassificationMetrics** dataclass with precision, recall, F1, ROC-AUC
- **Quality gates:**
  - Precision ≥ 0.7
  - Recall ≥ 0.7
  - ROC-AUC ≥ 0.75
- Calibration error (ECE) to validate probability trustworthiness
- Feature importance ranking
- Comprehensive visualizations

**Interview Answer:**
*"Quality gates prevent bad models from shipping. We check precision/recall (is the model useful?), ROC-AUC (is it better than random?), and calibration error (are the probabilities trustworthy?)."*

---

### 4. Model Registry (`python/ml/model_registry.py`)
- **Versioned storage:** `{model_id}.pkl` and `{model_id}.metadata.json`
- Model ID = SHA256 hash of model binary
- Metadata includes:
  - Training date, author
  - Feature version, dataset version
  - Quality metrics (precision, recall, ROC-AUC)
  - Passes quality gates flag
- Atomic save with temp+rename
- Compare models by metrics

**Interview Answer:**
*"Every model is versioned by hash, not 'latest_model.pkl'. This ensures reproducibility. If a model is deployed and we need to debug, we can load the exact model that was used, with full metadata."*

---

### 5. SHAP Explainability (`python/ml/explainability.py`)
- **SHAPExplainer** class
- Supports TreeExplainer (tree models), LinearExplainer (linear models), KernelExplainer (fallback)
- **Global explanations:** Mean absolute SHAP for feature importance
- **Local explanations:** SHAP values per prediction
- Visualizations: summary plot, waterfall plot, force plot, dependence plot

**Interview Answer:**
*"SHAP is mathematically grounded in game theory - it's the only method with consistency guarantees. We use it for global importance (which features matter overall?) and local explanations (why did this specific prediction happen?)."*

---

### 6. Drift Detection (`python/ml/drift_detection.py`)
- **DriftDetector** class
- Statistical tests:
  - Kolmogorov-Smirnov test for continuous features
  - Chi-square test for categorical features
- Configurable thresholds (drift_threshold=0.05, alert_threshold=0.01)
- **DriftReport** with `requires_retraining` flag
- Distribution visualization

**Interview Answer:**
*"Drift detection alerts when production data shifts from training data. We use statistical tests to quantify this. If p-value < 0.05, we alert. If p-value < 0.01, we recommend retraining."*

---

### 7. Offline Inference Engine (`python/ml/inference.py`)
- **OfflineInferenceEngine** class
- Pipeline:
  1. Load versioned model from registry
  2. Validate input features
  3. Check for drift (optional)
  4. Generate predictions
  5. Compute SHAP explanations (optional)
  6. Assign confidence levels (high/medium/low)
- **PredictionResult** dataclass with:
  - Prediction, probability, risk_score
  - SHAP values and top contributing features
  - Drift warning
  - Model metadata

**Interview Answer:**
*"Inference is offline only. We load a specific versioned model, validate inputs, check for drift, predict, and explain. If drift is detected, we warn but still predict - falling back to Phase 3 rules if confidence is too low."*

---

### 8. Java ML Integration

#### DTOs
- **PredictionRequestDTO:** Feature date, model ID, flags for drift/SHAP
- **PredictionResultDTO:** Prediction, confidence, SHAP values, drift warning, metadata
- **ModelMetadataDTO:** Model type, quality metrics, training date, author

#### Service
- **MLInferenceService.java:**
  - `listModels()` - Read-only access to model registry
  - `getModelMetadata()` - Get specific model info
  - `runInference()` - Call Python inference subprocess
  - `getBestModel()` - Select best model by ROC-AUC

#### REST Endpoints
- `GET /api/v1/ml/models` - List models
- `GET /api/v1/ml/models/{modelId}` - Get model metadata
- `POST /api/v1/ml/predict` - Run inference
- `GET /api/v1/ml/best-model` - Get best model ID

#### Python Script
- **run_inference.py:**
  - Loads features from Phase 3 feature store
  - Loads model from registry
  - Runs inference with drift and SHAP
  - Outputs JSON to stdout (Java parses)

**Interview Answer:**
*"Java orchestrates, Python computes. Java reads feature store, calls Python subprocess with model ID, gets JSON predictions back. Java has read-only access to models - it never trains or modifies them."*

---

## Configuration

**application.yml:**
```yaml
ml:
  python:
    executable: python3
  inference:
    script: python/run_inference.py
  model:
    registry:
      dir: python/models
  timeout:
    seconds: 600
```

---

## Usage

### 1. Train Models
```bash
cd python
python train_models.py
```

Output:
- Models saved in `python/models/`
- Plots saved in `python/plots/ml/`
- Training summary printed to console

### 2. Run Inference via Java API

**List models:**
```bash
curl http://localhost:8080/api/v1/ml/models
```

**Get best model:**
```bash
curl http://localhost:8080/api/v1/ml/best-model
```

**Run prediction:**
```bash
curl -X POST http://localhost:8080/api/v1/ml/predict \
  -H "Content-Type: application/json" \
  -d '{
    "feature_date": "2024-01-01",
    "model_id": "abc123...",
    "check_drift": true,
    "include_shap": true
  }'
```

---

## Defensive Guarantees

1. **Offline Training Only**
   - Models are trained offline on historical data
   - NO real-time learning or online updates
   - Production uses frozen models

2. **Time-Aware Validation**
   - NO random shuffle in train/test split
   - Validation set is chronologically after training
   - Test set is chronologically after validation

3. **Quality Gates**
   - Minimum precision, recall, ROC-AUC thresholds
   - Models that fail gates are NOT registered
   - Fallback to Phase 3 statistical rules

4. **Explainability**
   - SHAP for every prediction
   - Global feature importance
   - Local explanations for debugging

5. **Drift Detection**
   - Statistical tests for distribution shift
   - Alerts when production data drifts
   - Recommendations for retraining

6. **Versioned Registry**
   - Every model has unique hash ID
   - Metadata includes training date, author, metrics
   - NO "latest_model.pkl" - explicit versioning

7. **Java Separation**
   - Java has read-only access to models
   - Java orchestrates, Python computes
   - Java never trains or modifies models

---

## Interview Talking Points

### Why Offline Training?
*"Real-time learning can amplify bad data or adversarial inputs. Offline training allows us to curate datasets, validate quality, and thoroughly test models before deployment."*

### Why NO Random Shuffle?
*"In time-series telemetry, random shuffle leaks future information into training. We split chronologically to simulate production: train on past, validate on recent past, test on near-present."*

### Why Quality Gates?
*"Quality gates prevent shipping bad models. If precision/recall are too low, the model isn't useful. If ROC-AUC is near 0.5, it's no better than random guessing."*

### Why SHAP?
*"SHAP has mathematical guarantees from game theory. It's the only explanation method with consistency and local accuracy properties. This is critical for debugging and trust."*

### Why Drift Detection?
*"Models degrade when production data shifts from training data. Drift detection quantifies this with statistical tests, allowing us to retrain proactively rather than waiting for incidents."*

### Why Java Doesn't Do ML?
*"Separation of concerns. Java is the orchestration layer for production services. Python is the research/ML layer. Java reads features, calls Python, displays results. This keeps ML complexity isolated."*

---

## Phase 4 Complete ✅

**All 10 tasks completed:**

1. ✅ ML dependencies (requirements.txt)
2. ✅ Data preparation (time-aware splits)
3. ✅ Training pipeline (LogReg, RF, XGBoost)
4. ✅ Evaluation metrics
5. ✅ SHAP explainability
6. ✅ Model registry
7. ✅ Drift detection
8. ✅ Quality gates
9. ✅ Offline inference engine
10. ✅ Java ML integration

---

## Next Steps

1. **Run Training:**
   ```bash
   cd python
   python train_models.py
   ```

2. **Start Java Service:**
   ```bash
   cd telemetry-service
   ./mvnw spring-boot:run
   ```

3. **Test ML API:**
   ```bash
   # List models
   curl http://localhost:8080/api/v1/ml/models
   
   # Get best model
   curl http://localhost:8080/api/v1/ml/best-model
   
   # Run inference
   curl -X POST http://localhost:8080/api/v1/ml/predict \
     -H "Content-Type: application/json" \
     -d '{"feature_date": "2024-01-01", "model_id": "<model_id>"}'
   ```

4. **Monitor Drift:**
   - Check `drift_detected` flag in prediction results
   - Review `drift_warning` messages
   - Retrain when `requires_retraining=true`

---

## File Summary

**Python ML Components:**
- `python/ml/data_preparation.py` (400 lines)
- `python/ml/evaluation.py` (450 lines)
- `python/ml/model_registry.py` (350 lines)
- `python/ml/explainability.py` (350 lines)
- `python/ml/drift_detection.py` (300 lines)
- `python/ml/inference.py` (350 lines)
- `python/train_models.py` (300 lines)
- `python/run_inference.py` (150 lines)

**Java ML Components:**
- `MLInferenceService.java` (250 lines)
- `PredictionRequestDTO.java` (80 lines)
- `PredictionResultDTO.java` (180 lines)
- `ModelMetadataDTO.java` (120 lines)
- `TelemetryController.java` (updated with ML endpoints)

**Configuration:**
- `application.yml` (updated with ML config)
- `requirements.txt` (updated with ML stack)

**Total: ~2,650 lines of production-grade ML code**

---

**Phase 4 Status: 100% COMPLETE** ✅

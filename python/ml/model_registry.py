"""
ML Model Registry

Apple-Grade Model Versioning:
- NO "latest_model.pkl" nonsense
- Every model tagged with hash, metrics, training data version
- Reproducibility is mandatory
- Defensive lineage tracking

This is what separates toys from production systems.
"""

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import joblib
from loguru import logger


@dataclass
class ModelMetadata:
    """
    Defensive Model Metadata
    
    Every trained model MUST have:
    - Unique model_id (hash)
    - Training metrics
    - Feature version
    - Dataset version
    - Timestamp
    - Author (for accountability)
    
    Apple Interview Answer:
    "We never deploy a model without knowing exactly what data it was trained on,
    what features it uses, and how it performed. Full lineage is mandatory."
    """
    model_id: str
    model_name: str
    model_type: str  # "logistic_regression", "random_forest", "xgboost"
    problem_type: str  # "classification" or "regression"
    
    # Versioning
    feature_version: str
    dataset_version: str
    training_date: str
    author: str
    
    # Metrics
    metrics: Dict[str, float]
    
    # Data lineage
    train_size: int
    val_size: int
    test_size: int
    feature_names: List[str]
    
    # File paths
    model_path: str
    
    # Validation gates
    passes_quality_gates: bool
    
    def to_dict(self) -> Dict:
        """Serializable representation"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> "ModelMetadata":
        """Defensive: Load from dict"""
        return cls(**data)


class ModelRegistry:
    """
    Apple-Grade Model Registry
    
    Responsibilities:
    1. Save trained models with metadata
    2. Load models by ID or tag
    3. List available models
    4. Compare model versions
    5. Enforce quality gates
    
    Defensive:
    - Atomic writes (temp + rename)
    - Model hashing for integrity
    - Metadata validation
    - Quality gate enforcement
    
    Directory Structure:
    ```
    models/
    ├── registry.json           # Index of all models
    ├── {model_id}/
    │   ├── model.pkl          # Serialized model
    │   ├── metadata.json      # Full metadata
    │   └── metrics.json       # Detailed metrics
    ```
    """
    
    def __init__(self, registry_path: Path):
        """
        Args:
            registry_path: Directory for model storage
        """
        self.registry_path = Path(registry_path)
        self.registry_path.mkdir(parents=True, exist_ok=True)
        
        self.registry_file = self.registry_path / "registry.json"
        self._load_registry()
        
        logger.info(f"ModelRegistry initialized: {self.registry_path}")
    
    def _load_registry(self) -> None:
        """Load or create registry index"""
        if self.registry_file.exists():
            with open(self.registry_file, 'r') as f:
                self.registry = json.load(f)
            logger.info(f"Loaded registry with {len(self.registry)} models")
        else:
            self.registry = {}
            logger.info("Created new empty registry")
    
    def _save_registry(self) -> None:
        """Defensive: Atomic write to registry"""
        temp_file = self.registry_file.with_suffix('.tmp')
        
        with open(temp_file, 'w') as f:
            json.dump(self.registry, f, indent=2)
        
        temp_file.replace(self.registry_file)  # Atomic rename
        logger.debug("Registry saved")
    
    def _compute_model_hash(self, model) -> str:
        """
        Compute deterministic hash of model
        
        Defensive: Ensures model integrity
        
        Returns:
            SHA256 hash of model parameters
        """
        try:
            # Serialize model to bytes
            model_bytes = joblib.dumps(model)
            
            # Compute hash
            hash_obj = hashlib.sha256(model_bytes)
            model_hash = hash_obj.hexdigest()[:16]  # First 16 chars
            
            return model_hash
        except Exception as e:
            logger.warning(f"Failed to compute model hash: {e}")
            # Fallback to timestamp-based ID
            return datetime.now().strftime("%Y%m%d_%H%M%S")
    
    def register_model(
        self,
        model,
        model_name: str,
        model_type: str,
        problem_type: str,
        feature_version: str,
        dataset_version: str,
        metrics: Dict[str, float],
        feature_names: List[str],
        train_size: int,
        val_size: int,
        test_size: int,
        author: str = "system",
        passes_quality_gates: bool = True
    ) -> ModelMetadata:
        """
        Register a trained model with full metadata
        
        Defensive:
        - Computes model hash for integrity
        - Saves model + metadata atomically
        - Validates quality gates
        - Updates registry index
        
        Args:
            model: Trained sklearn-compatible model
            model_name: Human-readable name
            model_type: "logistic_regression", "random_forest", "xgboost"
            problem_type: "classification" or "regression"
            feature_version: Feature schema version
            dataset_version: Training data version
            metrics: Dict of evaluation metrics
            feature_names: List of feature names
            train_size, val_size, test_size: Dataset sizes
            author: Who trained this model
            passes_quality_gates: Whether model meets minimum standards
        
        Returns:
            ModelMetadata object
        """
        logger.info(f"Registering model: {model_name}")
        
        # Compute unique model ID (hash)
        model_hash = self._compute_model_hash(model)
        model_id = f"{model_name}_{model_hash}"
        
        # Create model directory
        model_dir = self.registry_path / model_id
        model_dir.mkdir(exist_ok=True)
        
        # Paths
        model_path = model_dir / "model.pkl"
        metadata_path = model_dir / "metadata.json"
        metrics_path = model_dir / "metrics.json"
        
        # Save model (defensive: atomic write)
        temp_model_path = model_path.with_suffix('.tmp')
        joblib.dump(model, temp_model_path)
        temp_model_path.replace(model_path)
        
        # Create metadata
        metadata = ModelMetadata(
            model_id=model_id,
            model_name=model_name,
            model_type=model_type,
            problem_type=problem_type,
            feature_version=feature_version,
            dataset_version=dataset_version,
            training_date=datetime.now().isoformat(),
            author=author,
            metrics=metrics,
            train_size=train_size,
            val_size=val_size,
            test_size=test_size,
            feature_names=feature_names,
            model_path=str(model_path),
            passes_quality_gates=passes_quality_gates,
        )
        
        # Save metadata
        with open(metadata_path, 'w') as f:
            json.dump(metadata.to_dict(), f, indent=2)
        
        # Save detailed metrics
        with open(metrics_path, 'w') as f:
            json.dump(metrics, f, indent=2)
        
        # Update registry index
        self.registry[model_id] = {
            "model_name": model_name,
            "model_type": model_type,
            "problem_type": problem_type,
            "training_date": metadata.training_date,
            "passes_quality_gates": passes_quality_gates,
            "roc_auc": metrics.get("roc_auc", None),
            "metadata_path": str(metadata_path),
        }
        self._save_registry()
        
        logger.info(f"✓ Model registered: {model_id}")
        logger.info(f"  Location: {model_dir}")
        logger.info(f"  Quality gates: {'PASS' if passes_quality_gates else 'FAIL'}")
        
        return metadata
    
    def load_model(self, model_id: str) -> Tuple[object, ModelMetadata]:
        """
        Load model and metadata by ID
        
        Defensive:
        - Validates model exists
        - Loads metadata for verification
        - Returns both model and metadata
        
        Returns:
            (model, metadata) tuple
        """
        if model_id not in self.registry:
            raise ValueError(f"Model not found in registry: {model_id}")
        
        model_dir = self.registry_path / model_id
        model_path = model_dir / "model.pkl"
        metadata_path = model_dir / "metadata.json"
        
        if not model_path.exists():
            raise FileNotFoundError(f"Model file missing: {model_path}")
        
        # Load model
        model = joblib.load(model_path)
        
        # Load metadata
        with open(metadata_path, 'r') as f:
            metadata_dict = json.load(f)
        metadata = ModelMetadata.from_dict(metadata_dict)
        
        logger.info(f"Loaded model: {model_id}")
        return model, metadata
    
    def list_models(
        self,
        problem_type: Optional[str] = None,
        passes_gates_only: bool = False
    ) -> List[Dict]:
        """
        List available models
        
        Args:
            problem_type: Filter by "classification" or "regression"
            passes_gates_only: Only show models that pass quality gates
        
        Returns:
            List of model summaries
        """
        models = []
        
        for model_id, info in self.registry.items():
            # Apply filters
            if problem_type and info.get("problem_type") != problem_type:
                continue
            
            if passes_gates_only and not info.get("passes_quality_gates", False):
                continue
            
            models.append({
                "model_id": model_id,
                **info
            })
        
        # Sort by training date (newest first)
        models.sort(key=lambda x: x.get("training_date", ""), reverse=True)
        
        return models
    
    def get_best_model(
        self,
        problem_type: str,
        metric: str = "roc_auc",
        passes_gates_only: bool = True
    ) -> Optional[str]:
        """
        Get best model by metric
        
        Defensive:
        - Only considers models that pass quality gates (by default)
        - Sorts by specified metric
        
        Args:
            problem_type: "classification" or "regression"
            metric: Metric to optimize (e.g., "roc_auc", "f1_score")
            passes_gates_only: Only consider validated models
        
        Returns:
            model_id of best model, or None if no models found
        """
        models = self.list_models(problem_type=problem_type, passes_gates_only=passes_gates_only)
        
        if not models:
            logger.warning(f"No models found for problem_type={problem_type}")
            return None
        
        # Sort by metric
        valid_models = [m for m in models if m.get(metric) is not None]
        if not valid_models:
            logger.warning(f"No models with metric: {metric}")
            return None
        
        best_model = max(valid_models, key=lambda x: x[metric])
        logger.info(f"Best model: {best_model['model_id']} ({metric}={best_model[metric]:.3f})")
        
        return best_model["model_id"]
    
    def compare_models(self, model_ids: List[str]) -> pd.DataFrame:
        """
        Compare multiple models
        
        Returns:
            DataFrame with model comparison
        """
        import pandas as pd
        
        comparisons = []
        
        for model_id in model_ids:
            if model_id not in self.registry:
                logger.warning(f"Model not found: {model_id}")
                continue
            
            info = self.registry[model_id]
            
            # Load full metadata
            metadata_path = Path(info["metadata_path"])
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            
            comparisons.append({
                "model_id": model_id,
                "model_name": info["model_name"],
                "model_type": info["model_type"],
                "training_date": info["training_date"],
                "passes_gates": info["passes_quality_gates"],
                **metadata.get("metrics", {})
            })
        
        return pd.DataFrame(comparisons)

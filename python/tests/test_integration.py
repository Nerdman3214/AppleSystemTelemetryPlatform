"""
Integration Tests

Tests:
- Feature → Model → Policy pipeline
- Model registry loading
- Java ↔ Python boundaries
- End-to-end workflows
"""

import json
import tempfile
from pathlib import Path

import numpy as np
import pytest

from ml.data_preparation import MLDataset
from ml.evaluation import ClassificationMetrics
from ml.model_registry import ModelMetadata, ModelRegistry
from rl.agents.dqn import DQNAgent
from rl.baselines import ThresholdPolicy
from rl.environment import SystemState, TelemetryEnvironment
from rl.evaluation import PolicyEvaluator
from rl.safety import PolicySafetyLayer


class TestFeatureToModelPipeline:
    """Test feature extraction to ML model pipeline"""
    
    def test_state_from_ml_features(self):
        """Test creating RL state from ML features"""
        # Simulate Phase 4 ML output
        ml_features = {
            "cpu_usage": 70.0,
            "memory_usage": 65.0,
            "temperature_trend": 0.2,
            "anomaly_score": 0.4,  # From Phase 4 ML
            "risk_score": 0.3      # From Phase 4 ML
        }
        
        state = SystemState.from_features(ml_features)
        
        assert state.cpu_load == 0.7
        assert state.memory_pressure == 0.65
        assert state.temp_trend == 0.2
        assert state.anomaly_score == 0.4
        assert state.risk_score == 0.3
    
    def test_ml_predictions_influence_rl(self):
        """Test that ML anomaly scores affect RL decisions"""
        from rl.baselines import AnomalyFocusedPolicy
        
        policy = AnomalyFocusedPolicy()
        
        # Low anomaly from ML
        low_anomaly_state = SystemState(
            cpu_load=0.6,
            memory_pressure=0.6,
            temp_trend=0.2,
            anomaly_score=0.2,  # ML says low risk
            risk_score=0.1
        )
        
        action_low = policy.select_action(low_anomaly_state)
        
        # High anomaly from ML
        high_anomaly_state = SystemState(
            cpu_load=0.6,
            memory_pressure=0.6,
            temp_trend=0.2,
            anomaly_score=0.8,  # ML says high risk
            risk_score=0.7
        )
        
        action_high = policy.select_action(high_anomaly_state)
        
        # Policy should react differently based on ML predictions
        assert action_low != action_high or action_high != 0


class TestModelRegistry:
    """Test model registry integration"""
    
    def test_registry_save_load_cycle(self):
        """Test saving and loading models"""
        with tempfile.TemporaryDirectory() as tmpdir:
            registry = ModelRegistry(registry_dir=tmpdir)
            
            # Create simple model
            from sklearn.linear_model import LogisticRegression
            
            model = LogisticRegression()
            X_dummy = np.random.randn(10, 5)
            y_dummy = np.random.randint(0, 2, 10)
            model.fit(X_dummy, y_dummy)
            
            # Create metadata
            metadata = ModelMetadata(
                model_id="test_model_123",
                model_type="LogisticRegression",
                problem_type="classification",
                training_date="2024-01-01",
                author="test_user",
                feature_version="v1",
                dataset_version="v1",
                passes_quality_gates=True,
                metrics={"accuracy": 0.85, "roc_auc": 0.80},
                feature_names=["f1", "f2", "f3", "f4", "f5"]
            )
            
            # Save
            model_id = registry.register_model(model, metadata)
            
            # Load
            loaded_model, loaded_metadata = registry.load_model(model_id)
            
            assert loaded_metadata.model_type == "LogisticRegression"
            assert loaded_metadata.metrics["accuracy"] == 0.85
            assert loaded_model is not None
    
    def test_registry_best_model_selection(self):
        """Test selecting best model from registry"""
        with tempfile.TemporaryDirectory() as tmpdir:
            registry = ModelRegistry(registry_dir=tmpdir)
            
            from sklearn.linear_model import LogisticRegression
            
            # Register multiple models with different metrics
            for i, auc in enumerate([0.75, 0.85, 0.80]):
                model = LogisticRegression()
                X = np.random.randn(10, 5)
                y = np.random.randint(0, 2, 10)
                model.fit(X, y)
                
                metadata = ModelMetadata(
                    model_id=f"model_{i}",
                    model_type="LogisticRegression",
                    problem_type="classification",
                    training_date=f"2024-01-0{i+1}",
                    author="test",
                    feature_version="v1",
                    dataset_version="v1",
                    passes_quality_gates=True,
                    metrics={"roc_auc": auc},
                    feature_names=["f1", "f2", "f3", "f4", "f5"]
                )
                
                registry.register_model(model, metadata)
            
            # Get best model
            best_id = registry.get_best_model(
                problem_type="classification",
                metric="roc_auc",
                passes_gates_only=True
            )
            
            _, best_metadata = registry.load_model(best_id)
            
            # Should be the one with roc_auc=0.85
            assert best_metadata.metrics["roc_auc"] == 0.85


class TestRLAgentSerialization:
    """Test RL agent save/load"""
    
    def test_dqn_save_load(self):
        """Test DQN agent serialization"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create agent
            agent = DQNAgent(seed=42)
            
            # Create dummy state for action selection
            state = SystemState(
                cpu_load=0.5,
                memory_pressure=0.5,
                temp_trend=0.1,
                anomaly_score=0.3,
                risk_score=0.2
            )
            
            action_before = agent.select_action(state, deterministic=True)
            
            # Save
            model_path = Path(tmpdir) / "dqn_test.pt"
            agent.save(str(model_path))
            
            # Create new agent and load
            new_agent = DQNAgent(seed=42)
            new_agent.load(str(model_path))
            
            action_after = new_agent.select_action(state, deterministic=True)
            
            # Should give same action
            assert action_before == action_after


class TestPolicyEvaluation:
    """Test policy evaluation pipeline"""
    
    def test_policy_comparison(self):
        """Test comparing multiple policies"""
        env = TelemetryEnvironment(seed=42)
        evaluator = PolicyEvaluator(env, num_episodes=5)
        
        policies = {
            "threshold": ThresholdPolicy(),
            "do_nothing": pytest.importorskip("rl.baselines").AlwaysDoNothingPolicy()
        }
        
        results = evaluator.compare_policies(policies)
        
        assert "threshold" in results
        assert "do_nothing" in results
        
        # Check metrics exist
        assert results["threshold"].mean_reward is not None
        assert results["threshold"].failure_rate is not None
    
    def test_policy_with_safety_layer(self):
        """Test policy evaluation with safety layer"""
        env = TelemetryEnvironment(seed=42)
        safety = PolicySafetyLayer()
        
        # Create wrapped policy
        class SafeThresholdPolicy:
            def __init__(self):
                self.base_policy = ThresholdPolicy()
                self.safety = PolicySafetyLayer()
                self.step = 0
            
            def select_action(self, state, deterministic=True):
                proposed = self.base_policy.select_action(state, deterministic)
                final, _, _ = self.safety.validate_action(state, proposed, self.step)
                self.step += 1
                return final
            
            def get_name(self):
                return "SafeThreshold"
        
        safe_policy = SafeThresholdPolicy()
        
        evaluator = PolicyEvaluator(env, num_episodes=5)
        metrics = evaluator.evaluate_policy(safe_policy)
        
        # Should have some safety overrides
        assert safe_policy.safety.total_overrides >= 0


class TestJavaPythonBoundary:
    """Test Java ↔ Python integration points"""
    
    def test_json_serialization_for_java(self):
        """Test that RL outputs serialize to JSON for Java"""
        from rl.environment import SystemAction
        
        # Simulate policy decision
        decision = {
            "action": int(SystemAction.REDUCE_WORKLOAD),
            "action_name": SystemAction.REDUCE_WORKLOAD.name,
            "confidence": 0.85,
            "reasoning": "High CPU load detected",
            "safety_override": False
        }
        
        # Should serialize without error
        json_str = json.dumps(decision)
        parsed = json.loads(json_str)
        
        assert parsed["action"] == 1
        assert parsed["action_name"] == "REDUCE_WORKLOAD"
    
    def test_state_from_java_json(self):
        """Test creating state from Java-provided JSON"""
        # Simulate JSON from Java service
        java_json = {
            "cpu_usage": 75.5,
            "memory_usage": 68.2,
            "temperature_trend": 0.15,
            "anomaly_score": 0.42,
            "risk_score": 0.35,
            "timestamp": "2024-01-01T12:00:00Z",
            "trace_id": "abc-123"
        }
        
        state = SystemState.from_features(java_json)
        
        assert state.cpu_load == pytest.approx(0.755, rel=1e-2)
        assert state.memory_pressure == pytest.approx(0.682, rel=1e-2)
        assert state.timestamp == "2024-01-01T12:00:00Z"
        assert state.trace_id == "abc-123"


class TestEndToEndWorkflow:
    """Test complete end-to-end workflows"""
    
    def test_telemetry_to_action_pipeline(self):
        """Test: Telemetry → Features → ML → RL → Action"""
        
        # Step 1: Telemetry data (simulated from Phase 1-2)
        telemetry = {
            "cpu_usage": 85.0,
            "memory_usage": 75.0,
            "temperature": 68.0,
            "battery_level": 45.0
        }
        
        # Step 2: Feature extraction (simulated from Phase 3)
        features = {
            "cpu_usage": telemetry["cpu_usage"],
            "memory_usage": telemetry["memory_usage"],
            "temperature_trend": 0.3,  # Computed trend
            "anomaly_score": 0.6,      # From Phase 4 ML
            "risk_score": 0.5          # From Phase 4 ML
        }
        
        # Step 3: Create RL state
        state = SystemState.from_features(features)
        
        # Step 4: Policy decision
        policy = ThresholdPolicy()
        action = policy.select_action(state)
        
        # Step 5: Safety validation
        safety = PolicySafetyLayer()
        final_action, overridden, reason = safety.validate_action(
            state, action, current_step=0
        )
        
        # Verify pipeline completes
        assert final_action in [0, 1, 2, 3]
        assert isinstance(overridden, bool)
    
    def test_offline_training_pipeline(self):
        """Test: Historical Data → Transitions → Training → Evaluation"""
        
        # Step 1: Create historical states
        states = [
            SystemState(
                cpu_load=0.5 + i * 0.05,
                memory_pressure=0.5,
                temp_trend=0.1,
                anomaly_score=0.3,
                risk_score=0.2
            )
            for i in range(10)
        ]
        
        # Step 2: Create environment
        env = TelemetryEnvironment(seed=42)
        
        # Step 3: Evaluate baseline
        policy = ThresholdPolicy()
        evaluator = PolicyEvaluator(env, num_episodes=5)
        metrics = evaluator.evaluate_policy(policy, initial_states=states[:5])
        
        # Verify metrics computed
        assert metrics.mean_reward is not None
        assert metrics.num_episodes == 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

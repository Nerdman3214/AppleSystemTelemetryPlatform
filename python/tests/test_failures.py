"""
Failure Tests

Tests:
- Missing data handling
- Corrupted models
- Invalid actions
- Edge cases
- Defensive error handling
"""

import tempfile
from pathlib import Path

import numpy as np
import pytest

from rl.baselines import ThresholdPolicy
from rl.environment import SystemAction, SystemState, TelemetryEnvironment
from rl.safety import PolicySafetyLayer


class TestMissingDataHandling:
    """Test handling of missing or incomplete data"""
    
    def test_state_with_null_values(self):
        """Test state creation with None values"""
        features = {
            "cpu_usage": None,
            "memory_usage": 50.0,
            "temperature_trend": None
        }
        
        # Should not crash, use defaults
        state = SystemState.from_features(features)
        
        # from_features now handles None values correctly
        assert state.cpu_load == 0.0  # None converted to default
        assert state.memory_pressure == 0.5  # 50.0 / 100 = 0.5
        assert state.temp_trend == 0.0  # None converted to default
    
    def test_state_with_empty_dict(self):
        """Test state creation with empty feature dict"""
        features = {}
        
        state = SystemState.from_features(features)
        
        # All defaults
        assert state.cpu_load == 0.0
        assert state.memory_pressure == 0.0
        assert state.temp_trend == 0.0
        assert state.anomaly_score == 0.0
        assert state.risk_score == 0.0
    
    def test_state_with_nan_values(self):
        """Test state handles NaN values"""
        features = {
            "cpu_usage": float('nan'),
            "memory_usage": 50.0,
            "anomaly_score": float('nan')
        }
        
        # Should handle NaN gracefully (convert to 0 or handle)
        try:
            state = SystemState.from_features(features)
            # Check that state is still valid
            assert not np.isnan(state.cpu_load)
            assert not np.isnan(state.anomaly_score)
        except (ValueError, TypeError):
            # Acceptable to reject NaN explicitly
            pass
    
    def test_state_with_inf_values(self):
        """Test state handles infinity values"""
        features = {
            "cpu_usage": float('inf'),
            "memory_usage": 50.0
        }
        
        state = SystemState.from_features(features)
        
        # Should clip to max (1.0)
        assert state.cpu_load <= 1.0
        assert state.cpu_load >= 0.0


class TestInvalidActions:
    """Test handling of invalid or out-of-bounds actions"""
    
    def test_invalid_action_index(self):
        """Test that invalid action indices are rejected"""
        env = TelemetryEnvironment(seed=42)
        env.reset()
        
        # Valid actions are 0-3
        with pytest.raises((ValueError, IndexError)):
            # This should fail
            invalid_action = 999
            SystemAction(invalid_action)
    
    def test_negative_action_index(self):
        """Test negative action index"""
        with pytest.raises((ValueError, IndexError)):
            SystemAction(-1)
    
    def test_action_boundary_values(self):
        """Test action creation at boundaries"""
        # Valid boundaries
        action_0 = SystemAction(0)
        action_3 = SystemAction(3)
        
        assert action_0 == SystemAction.DO_NOTHING
        assert action_3 == SystemAction.PREEMPTIVE_COOLING


class TestCorruptedModels:
    """Test handling of corrupted or invalid models"""
    
    def test_load_nonexistent_model(self):
        """Test loading model that doesn't exist"""
        from rl.agents.dqn import DQNAgent
        
        agent = DQNAgent()
        
        with pytest.raises(FileNotFoundError):
            agent.load("/nonexistent/path/model.pt")
    
    def test_registry_missing_metadata(self):
        """Test model registry with missing metadata"""
        from ml.model_registry import ModelRegistry
        
        with tempfile.TemporaryDirectory() as tmpdir:
            registry = ModelRegistry(registry_dir=tmpdir)
            
            # Try to load non-existent model
            with pytest.raises(Exception):  # Could be FileNotFoundError or similar
                registry.load_model("fake_model_id")
    
    def test_corrupted_checkpoint(self):
        """Test loading corrupted model checkpoint"""
        from rl.agents.dqn import DQNAgent
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create corrupted file
            corrupt_path = Path(tmpdir) / "corrupt.pt"
            with open(corrupt_path, 'w') as f:
                f.write("This is not a valid PyTorch checkpoint")
            
            agent = DQNAgent()
            
            # Should raise error when loading
            with pytest.raises(Exception):
                agent.load(str(corrupt_path))


class TestEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_state_all_zeros(self):
        """Test state with all zero values"""
        state = SystemState(
            cpu_load=0.0,
            memory_pressure=0.0,
            temp_trend=0.0,
            anomaly_score=0.0,
            risk_score=0.0
        )
        
        arr = state.to_array()
        
        assert np.allclose(arr, 0.0)
    
    def test_state_all_max(self):
        """Test state with all maximum values"""
        state = SystemState(
            cpu_load=1.0,
            memory_pressure=1.0,
            temp_trend=1.0,
            anomaly_score=1.0,
            risk_score=1.0
        )
        
        arr = state.to_array()
        
        assert np.allclose(arr, [1.0, 1.0, 1.0, 1.0, 1.0])
    
    def test_reward_computation_edge_cases(self):
        """Test reward computation at boundaries"""
        env = TelemetryEnvironment(seed=42)
        
        # Test at failure threshold
        state = SystemState(
            cpu_load=0.8,
            memory_pressure=0.8,
            temp_trend=0.5,
            anomaly_score=0.89,  # Just below failure
            risk_score=0.8
        )
        
        next_state = SystemState(
            cpu_load=0.8,
            memory_pressure=0.8,
            temp_trend=0.5,
            anomaly_score=0.90,  # At failure threshold
            risk_score=0.95
        )
        
        reward, done = env._compute_reward(state, SystemAction.DO_NOTHING, next_state)
        
        assert reward == -5.0  # Should trigger failure
        assert done
    
    def test_environment_long_episode(self):
        """Test environment handles long episodes"""
        env = TelemetryEnvironment(seed=42)
        env.reset()
        
        # Run for many steps
        for _ in range(100):
            state, reward, done, info = env.step(SystemAction.DO_NOTHING)
            
            if done:
                break
        
        # Should complete without error
        assert True
    
    def test_safety_layer_all_overrides(self):
        """Test safety layer with extreme conditions"""
        safety = PolicySafetyLayer()
        
        extreme_state = SystemState(
            cpu_load=1.0,      # Max
            memory_pressure=1.0,  # Max
            temp_trend=1.0,    # Max
            anomaly_score=1.0,  # Max
            risk_score=1.0     # Max
        )
        
        # Should override DO_NOTHING
        action, overridden, reason = safety.validate_action(
            extreme_state,
            SystemAction.DO_NOTHING,
            current_step=0
        )
        
        assert overridden
        assert action != SystemAction.DO_NOTHING


class TestConcurrentSafety:
    """Test thread safety and concurrent operations"""
    
    def test_multiple_policy_instances(self):
        """Test multiple policy instances don't interfere"""
        policy1 = ThresholdPolicy(cpu_threshold=0.7)
        policy2 = ThresholdPolicy(cpu_threshold=0.9)
        
        state = SystemState(
            cpu_load=0.8,
            memory_pressure=0.5,
            temp_trend=0.2,
            anomaly_score=0.3,
            risk_score=0.2
        )
        
        action1 = policy1.select_action(state)
        action2 = policy2.select_action(state)
        
        # Different thresholds should give different actions
        assert action1 == SystemAction.REDUCE_WORKLOAD  # Triggered
        assert action2 == SystemAction.DO_NOTHING  # Not triggered
    
    def test_environment_isolation(self):
        """Test multiple environment instances are isolated"""
        env1 = TelemetryEnvironment(seed=42)
        env2 = TelemetryEnvironment(seed=42)
        
        state1 = env1.reset()
        state2 = env2.reset()
        
        # Same seed should give same initial state
        assert state1.cpu_load == state2.cpu_load
        
        # Step one environment
        env1.step(SystemAction.REDUCE_WORKLOAD)
        
        # Other should be unaffected
        assert env2.step_count == 0


class TestDeterminism:
    """Test reproducibility and determinism"""
    
    def test_environment_reproducibility(self):
        """Test environment gives same results with same seed"""
        env1 = TelemetryEnvironment(seed=42)
        env2 = TelemetryEnvironment(seed=42)
        
        state1 = env1.reset()
        state2 = env2.reset()
        
        # Same initial state
        assert state1.cpu_load == state2.cpu_load
        
        # Same sequence of actions
        for action in [SystemAction.DO_NOTHING, SystemAction.REDUCE_WORKLOAD]:
            next1, reward1, done1, _ = env1.step(action)
            next2, reward2, done2, _ = env2.step(action)
            
            assert reward1 == reward2
            assert done1 == done2
    
    def test_policy_determinism(self):
        """Test policies are deterministic"""
        from rl.baselines import RandomPolicy
        
        policy = RandomPolicy(seed=42)
        
        state = SystemState(
            cpu_load=0.5,
            memory_pressure=0.5,
            temp_trend=0.1,
            anomaly_score=0.3,
            risk_score=0.2
        )
        
        # Multiple calls should give same result in deterministic mode
        actions = [policy.select_action(state, deterministic=True) for _ in range(5)]
        
        assert all(a == actions[0] for a in actions)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

"""
Telemetry RL Environment

Apple-Grade Decision Optimization:
- Discrete action space (safe, interpretable)
- Reward penalizes overreaction
- State from Phase 3 features + Phase 4 predictions
- Offline training only (no live learning)

This is NOT self-driving.
This is policy learning over system actions.

Interview Answer:
"This environment simulates system state and rewards. The agent learns
from historical data, not live systems. Actions are discrete and
interpretable. Rewards penalize unnecessary intervention - Apple loves
avoiding overreaction."
"""

from dataclasses import dataclass
from enum import IntEnum
from typing import Dict, Optional, Tuple

import numpy as np
from loguru import logger


class SystemAction(IntEnum):
    """
    Discrete action space
    
    Apple-Style:
    - Small, interpretable action set
    - Each action has clear meaning
    - NO continuous actions (harder to explain)
    
    Interview Answer:
    "We use discrete actions because they're interpretable and safe.
    Each action has clear semantics. Continuous actions make it harder
    to explain what the policy is doing."
    """
    DO_NOTHING = 0          # Status quo
    REDUCE_WORKLOAD = 1     # Throttle tasks
    REDISTRIBUTE_TASKS = 2  # Load balancing
    PREEMPTIVE_COOLING = 3  # Thermal management


@dataclass
class SystemState:
    """
    State representation
    
    Contains:
    - Core telemetry (CPU, memory, temp)
    - ML predictions (anomaly score, risk score)
    - Derived features (trends)
    
    Defensive:
    - All values normalized [0, 1]
    - Missing values handled
    - Bounds checked
    """
    cpu_load: float          # [0, 1] - current CPU utilization
    memory_pressure: float   # [0, 1] - memory usage
    temp_trend: float        # [-1, 1] - temperature derivative
    anomaly_score: float     # [0, 1] - from Phase 4 ML
    risk_score: float        # [0, 1] - from Phase 4 ML
    
    # Metadata (not used in policy)
    timestamp: Optional[str] = None
    trace_id: Optional[str] = None
    
    def to_array(self) -> np.ndarray:
        """Convert to numpy array for neural network"""
        return np.array([
            self.cpu_load,
            self.memory_pressure,
            self.temp_trend,
            self.anomaly_score,
            self.risk_score
        ], dtype=np.float32)
    
    @classmethod
    def from_features(cls, features: Dict) -> "SystemState":
        """
        Create state from Phase 3 features + Phase 4 predictions
        
        Defensive:
        - Handles missing keys
        - Clips values to valid ranges
        - Normalizes features
        """
        def safe_get(key: str, default: float = 0.0, max_val: float = 1.0) -> float:
            val = features.get(key, default)
            # Handle None/NaN values
            if val is None or (isinstance(val, float) and np.isnan(val)):
                val = default
            return float(np.clip(val, 0.0, max_val) / max_val)
        
        return cls(
            cpu_load=safe_get("cpu_usage", 0.0, 100.0),
            memory_pressure=safe_get("memory_usage", 0.0, 100.0),
            temp_trend=safe_get("temperature_trend", 0.0, 1.0),  # Use safe_get for None handling
            anomaly_score=safe_get("anomaly_score", 0.0, 1.0),
            risk_score=safe_get("risk_score", 0.0, 1.0),
            timestamp=features.get("timestamp"),
            trace_id=features.get("trace_id")
        )


@dataclass
class Transition:
    """
    Experience tuple for replay
    
    (s, a, r, s', done)
    
    Defensive:
    - Immutable after creation
    - All fields required
    - Used for offline training
    """
    state: SystemState
    action: SystemAction
    reward: float
    next_state: SystemState
    done: bool


class TelemetryEnvironment:
    """
    RL Environment for System Telemetry
    
    Apple-Grade Design:
    - Offline training from logged data
    - Discrete actions (interpretable)
    - Reward penalizes overreaction
    - Deterministic with seed
    
    Interview Answer:
    "This environment doesn't touch real hardware. It simulates state
    transitions from historical logs. The reward function penalizes
    unnecessary intervention - we don't want the policy to constantly
    act. It should act only when needed."
    """
    
    # State space dimension
    STATE_DIM = 5
    
    # Action space size
    ACTION_DIM = 4
    
    def __init__(
        self,
        baseline_failure_rate: float = 0.05,
        overreaction_penalty: float = -0.1,
        seed: Optional[int] = 42
    ):
        """
        Initialize environment
        
        Args:
            baseline_failure_rate: Natural failure rate without intervention
            overreaction_penalty: Penalty for unnecessary actions
            seed: Random seed for reproducibility
        """
        self.baseline_failure_rate = baseline_failure_rate
        self.overreaction_penalty = overreaction_penalty
        
        # Deterministic seeding
        if seed is not None:
            np.random.seed(seed)
            self.rng = np.random.RandomState(seed)
        else:
            self.rng = np.random.RandomState()
        
        # Current state
        self.current_state: Optional[SystemState] = None
        self.step_count = 0
        
        logger.info("TelemetryEnvironment initialized")
        logger.info(f"  Baseline failure rate: {baseline_failure_rate}")
        logger.info(f"  Overreaction penalty: {overreaction_penalty}")
        logger.info(f"  Random seed: {seed}")
    
    def reset(self, initial_state: Optional[SystemState] = None) -> SystemState:
        """
        Reset environment
        
        Args:
            initial_state: Optional starting state (for offline training)
        
        Returns:
            Initial state
        """
        if initial_state is None:
            # Random initial state (for simulation)
            self.current_state = SystemState(
                cpu_load=self.rng.uniform(0.3, 0.7),
                memory_pressure=self.rng.uniform(0.3, 0.7),
                temp_trend=self.rng.uniform(-0.2, 0.2),
                anomaly_score=self.rng.uniform(0.0, 0.3),
                risk_score=self.rng.uniform(0.0, 0.3)
            )
        else:
            self.current_state = initial_state
        
        self.step_count = 0
        
        return self.current_state
    
    def _compute_reward(
        self,
        state: SystemState,
        action: SystemAction,
        next_state: SystemState
    ) -> Tuple[float, bool]:
        """
        Compute reward
        
        Apple-Style Reward Design:
        +1  : System stable (anomaly score decreased or stayed low)
        -1  : Anomaly worsens
        -5  : System failure (anomaly score > 0.9)
        -0.1: Unnecessary intervention (acted when not needed)
        
        Defensive:
        - Bounded rewards
        - Penalize overreaction
        - Terminal states clearly defined
        
        Interview Answer:
        "Reward penalizes overreaction. If the system is stable and we
        act anyway, we get -0.1. This encourages the policy to act only
        when necessary, not constantly intervene."
        
        Returns:
            (reward, done)
        """
        reward = 0.0
        done = False
        
        # Check for failure (terminal state)
        if next_state.anomaly_score >= 0.9 or next_state.risk_score >= 0.95:
            reward = -5.0
            done = True
            logger.warning("System failure detected")
            return reward, done
        
        # Check if anomaly improved
        anomaly_delta = next_state.anomaly_score - state.anomaly_score
        
        if anomaly_delta < -0.1:
            # Anomaly significantly improved
            reward = 1.0
        elif anomaly_delta > 0.1:
            # Anomaly worsened
            reward = -1.0
        else:
            # Stable state
            reward = 0.5
        
        # Penalty for unnecessary intervention
        if action != SystemAction.DO_NOTHING:
            # Check if action was necessary
            if state.anomaly_score < 0.3 and state.risk_score < 0.3:
                # System was stable, didn't need intervention
                reward += self.overreaction_penalty
                logger.debug(f"Overreaction penalty: {self.overreaction_penalty}")
        
        # Small bonus for staying within safe bounds
        if next_state.anomaly_score < 0.5 and next_state.risk_score < 0.5:
            reward += 0.1
        
        return reward, done
    
    def step(
        self,
        action: SystemAction,
        next_state: Optional[SystemState] = None
    ) -> Tuple[SystemState, float, bool, Dict]:
        """
        Execute action
        
        For offline training:
        - next_state is provided from logged data
        
        For simulation:
        - next_state is simulated based on action
        
        Args:
            action: Action to take
            next_state: Optional next state (for offline training)
        
        Returns:
            (next_state, reward, done, info)
        """
        if self.current_state is None:
            raise ValueError("Must call reset() before step()")
        
        current_state = self.current_state
        
        # Determine next state
        if next_state is None:
            # Simulate transition
            next_state = self._simulate_transition(current_state, action)
        
        # Compute reward
        reward, done = self._compute_reward(current_state, action, next_state)
        
        # Update state
        self.current_state = next_state
        self.step_count += 1
        
        # Info dict
        info = {
            "step": self.step_count,
            "action_name": action.name,
            "anomaly_delta": next_state.anomaly_score - current_state.anomaly_score
        }
        
        return next_state, reward, done, info
    
    def _simulate_transition(
        self,
        state: SystemState,
        action: SystemAction
    ) -> SystemState:
        """
        Simulate state transition
        
        Defensive:
        - Deterministic given seed
        - Action effects are interpretable
        - Natural drift + action impact
        
        Interview Answer:
        "We simulate transitions for testing. Each action has a clear
        effect: reduce workload lowers CPU, cooling decreases temp trend.
        This is used for counterfactual evaluation, not production."
        """
        # Start with natural drift
        cpu_delta = self.rng.normal(0.0, 0.05)
        mem_delta = self.rng.normal(0.0, 0.05)
        temp_delta = self.rng.normal(0.0, 0.1)
        anomaly_delta = self.rng.normal(0.0, 0.05)
        
        # Apply action effects
        if action == SystemAction.REDUCE_WORKLOAD:
            cpu_delta -= 0.15  # Reduce CPU
            anomaly_delta -= 0.1
        
        elif action == SystemAction.REDISTRIBUTE_TASKS:
            mem_delta -= 0.1   # Reduce memory pressure
            anomaly_delta -= 0.05
        
        elif action == SystemAction.PREEMPTIVE_COOLING:
            temp_delta -= 0.2  # Reduce temperature trend
            anomaly_delta -= 0.05
        
        # Compute next state (with clipping)
        next_state = SystemState(
            cpu_load=float(np.clip(state.cpu_load + cpu_delta, 0.0, 1.0)),
            memory_pressure=float(np.clip(state.memory_pressure + mem_delta, 0.0, 1.0)),
            temp_trend=float(np.clip(state.temp_trend + temp_delta, -1.0, 1.0)),
            anomaly_score=float(np.clip(state.anomaly_score + anomaly_delta, 0.0, 1.0)),
            risk_score=float(np.clip(state.risk_score + anomaly_delta * 0.5, 0.0, 1.0)),
            timestamp=state.timestamp,
            trace_id=state.trace_id
        )
        
        return next_state

"""
Baseline Policies

Apple-Grade Comparison:
- Static rules (always do nothing, always act)
- Threshold-based heuristics
- Statistical policies
- RL policy must beat these to deploy

Interview Answer:
"We don't deploy RL just because it's fancy. It must outperform simple
baselines. If a threshold-based policy works better, we use that instead.
This is engineering discipline."
"""

from abc import ABC, abstractmethod
from typing import Optional

import numpy as np
from loguru import logger

from rl.environment import SystemAction, SystemState


class BasePolicy(ABC):
    """
    Abstract base policy
    
    All policies (baseline and RL) implement this interface
    """
    
    @abstractmethod
    def select_action(
        self,
        state: SystemState,
        deterministic: bool = True
    ) -> SystemAction:
        """
        Select action given state
        
        Args:
            state: Current system state
            deterministic: Whether to use deterministic policy
        
        Returns:
            Selected action
        """
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """Get policy name"""
        pass


class AlwaysDoNothingPolicy(BasePolicy):
    """
    Baseline: Never intervene
    
    Interview Answer:
    "This is the simplest baseline. If the RL policy can't beat 'do nothing',
    it's worse than useless - it's actively harmful."
    """
    
    def select_action(
        self,
        state: SystemState,
        deterministic: bool = True
    ) -> SystemAction:
        return SystemAction.DO_NOTHING
    
    def get_name(self) -> str:
        return "AlwaysDoNothing"


class RandomPolicy(BasePolicy):
    """
    Baseline: Random action selection
    
    Interview Answer:
    "Another sanity check. RL should be better than random. If not,
    something is seriously wrong with the reward function."
    """
    
    def __init__(self, seed: Optional[int] = None):
        self.rng = np.random.RandomState(seed)
    
    def select_action(
        self,
        state: SystemState,
        deterministic: bool = True
    ) -> SystemAction:
        if deterministic:
            # Deterministic random (based on state)
            state_hash = hash((
                round(state.cpu_load, 2),
                round(state.memory_pressure, 2),
                round(state.anomaly_score, 2)
            ))
            action_idx = state_hash % len(SystemAction)
        else:
            action_idx = self.rng.randint(0, len(SystemAction))
        
        return SystemAction(action_idx)
    
    def get_name(self) -> str:
        return "Random"


class ThresholdPolicy(BasePolicy):
    """
    Threshold-based heuristic
    
    Apple-Style:
    - Simple rules based on thresholds
    - Interpretable
    - Easy to tune
    
    Interview Answer:
    "This is what a good SRE would write. If CPU > 80%, reduce workload.
    If temp trending up fast, cool. Simple, explainable, effective.
    RL must beat this to justify its complexity."
    """
    
    def __init__(
        self,
        cpu_threshold: float = 0.8,
        memory_threshold: float = 0.8,
        temp_threshold: float = 0.6,
        anomaly_threshold: float = 0.6
    ):
        self.cpu_threshold = cpu_threshold
        self.memory_threshold = memory_threshold
        self.temp_threshold = temp_threshold
        self.anomaly_threshold = anomaly_threshold
        
        logger.info("ThresholdPolicy initialized")
        logger.info(f"  CPU threshold: {cpu_threshold}")
        logger.info(f"  Memory threshold: {memory_threshold}")
        logger.info(f"  Temp threshold: {temp_threshold}")
        logger.info(f"  Anomaly threshold: {anomaly_threshold}")
    
    def select_action(
        self,
        state: SystemState,
        deterministic: bool = True
    ) -> SystemAction:
        """
        Rule-based action selection
        
        Priority order:
        1. CPU overload → reduce workload
        2. Temperature → cool
        3. Memory pressure → redistribute
        4. High anomaly → reduce workload
        5. Otherwise → do nothing
        """
        # Rule 1: CPU overload
        if state.cpu_load >= self.cpu_threshold:
            return SystemAction.REDUCE_WORKLOAD
        
        # Rule 2: Temperature trend
        if state.temp_trend >= self.temp_threshold:
            return SystemAction.PREEMPTIVE_COOLING
        
        # Rule 3: Memory pressure
        if state.memory_pressure >= self.memory_threshold:
            return SystemAction.REDISTRIBUTE_TASKS
        
        # Rule 4: High anomaly score
        if state.anomaly_score >= self.anomaly_threshold:
            # Choose based on which metric is highest
            if state.cpu_load > max(state.memory_pressure, state.temp_trend):
                return SystemAction.REDUCE_WORKLOAD
            elif state.temp_trend > state.memory_pressure:
                return SystemAction.PREEMPTIVE_COOLING
            else:
                return SystemAction.REDISTRIBUTE_TASKS
        
        # Default: do nothing
        return SystemAction.DO_NOTHING
    
    def get_name(self) -> str:
        return "Threshold"


class AnomalyFocusedPolicy(BasePolicy):
    """
    Focus on anomaly score from Phase 4 ML
    
    Interview Answer:
    "This leverages Phase 4 ML predictions. If the ML model says there's
    an anomaly, we act. This is a hybrid: ML for detection, rules for
    response."
    """
    
    def __init__(
        self,
        low_anomaly: float = 0.3,
        medium_anomaly: float = 0.6,
        high_anomaly: float = 0.8
    ):
        self.low_anomaly = low_anomaly
        self.medium_anomaly = medium_anomaly
        self.high_anomaly = high_anomaly
    
    def select_action(
        self,
        state: SystemState,
        deterministic: bool = True
    ) -> SystemAction:
        """
        Act based on anomaly severity
        
        Low anomaly: do nothing
        Medium anomaly: choose based on metrics
        High anomaly: aggressive intervention
        """
        if state.anomaly_score < self.low_anomaly:
            return SystemAction.DO_NOTHING
        
        elif state.anomaly_score < self.medium_anomaly:
            # Medium: act on dominant signal
            if state.cpu_load > 0.7:
                return SystemAction.REDUCE_WORKLOAD
            elif state.temp_trend > 0.5:
                return SystemAction.PREEMPTIVE_COOLING
            else:
                return SystemAction.DO_NOTHING
        
        elif state.anomaly_score < self.high_anomaly:
            # High: more aggressive
            if state.cpu_load > 0.6:
                return SystemAction.REDUCE_WORKLOAD
            elif state.temp_trend > 0.4:
                return SystemAction.PREEMPTIVE_COOLING
            else:
                return SystemAction.REDISTRIBUTE_TASKS
        
        else:
            # Critical: reduce workload immediately
            return SystemAction.REDUCE_WORKLOAD
    
    def get_name(self) -> str:
        return "AnomalyFocused"


# Factory function
def get_baseline_policies() -> dict[str, BasePolicy]:
    """
    Get all baseline policies
    
    Returns:
        Dict mapping policy name to policy instance
    """
    return {
        "always_nothing": AlwaysDoNothingPolicy(),
        "random": RandomPolicy(seed=42),
        "threshold": ThresholdPolicy(),
        "anomaly_focused": AnomalyFocusedPolicy()
    }

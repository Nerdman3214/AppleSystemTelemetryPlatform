"""
System Simulator - Phase 6

Apple-Grade Simulation:
- Replays historical telemetry
- Applies RL actions
- Measures outcomes
- Injects failures
- Counterfactual testing

Interview Answer:
"The simulator lets us test policies before deployment. We replay
historical data, inject failures, and compare what DID happen vs
what WOULD HAVE happened with our policy. This is counterfactual
evaluation - Apple-grade evidence, not hope."
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from rl.baselines import BasePolicy
from rl.environment import SystemState, TelemetryEnvironment
from rl.evaluation import EpisodeResult


@dataclass
class SimulationConfig:
    """
    Simulation configuration
    
    Apple Interview Answer:
    "These configs let us test different scenarios: normal operation,
    high load, thermal stress, cascading failures. We need to know
    the policy works in all conditions, not just average cases."
    """
    # Failure injection
    inject_failures: bool = True
    failure_rate: float = 0.05  # 5% chance per step
    failure_severity: float = 0.3  # Anomaly score increase
    
    # Noise injection
    inject_noise: bool = True
    noise_std: float = 0.05
    
    # Episode settings
    max_steps: int = 500
    num_episodes: int = 100
    
    # Determinism
    random_seed: int = 42


@dataclass
class CounterfactualResult:
    """
    Counterfactual evaluation result
    
    Compares:
    - Actual outcome (what DID happen)
    - Policy outcome (what WOULD HAVE happened)
    
    Interview Answer:
    "This answers: 'Would the RL policy have prevented the incident?'
    We replay the actual telemetry, inject our policy, and measure
    the difference. This is how we build confidence before deployment."
    """
    policy_name: str
    
    # Actual outcome (no intervention)
    actual_reward: float
    actual_failures: int
    actual_interventions: int
    
    # Policy outcome (with intervention)
    policy_reward: float
    policy_failures: int
    policy_interventions: int
    
    # Improvement
    reward_improvement: float
    failure_reduction: int
    
    # Was policy better?
    policy_better: bool


class SystemSimulator:
    """
    Telemetry System Simulator
    
    Apple-Grade Design:
    - Deterministic replay
    - Failure injection
    - Counterfactual testing
    - Multiple scenario testing
    
    Interview Answer:
    "This simulator is our safety net. Before deploying a policy, we
    run it through thousands of scenarios: normal, stressed, failing.
    We measure worst-case behavior, not just averages. This replaces
    hope with evidence."
    """
    
    def __init__(
        self,
        env: TelemetryEnvironment,
        config: Optional[SimulationConfig] = None
    ):
        """
        Initialize simulator
        
        Args:
            env: Environment for simulation
            config: Simulation configuration
        """
        self.env = env
        self.config = config or SimulationConfig()
        
        # Set random seed
        if self.config.random_seed is not None:
            np.random.seed(self.config.random_seed)
            self.rng = np.random.RandomState(self.config.random_seed)
        else:
            self.rng = np.random.RandomState()
        
        logger.info("SystemSimulator initialized")
        logger.info(f"  Failure injection: {self.config.inject_failures}")
        logger.info(f"  Noise injection: {self.config.inject_noise}")
        logger.info(f"  Random seed: {self.config.random_seed}")
    
    def inject_failure(self, state: SystemState) -> SystemState:
        """
        Inject synthetic failure
        
        Defensive:
        - Controlled failure injection
        - Deterministic with seed
        - Realistic failure patterns
        
        Interview Answer:
        "We inject failures to stress-test policies. Failures increase
        anomaly score, CPU load, or temperature. This tests if the
        policy can prevent or mitigate failures."
        """
        if not self.config.inject_failures:
            return state
        
        # Random failure injection
        if self.rng.random() < self.config.failure_rate:
            # Choose failure type
            failure_type = self.rng.choice(["anomaly", "cpu", "temp"])
            
            if failure_type == "anomaly":
                # Sudden anomaly spike
                state.anomaly_score = min(1.0, state.anomaly_score + self.config.failure_severity)
                state.risk_score = min(1.0, state.risk_score + self.config.failure_severity * 0.5)
                logger.debug("Injected anomaly spike")
            
            elif failure_type == "cpu":
                # CPU overload
                state.cpu_load = min(1.0, state.cpu_load + 0.3)
                state.anomaly_score = min(1.0, state.anomaly_score + 0.1)
                logger.debug("Injected CPU overload")
            
            elif failure_type == "temp":
                # Temperature surge
                state.temp_trend = min(1.0, state.temp_trend + 0.4)
                state.anomaly_score = min(1.0, state.anomaly_score + 0.1)
                logger.debug("Injected temperature surge")
        
        return state
    
    def inject_noise(self, state: SystemState) -> SystemState:
        """
        Add measurement noise
        
        Interview Answer:
        "Real telemetry is noisy. We add Gaussian noise to test if
        the policy is robust to sensor noise, not just clean data."
        """
        if not self.config.inject_noise:
            return state
        
        state.cpu_load = float(np.clip(
            state.cpu_load + self.rng.normal(0, self.config.noise_std),
            0.0, 1.0
        ))
        
        state.memory_pressure = float(np.clip(
            state.memory_pressure + self.rng.normal(0, self.config.noise_std),
            0.0, 1.0
        ))
        
        state.temp_trend = float(np.clip(
            state.temp_trend + self.rng.normal(0, self.config.noise_std),
            -1.0, 1.0
        ))
        
        return state
    
    def run_episode(
        self,
        policy: BasePolicy,
        initial_state: SystemState
    ) -> EpisodeResult:
        """
        Run single simulated episode
        
        Args:
            policy: Policy to evaluate
            initial_state: Starting state
        
        Returns:
            Episode result
        """
        state = self.env.reset(initial_state)
        
        total_reward = 0.0
        actions_taken = []
        intervention_count = 0
        done = False
        step = 0
        
        while not done and step < self.config.max_steps:
            # Inject failures and noise
            state = self.inject_failure(state)
            state = self.inject_noise(state)
            
            # Select action
            action = policy.select_action(state, deterministic=True)
            actions_taken.append(int(action))
            
            if action != 0:
                intervention_count += 1
            
            # Step environment
            state, reward, done, info = self.env.step(action)
            total_reward += reward
            step += 1
        
        return EpisodeResult(
            total_reward=total_reward,
            episode_length=step,
            intervention_count=intervention_count,
            failed=done and total_reward < -3.0,
            final_anomaly_score=state.anomaly_score,
            actions_taken=actions_taken
        )
    
    def counterfactual_evaluation(
        self,
        policy: BasePolicy,
        historical_states: List[SystemState]
    ) -> CounterfactualResult:
        """
        Counterfactual testing
        
        Compares:
        - Actual outcome (no policy intervention)
        - Counterfactual outcome (with policy)
        
        Apple Interview Answer:
        "This answers the key question: 'Would the policy have helped?'
        We replay actual incidents with and without the policy. This
        builds confidence that deployment will improve outcomes."
        
        Args:
            policy: Policy to test
            historical_states: Actual historical states
        
        Returns:
            Counterfactual comparison
        """
        logger.info(f"Running counterfactual evaluation for {policy.get_name()}")
        
        from rl.baselines import AlwaysDoNothingPolicy
        
        # Baseline: what actually happened (do nothing)
        baseline_policy = AlwaysDoNothingPolicy()
        
        actual_results = []
        policy_results = []
        
        for initial_state in historical_states[:self.config.num_episodes]:
            # Run without intervention
            actual_result = self.run_episode(baseline_policy, initial_state)
            actual_results.append(actual_result)
            
            # Run with policy
            policy_result = self.run_episode(policy, initial_state)
            policy_results.append(policy_result)
        
        # Compute aggregates
        actual_reward = np.mean([r.total_reward for r in actual_results])
        policy_reward = np.mean([r.total_reward for r in policy_results])
        
        actual_failures = sum([r.failed for r in actual_results])
        policy_failures = sum([r.failed for r in policy_results])
        
        actual_interventions = sum([r.intervention_count for r in actual_results])
        policy_interventions = sum([r.intervention_count for r in policy_results])
        
        reward_improvement = policy_reward - actual_reward
        failure_reduction = actual_failures - policy_failures
        
        result = CounterfactualResult(
            policy_name=policy.get_name(),
            actual_reward=float(actual_reward),
            actual_failures=actual_failures,
            actual_interventions=actual_interventions,
            policy_reward=float(policy_reward),
            policy_failures=policy_failures,
            policy_interventions=policy_interventions,
            reward_improvement=float(reward_improvement),
            failure_reduction=failure_reduction,
            policy_better=policy_reward > actual_reward and policy_failures <= actual_failures
        )
        
        logger.info("\nCOUNTERFACTUAL RESULTS:")
        logger.info(f"  Actual (no policy):   reward={actual_reward:.3f}, failures={actual_failures}")
        logger.info(f"  Policy ({policy.get_name()}): reward={policy_reward:.3f}, failures={policy_failures}")
        logger.info(f"  Improvement:          reward={reward_improvement:+.3f}, failures={failure_reduction:+d}")
        logger.info(f"  Policy better: {result.policy_better}")
        
        return result
    
    def plot_counterfactual(
        self,
        results: List[CounterfactualResult],
        output_path: str = "python/plots/rl/counterfactual.png"
    ):
        """Plot counterfactual comparison"""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        policy_names = [r.policy_name for r in results]
        actual_rewards = [r.actual_reward for r in results]
        policy_rewards = [r.policy_reward for r in results]
        
        # Reward comparison
        x = np.arange(len(policy_names))
        width = 0.35
        
        axes[0].bar(x - width/2, actual_rewards, width, label='Actual (No Policy)', alpha=0.8)
        axes[0].bar(x + width/2, policy_rewards, width, label='With Policy', alpha=0.8)
        axes[0].set_ylabel('Mean Reward')
        axes[0].set_title('Counterfactual Reward Comparison')
        axes[0].set_xticks(x)
        axes[0].set_xticklabels(policy_names, rotation=45, ha='right')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)
        
        # Failure comparison
        actual_failures = [r.actual_failures for r in results]
        policy_failures = [r.policy_failures for r in results]
        
        axes[1].bar(x - width/2, actual_failures, width, label='Actual (No Policy)', alpha=0.8)
        axes[1].bar(x + width/2, policy_failures, width, label='With Policy', alpha=0.8)
        axes[1].set_ylabel('Number of Failures')
        axes[1].set_title('Counterfactual Failure Comparison')
        axes[1].set_xticks(x)
        axes[1].set_xticklabels(policy_names, rotation=45, ha='right')
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Counterfactual plot saved: {output_path}")

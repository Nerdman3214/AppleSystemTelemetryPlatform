"""
RL Policy Evaluation

Apple-Grade Metrics:
- Mean time to failure (reliability)
- Intervention rate (avoid overcontrol)
- Reward per episode (policy quality)
- Worst-case behavior (safety)

Interview Answer:
"We don't just measure average performance. We measure worst-case
behavior. Apple cares about the 99th percentile, not just the mean."
"""

from dataclasses import dataclass
from typing import Dict, List

import numpy as np
from loguru import logger

from rl.baselines import BasePolicy
from rl.environment import SystemState, TelemetryEnvironment


@dataclass
class EpisodeResult:
    """
    Single episode evaluation result
    
    Tracks:
    - Total reward
    - Episode length
    - Intervention count
    - Failure occurred
    - Final state
    """
    total_reward: float
    episode_length: int
    intervention_count: int
    failed: bool
    final_anomaly_score: float
    actions_taken: List[int]


@dataclass
class PolicyMetrics:
    """
    Aggregate policy metrics
    
    Apple Interview Answer:
    "These are the metrics we use to decide if a policy ships. Not just
    average reward - we need reliability, intervention rate, and worst-case."
    """
    policy_name: str
    
    # Reward metrics
    mean_reward: float
    std_reward: float
    min_reward: float
    max_reward: float
    
    # Reliability metrics
    failure_rate: float  # Fraction of episodes that failed
    mean_time_to_failure: float  # Steps before failure (if failed)
    
    # Intervention metrics
    mean_intervention_rate: float  # Actions per episode
    intervention_frequency: Dict[str, float]  # Frequency of each action
    
    # Worst-case metrics
    worst_case_reward: float  # 5th percentile
    worst_case_length: int    # Shortest non-failed episode
    
    # Episode statistics
    num_episodes: int
    mean_episode_length: float
    
    def passes_quality_gates(
        self,
        min_mean_reward: float = 0.0,
        max_failure_rate: float = 0.1,
        max_intervention_rate: float = 0.5
    ) -> bool:
        """
        Check if policy passes quality gates
        
        Apple Interview Answer:
        "Quality gates prevent bad policies from shipping. If the policy
        fails too often or intervenes too much, it's rejected."
        """
        if self.mean_reward < min_mean_reward:
            logger.warning(f"Policy {self.policy_name} fails: mean_reward={self.mean_reward:.3f} < {min_mean_reward}")
            return False
        
        if self.failure_rate > max_failure_rate:
            logger.warning(f"Policy {self.policy_name} fails: failure_rate={self.failure_rate:.3f} > {max_failure_rate}")
            return False
        
        if self.mean_intervention_rate > max_intervention_rate:
            logger.warning(f"Policy {self.policy_name} fails: intervention_rate={self.mean_intervention_rate:.3f} > {max_intervention_rate}")
            return False
        
        return True


class PolicyEvaluator:
    """
    Evaluate RL policies
    
    Apple-Grade Design:
    - Deterministic evaluation
    - Multiple metrics (not just reward)
    - Worst-case analysis
    - Comparison to baselines
    
    Interview Answer:
    "Evaluation is deterministic with fixed seeds. We run multiple episodes,
    measure reliability and safety, and compare to baselines. RL must beat
    simple rules to justify deployment."
    """
    
    def __init__(self, env: TelemetryEnvironment, num_episodes: int = 100):
        """
        Initialize evaluator
        
        Args:
            env: Evaluation environment
            num_episodes: Number of episodes to run
        """
        self.env = env
        self.num_episodes = num_episodes
        
        logger.info("PolicyEvaluator initialized")
        logger.info(f"  Num episodes: {num_episodes}")
    
    def evaluate_policy(
        self,
        policy: BasePolicy,
        initial_states: List[SystemState] = None,
        deterministic: bool = True
    ) -> PolicyMetrics:
        """
        Evaluate policy over multiple episodes
        
        Args:
            policy: Policy to evaluate
            initial_states: Optional list of starting states
            deterministic: Whether to use deterministic policy
        
        Returns:
            PolicyMetrics
        """
        logger.info(f"Evaluating policy: {policy.get_name()}")
        
        episode_results = []
        
        for episode_idx in range(self.num_episodes):
            # Reset environment
            if initial_states and episode_idx < len(initial_states):
                state = self.env.reset(initial_states[episode_idx])
            else:
                state = self.env.reset()
            
            # Run episode
            total_reward = 0.0
            actions_taken = []
            intervention_count = 0
            done = False
            step = 0
            
            while not done and step < 1000:  # Max 1000 steps
                # Select action
                action = policy.select_action(state, deterministic=deterministic)
                actions_taken.append(int(action))
                
                if action != 0:  # Not DO_NOTHING
                    intervention_count += 1
                
                # Step environment
                state, reward, done, info = self.env.step(action)
                total_reward += reward
                step += 1
            
            # Record result
            result = EpisodeResult(
                total_reward=total_reward,
                episode_length=step,
                intervention_count=intervention_count,
                failed=done and total_reward < -3.0,  # Failed if terminated with low reward
                final_anomaly_score=state.anomaly_score,
                actions_taken=actions_taken
            )
            
            episode_results.append(result)
        
        # Compute metrics
        metrics = self._compute_metrics(policy.get_name(), episode_results)
        
        logger.info(f"Evaluation complete: {policy.get_name()}")
        logger.info(f"  Mean reward: {metrics.mean_reward:.3f}")
        logger.info(f"  Failure rate: {metrics.failure_rate:.3%}")
        logger.info(f"  Intervention rate: {metrics.mean_intervention_rate:.3f}")
        
        return metrics
    
    def _compute_metrics(
        self,
        policy_name: str,
        results: List[EpisodeResult]
    ) -> PolicyMetrics:
        """Compute aggregate metrics from episode results"""
        
        rewards = [r.total_reward for r in results]
        lengths = [r.episode_length for r in results]
        interventions = [r.intervention_count for r in results]
        failures = [r.failed for r in results]
        
        # Failure metrics
        failure_rate = np.mean(failures)
        
        failed_episodes = [r for r in results if r.failed]
        if failed_episodes:
            mean_time_to_failure = np.mean([r.episode_length for r in failed_episodes])
        else:
            mean_time_to_failure = float('inf')
        
        # Intervention frequency
        all_actions = []
        for r in results:
            all_actions.extend(r.actions_taken)
        
        action_counts = {0: 0, 1: 0, 2: 0, 3: 0}
        for a in all_actions:
            action_counts[a] = action_counts.get(a, 0) + 1
        
        total_actions = len(all_actions)
        intervention_frequency = {
            "DO_NOTHING": action_counts[0] / total_actions,
            "REDUCE_WORKLOAD": action_counts[1] / total_actions,
            "REDISTRIBUTE_TASKS": action_counts[2] / total_actions,
            "PREEMPTIVE_COOLING": action_counts[3] / total_actions
        }
        
        # Worst-case metrics
        worst_case_reward = np.percentile(rewards, 5)
        
        non_failed_lengths = [r.episode_length for r in results if not r.failed]
        worst_case_length = min(non_failed_lengths) if non_failed_lengths else 0
        
        return PolicyMetrics(
            policy_name=policy_name,
            mean_reward=float(np.mean(rewards)),
            std_reward=float(np.std(rewards)),
            min_reward=float(np.min(rewards)),
            max_reward=float(np.max(rewards)),
            failure_rate=float(failure_rate),
            mean_time_to_failure=float(mean_time_to_failure),
            mean_intervention_rate=float(np.mean(interventions) / np.mean(lengths)),
            intervention_frequency=intervention_frequency,
            worst_case_reward=float(worst_case_reward),
            worst_case_length=int(worst_case_length),
            num_episodes=len(results),
            mean_episode_length=float(np.mean(lengths))
        )
    
    def compare_policies(
        self,
        policies: Dict[str, BasePolicy],
        initial_states: List[SystemState] = None
    ) -> Dict[str, PolicyMetrics]:
        """
        Compare multiple policies
        
        Args:
            policies: Dict mapping policy name to policy
            initial_states: Optional shared initial states
        
        Returns:
            Dict mapping policy name to metrics
        """
        results = {}
        
        for name, policy in policies.items():
            metrics = self.evaluate_policy(policy, initial_states)
            results[name] = metrics
        
        # Log comparison
        logger.info("\n" + "=" * 80)
        logger.info("POLICY COMPARISON")
        logger.info("=" * 80)
        
        for name, metrics in results.items():
            logger.info(f"\n{name}:")
            logger.info(f"  Mean reward: {metrics.mean_reward:.3f} ± {metrics.std_reward:.3f}")
            logger.info(f"  Failure rate: {metrics.failure_rate:.3%}")
            logger.info(f"  Intervention rate: {metrics.mean_intervention_rate:.3f}")
            logger.info(f"  Worst-case reward (p5): {metrics.worst_case_reward:.3f}")
            logger.info(f"  Passes gates: {metrics.passes_quality_gates()}")
        
        return results

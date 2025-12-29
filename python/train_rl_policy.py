"""
Offline RL Policy Trainer

Apple-Grade Training:
- Train on logged historical data ONLY
- Deterministic replay with seeds
- Compare to baselines before accepting
- Track reward curves
- Quality gates before deployment

Interview Answer:
"This is offline RL. We train on historical logs, not live systems.
The agent never interacts with real hardware during training. We
compare to baselines and only deploy if RL beats simple rules."
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from rl.agents.dqn import DQNAgent
from rl.baselines import get_baseline_policies
from rl.environment import SystemState, TelemetryEnvironment, Transition
from rl.evaluation import PolicyEvaluator
from rl.safety import PolicySafetyLayer


def load_historical_data(data_dir: str = "python/data/features") -> List[SystemState]:
    """
    Load historical telemetry as states
    
    Args:
        data_dir: Directory with Phase 3 feature files
    
    Returns:
        List of SystemState objects
    """
    logger.info(f"Loading historical data from {data_dir}")
    
    states = []
    data_path = Path(data_dir)
    
    if not data_path.exists():
        logger.warning(f"Data directory not found: {data_dir}")
        return states
    
    # Load all feature JSON files
    for date_dir in sorted(data_path.glob("*")):
        if not date_dir.is_dir():
            continue
        
        for feature_file in date_dir.glob("*.json"):
            try:
                with open(feature_file, 'r') as f:
                    feature_data = json.load(f)
                
                # Extract features
                if "windowed_features" in feature_data:
                    features = feature_data["windowed_features"]
                    state = SystemState.from_features(features)
                    states.append(state)
            
            except Exception as e:
                logger.error(f"Failed to load {feature_file}: {e}")
    
    logger.info(f"Loaded {len(states)} historical states")
    
    return states


def generate_offline_transitions(
    states: List[SystemState],
    env: TelemetryEnvironment
) -> List[Transition]:
    """
    Generate transitions from historical states
    
    Defensive:
    - Uses environment simulation
    - Deterministic with seed
    - Creates (s, a, r, s') tuples
    
    Interview Answer:
    "We simulate transitions from historical states. This creates
    synthetic experience for offline training. The agent doesn't
    interact with real systems - it learns from these logged transitions."
    """
    logger.info("Generating offline transitions...")
    
    transitions = []
    
    for i in range(len(states) - 1):
        current_state = states[i]
        next_state = states[i + 1]
        
        # Simulate different actions
        for action_idx in range(4):  # Try all 4 actions
            env.reset(current_state)
            _, reward, done, _ = env.step(action_idx, next_state=next_state)
            
            transition = Transition(
                state=current_state,
                action=action_idx,
                reward=reward,
                next_state=next_state,
                done=done
            )
            
            transitions.append(transition)
    
    logger.info(f"Generated {len(transitions)} transitions")
    
    return transitions


def train_dqn_offline(
    agent: DQNAgent,
    transitions: List[Transition],
    num_epochs: int = 100,
    batch_size: int = 64
) -> List[float]:
    """
    Train DQN on offline data
    
    Args:
        agent: DQN agent
        transitions: Offline transitions
        num_epochs: Number of training epochs
        batch_size: Batch size
    
    Returns:
        List of losses per epoch
    """
    logger.info("Training DQN offline...")
    logger.info(f"  Num epochs: {num_epochs}")
    logger.info(f"  Batch size: {batch_size}")
    logger.info(f"  Num transitions: {len(transitions)}")
    
    # Add all transitions to replay buffer
    for transition in transitions:
        agent.add_transition(transition)
    
    logger.info(f"Replay buffer size: {len(agent.replay_buffer)}")
    
    # Training loop
    epoch_losses = []
    
    for epoch in range(num_epochs):
        epoch_loss = 0.0
        num_steps = 0
        
        # Multiple gradient steps per epoch
        steps_per_epoch = len(transitions) // batch_size
        
        for _ in range(steps_per_epoch):
            loss = agent.train_step()
            
            if loss is not None:
                epoch_loss += loss
                num_steps += 1
        
        avg_loss = epoch_loss / max(1, num_steps)
        epoch_losses.append(avg_loss)
        
        if (epoch + 1) % 10 == 0:
            stats = agent.get_statistics()
            logger.info(f"Epoch {epoch + 1}/{num_epochs}: "
                       f"loss={avg_loss:.4f}, epsilon={stats['epsilon']:.4f}")
    
    logger.info("Training complete")
    
    return epoch_losses


def plot_training_curves(
    losses: List[float],
    output_path: str = "python/plots/rl/training_curves.png"
):
    """Plot training loss curve"""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    plt.figure(figsize=(10, 6))
    plt.plot(losses, label="Training Loss")
    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.title("DQN Training Curve (Offline)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    logger.info(f"Training curve saved: {output_path}")


def main():
    """
    Main training pipeline
    
    Apple-Grade Pipeline:
    1. Load historical states
    2. Generate offline transitions
    3. Train DQN agent
    4. Evaluate against baselines
    5. Check quality gates
    6. Save if passes
    """
    logger.info("=" * 80)
    logger.info("OFFLINE RL TRAINING")
    logger.info("=" * 80)
    
    # Step 1: Load historical data
    states = load_historical_data()
    
    if len(states) < 100:
        logger.warning("Not enough historical data for training!")
        logger.warning("Run Phase 3 analytics first to generate feature data")
        return
    
    # Step 2: Create environment
    env = TelemetryEnvironment(seed=42)
    
    # Step 3: Generate offline transitions
    transitions = generate_offline_transitions(states, env)
    
    # Step 4: Initialize DQN agent
    agent = DQNAgent(
        state_dim=5,
        action_dim=4,
        learning_rate=1e-3,
        gamma=0.95,
        seed=42
    )
    
    # Step 5: Train DQN
    losses = train_dqn_offline(agent, transitions, num_epochs=100)
    
    # Step 6: Plot training curve
    plot_training_curves(losses)
    
    # Step 7: Evaluate agent
    logger.info("\n" + "=" * 80)
    logger.info("POLICY EVALUATION")
    logger.info("=" * 80)
    
    evaluator = PolicyEvaluator(env, num_episodes=50)
    
    # Get baselines
    baselines = get_baseline_policies()
    
    # Add DQN to comparison
    policies = {"DQN": agent, **baselines}
    
    # Compare policies
    results = evaluator.compare_policies(policies, initial_states=states[:50])
    
    # Step 8: Check quality gates
    dqn_metrics = results["DQN"]
    
    if dqn_metrics.passes_quality_gates():
        logger.info("\n✅ DQN PASSES QUALITY GATES")
        
        # Compare to best baseline
        baseline_rewards = [m.mean_reward for name, m in results.items() if name != "DQN"]
        best_baseline_reward = max(baseline_rewards) if baseline_rewards else -float('inf')
        
        if dqn_metrics.mean_reward > best_baseline_reward:
            logger.info(f"✅ DQN beats best baseline ({dqn_metrics.mean_reward:.3f} > {best_baseline_reward:.3f})")
            
            # Save model
            model_path = "python/models/rl_policy_dqn.pt"
            Path(model_path).parent.mkdir(parents=True, exist_ok=True)
            agent.save(model_path)
            
            logger.info(f"\n✅ MODEL SAVED: {model_path}")
        else:
            logger.warning(f"\n⚠️  DQN does NOT beat baselines ({dqn_metrics.mean_reward:.3f} <= {best_baseline_reward:.3f})")
            logger.warning("Use threshold or anomaly-focused baseline instead")
    else:
        logger.warning("\n❌ DQN FAILS QUALITY GATES")
        logger.warning("Model NOT saved - does not meet deployment criteria")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
RL Policy Inference Script

Called by Java service for policy inference.
Accepts state features via CLI args, returns JSON response.

Usage:
    python rl_inference.py --state '{"cpu_usage": 75, ...}' --model-id latest --policy-id latest

Output JSON:
{
    "action": 1,
    "action_name": "REDUCE_WORKLOAD",
    "confidence": 0.85,
    "safety_override": false,
    "safety_reason": null,
    "expected_reward": 0.3,
    "explanation": "High CPU load detected",
    "model_id": "anomaly_model_v1",
    "policy_id": "dqn_v1",
    "policy_version": "1.0.0"
}
"""

import argparse
import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from rl.environment import SystemState, SystemAction
from rl.baselines import ThresholdPolicy
from rl.safety import PolicySafetyLayer


def load_policy(policy_id: str):
    """Load policy from registry"""
    if policy_id == "latest" or policy_id == "threshold_baseline":
        # Default to threshold baseline
        return ThresholdPolicy()
    
    # TODO: Load from model registry
    # from rl.agents.dqn import DQNAgent
    # agent = DQNAgent()
    # agent.load(f"models/{policy_id}.pt")
    # return agent
    
    return ThresholdPolicy()


def infer_action(state_json: str, model_id: str, policy_id: str, apply_safety: bool) -> dict:
    """
    Perform policy inference
    
    Args:
        state_json: JSON string with state features
        model_id: Model ID for anomaly detection
        policy_id: Policy ID for action selection
        apply_safety: Whether to apply safety layer
    
    Returns:
        Dict with action, confidence, safety info, etc.
    """
    
    # Parse state
    state_dict = json.loads(state_json)
    state = SystemState.from_features(state_dict)
    
    # Load policy
    policy = load_policy(policy_id)
    
    # Get policy action
    proposed_action = policy.select_action(state, deterministic=True)
    
    # Apply safety layer if requested
    safety_override = False
    safety_reason = None
    final_action = proposed_action
    
    if apply_safety:
        safety_layer = PolicySafetyLayer()
        final_action, safety_override, safety_reason = safety_layer.validate_action(
            state, proposed_action, current_step=0
        )
    
    # Build explanation
    explanation = build_explanation(state, final_action, safety_override, safety_reason)
    
    # Estimate expected reward (simplified)
    expected_reward = estimate_reward(state, final_action)
    
    # Build response
    response = {
        "action": int(final_action),
        "action_name": final_action.name,
        "confidence": 0.85,  # TODO: Get from policy if available
        "safety_override": safety_override,
        "safety_reason": safety_reason,
        "expected_reward": expected_reward,
        "explanation": explanation,
        "model_id": model_id,
        "policy_id": policy_id,
        "policy_version": "1.0.0"
    }
    
    return response


def build_explanation(state: SystemState, action: SystemAction, override: bool, reason: str) -> str:
    """Build human-readable explanation"""
    
    if override:
        return f"Safety layer override: {reason}"
    
    if action == SystemAction.DO_NOTHING:
        return "System is stable, no intervention needed"
    elif action == SystemAction.REDUCE_WORKLOAD:
        if state.cpu_load > 0.8:
            return f"High CPU load ({state.cpu_load:.1%}) detected, reducing workload"
        elif state.anomaly_score > 0.7:
            return f"High anomaly score ({state.anomaly_score:.2f}) detected, reducing workload"
        else:
            return "Reducing workload based on policy recommendation"
    elif action == SystemAction.REDISTRIBUTE_TASKS:
        return "Redistributing tasks to balance load across cores"
    elif action == SystemAction.PREEMPTIVE_COOLING:
        return f"Temperature trend ({state.temp_trend:+.2f}) suggests preemptive cooling"
    else:
        return "Policy recommendation"


def estimate_reward(state: SystemState, action: SystemAction) -> float:
    """Estimate expected reward (simplified)"""
    
    # Simple heuristic: reward based on state risk
    risk = (state.cpu_load + state.memory_pressure + state.anomaly_score) / 3.0
    
    if action == SystemAction.DO_NOTHING:
        if risk < 0.5:
            return 1.0  # Good to do nothing when stable
        else:
            return -0.5  # Bad to do nothing when risky
    else:
        if risk > 0.5:
            return 0.5  # Good to intervene when risky
        else:
            return -0.1  # Overreaction penalty
    
    return 0.0


def main():
    parser = argparse.ArgumentParser(description="RL Policy Inference")
    parser.add_argument("--state", required=True, help="State features as JSON string")
    parser.add_argument("--model-id", default="latest", help="Model ID for anomaly detection")
    parser.add_argument("--policy-id", default="latest", help="Policy ID for action selection")
    parser.add_argument("--apply-safety", default="true", help="Apply safety layer (true/false)")
    
    args = parser.parse_args()
    
    # Parse safety flag
    apply_safety = args.apply_safety.lower() in ["true", "1", "yes"]
    
    try:
        # Perform inference
        result = infer_action(
            state_json=args.state,
            model_id=args.model_id,
            policy_id=args.policy_id,
            apply_safety=apply_safety
        )
        
        # Output JSON to stdout
        print(json.dumps(result))
        
        sys.exit(0)
        
    except Exception as e:
        # Error response
        error_response = {
            "error": str(e),
            "action": 0,
            "action_name": "DO_NOTHING",
            "confidence": 0.0,
            "safety_override": True,
            "safety_reason": f"Inference error: {str(e)}",
            "expected_reward": 0.0,
            "explanation": "Error during inference, defaulting to DO_NOTHING"
        }
        
        print(json.dumps(error_response))
        
        sys.exit(1)


if __name__ == "__main__":
    main()

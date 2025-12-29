"""
Policy Safety Layer

Apple-Grade Guardrails:
- Hard-coded safety constraints
- Override policy when needed
- Reject actions outside safe bounds
- Log all safety overrides

Interview Answer:
"The safety layer sits between the policy and execution. If the policy
suggests an unsafe action, we override it. This is non-negotiable -
safety rules are hard-coded, not learned."
"""

from dataclasses import dataclass
from typing import Dict, Optional

from loguru import logger

from rl.environment import SystemAction, SystemState


@dataclass
class SafetyConstraints:
    """
    Hard-coded safety bounds
    
    Apple Interview Answer:
    "These are engineering constraints, not learned. They come from
    hardware specs, SRE runbooks, and incident post-mortems."
    """
    # Maximum CPU threshold before forced intervention
    max_cpu_load: float = 0.95
    
    # Maximum memory pressure
    max_memory_pressure: float = 0.95
    
    # Maximum temperature trend (rate of change)
    max_temp_trend: float = 0.8
    
    # Minimum anomaly score to allow DO_NOTHING
    min_anomaly_for_action: float = 0.4
    
    # Maximum anomaly score before forcing action
    max_anomaly_score: float = 0.85
    
    # Minimum time between interventions (steps)
    min_intervention_gap: int = 5


class PolicySafetyLayer:
    """
    Safety wrapper around RL policy
    
    Defensive:
    - Validates all actions
    - Overrides unsafe decisions
    - Logs all interventions
    - Never fails silently
    
    Apple Interview Answer:
    "This is the difference between research and production. Research
    focuses on optimal performance. Production focuses on 'never make
    things worse.' This layer enforces that."
    """
    
    def __init__(
        self,
        constraints: Optional[SafetyConstraints] = None,
        enable_logging: bool = True
    ):
        """
        Initialize safety layer
        
        Args:
            constraints: Safety constraints (defaults if None)
            enable_logging: Whether to log safety overrides
        """
        self.constraints = constraints or SafetyConstraints()
        self.enable_logging = enable_logging
        
        # Track intervention history
        self.last_intervention_step: int = -100
        self.total_overrides: int = 0
        self.override_reasons: Dict[str, int] = {}
        
        logger.info("PolicySafetyLayer initialized")
        logger.info(f"  Max CPU: {self.constraints.max_cpu_load}")
        logger.info(f"  Max memory: {self.constraints.max_memory_pressure}")
        logger.info(f"  Max anomaly: {self.constraints.max_anomaly_score}")
    
    def validate_action(
        self,
        state: SystemState,
        proposed_action: SystemAction,
        current_step: int
    ) -> tuple[SystemAction, bool, Optional[str]]:
        """
        Validate and potentially override action
        
        Args:
            state: Current system state
            proposed_action: Action suggested by policy
            current_step: Current timestep
        
        Returns:
            (final_action, was_overridden, reason)
        
        Interview Answer:
        "We check multiple safety conditions. If any are violated, we
        override the policy. This might mean forcing an action when the
        policy says do nothing, or blocking an action that's too aggressive."
        """
        override_reason = None
        final_action = proposed_action
        was_overridden = False
        
        # Check 1: CPU overload - must reduce workload
        if state.cpu_load >= self.constraints.max_cpu_load:
            if proposed_action != SystemAction.REDUCE_WORKLOAD:
                final_action = SystemAction.REDUCE_WORKLOAD
                override_reason = "CPU overload requires workload reduction"
                was_overridden = True
        
        # Check 2: Memory pressure - must redistribute
        if state.memory_pressure >= self.constraints.max_memory_pressure:
            if proposed_action == SystemAction.DO_NOTHING:
                final_action = SystemAction.REDISTRIBUTE_TASKS
                override_reason = "Memory pressure requires task redistribution"
                was_overridden = True
        
        # Check 3: Temperature trend - must cool
        if state.temp_trend >= self.constraints.max_temp_trend:
            if proposed_action != SystemAction.PREEMPTIVE_COOLING:
                final_action = SystemAction.PREEMPTIVE_COOLING
                override_reason = "Temperature trend requires cooling"
                was_overridden = True
        
        # Check 4: High anomaly - cannot do nothing
        if state.anomaly_score >= self.constraints.max_anomaly_score:
            if proposed_action == SystemAction.DO_NOTHING:
                # Choose action based on state
                if state.cpu_load > 0.7:
                    final_action = SystemAction.REDUCE_WORKLOAD
                elif state.temp_trend > 0.5:
                    final_action = SystemAction.PREEMPTIVE_COOLING
                else:
                    final_action = SystemAction.REDISTRIBUTE_TASKS
                
                override_reason = "High anomaly score forbids inaction"
                was_overridden = True
        
        # Check 5: Low anomaly - prevent overreaction
        if state.anomaly_score < self.constraints.min_anomaly_for_action:
            if proposed_action != SystemAction.DO_NOTHING:
                final_action = SystemAction.DO_NOTHING
                override_reason = "Low anomaly - prevent overreaction"
                was_overridden = True
        
        # Check 6: Intervention gap - prevent thrashing
        steps_since_last = current_step - self.last_intervention_step
        
        if steps_since_last < self.constraints.min_intervention_gap:
            if proposed_action != SystemAction.DO_NOTHING:
                final_action = SystemAction.DO_NOTHING
                override_reason = f"Too soon since last intervention ({steps_since_last} < {self.constraints.min_intervention_gap})"
                was_overridden = True
        
        # Track intervention
        if final_action != SystemAction.DO_NOTHING:
            self.last_intervention_step = current_step
        
        # Log override
        if was_overridden:
            self.total_overrides += 1
            self.override_reasons[override_reason] = \
                self.override_reasons.get(override_reason, 0) + 1
            
            if self.enable_logging:
                logger.warning(f"Safety override: {proposed_action.name} → {final_action.name}")
                logger.warning(f"  Reason: {override_reason}")
                logger.warning(f"  State: cpu={state.cpu_load:.2f}, mem={state.memory_pressure:.2f}, "
                             f"temp_trend={state.temp_trend:.2f}, anomaly={state.anomaly_score:.2f}")
        
        return final_action, was_overridden, override_reason
    
    def get_statistics(self) -> Dict:
        """
        Get safety statistics
        
        Returns:
            Dict with override counts and reasons
        """
        return {
            "total_overrides": self.total_overrides,
            "override_reasons": dict(self.override_reasons),
            "last_intervention_step": self.last_intervention_step
        }
    
    def reset_statistics(self):
        """Reset tracking statistics"""
        self.total_overrides = 0
        self.override_reasons = {}
        self.last_intervention_step = -100
        
        logger.info("Safety statistics reset")

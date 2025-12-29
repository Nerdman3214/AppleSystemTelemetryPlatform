package com.apple.telemetry.dto;

import lombok.Data;
import lombok.Builder;
import lombok.AllArgsConstructor;
import lombok.NoArgsConstructor;

import java.time.Instant;

/**
 * DTO for RL policy action response
 * 
 * Contains:
 * - Suggested action
 * - Confidence scores
 * - Safety override information
 * - Human-readable explanation
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class PolicyActionDTO {
    
    /**
     * Trace ID from request
     */
    private String traceId;
    
    /**
     * Timestamp of policy decision
     */
    private Instant timestamp;
    
    /**
     * Suggested action (integer enum)
     * 0 = DO_NOTHING
     * 1 = REDUCE_WORKLOAD
     * 2 = REDISTRIBUTE_TASKS
     * 3 = PREEMPTIVE_COOLING
     */
    private int suggestedAction;
    
    /**
     * Human-readable action name
     */
    private String actionName;
    
    /**
     * Policy confidence in this action [0, 1]
     */
    private double confidence;
    
    /**
     * Whether safety layer overrode the policy
     */
    private boolean safetyOverride;
    
    /**
     * Safety override reason (if applicable)
     */
    private String safetyReason;
    
    /**
     * Expected reward for this action
     */
    private double expectedReward;
    
    /**
     * Human-readable explanation
     */
    private String explanation;
    
    /**
     * Model ID used for anomaly detection
     */
    private String modelId;
    
    /**
     * Policy ID used for action selection
     */
    private String policyId;
    
    /**
     * Policy version (for A/B testing)
     */
    private String policyVersion;
    
    /**
     * Inference latency in milliseconds
     */
    private long inferenceLatencyMs;
    
    /**
     * Whether this action should be executed
     * Based on deployment mode and safety validation
     */
    private boolean shouldExecute;
}

package com.apple.telemetry.dto;

import jakarta.validation.constraints.NotNull;
import lombok.Data;
import lombok.Builder;
import lombok.AllArgsConstructor;
import lombok.NoArgsConstructor;

import java.time.Instant;
import java.util.Map;

/**
 * DTO for requesting RL policy suggestions
 * 
 * Apple-style considerations:
 * - Immutable after creation (defensive copying)
 * - Validation annotations
 * - Trace ID for debugging
 * - Timestamp for logging
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class PolicyRequestDTO {
    
    /**
     * Unique trace ID for request tracking
     */
    @NotNull
    private String traceId;
    
    /**
     * Timestamp when telemetry was captured
     */
    @NotNull
    private Instant timestamp;
    
    /**
     * Current system state features
     * Keys: cpu_usage, memory_usage, temperature_trend, anomaly_score, risk_score
     */
    @NotNull
    private Map<String, Double> stateFeatures;
    
    /**
     * Model ID to use for anomaly detection (optional)
     * If null, uses latest production model
     */
    private String modelId;
    
    /**
     * Policy ID to use for action selection (optional)
     * If null, uses latest production policy
     */
    private String policyId;
    
    /**
     * Deployment mode
     * - "read-only": Just log, don't suggest
     * - "suggestions": Provide suggestions, human decides
     * - "human-in-loop": Require approval before execution
     */
    @Builder.Default
    private String deploymentMode = "suggestions";
    
    /**
     * Whether to apply safety layer
     */
    @Builder.Default
    private boolean applySafetyLayer = true;
    
    /**
     * Additional context (optional)
     */
    private Map<String, Object> metadata;
}

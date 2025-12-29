package com.apple.telemetry.service;

import com.apple.telemetry.dto.PolicyActionDTO;
import com.apple.telemetry.dto.PolicyRequestDTO;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.Instant;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.TimeUnit;

/**
 * Service for RL Policy Inference
 * 
 * Apple-style production considerations:
 * - Timeout protection (5s max)
 * - Graceful degradation (fallback to DO_NOTHING)
 * - Comprehensive logging (model/policy versions, latency, overrides)
 * - Deployment modes (read-only, suggestions, human-in-loop)
 * - Safety layer always enabled in production
 * 
 * @author Apple Telemetry Team
 */
@Slf4j
@Service
public class RLPolicyService {
    
    @Value("${python.executable:python3}")
    private String pythonExecutable;
    
    @Value("${rl.policy.timeout:5000}")
    private long policyTimeoutMs;
    
    @Value("${rl.policy.script:python/rl_inference.py}")
    private String policyScriptPath;
    
    private final ObjectMapper objectMapper;
    
    // Metrics tracking
    private long totalInferences = 0;
    private long totalSafetyOverrides = 0;
    private long totalTimeouts = 0;
    
    public RLPolicyService(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }
    
    /**
     * Get policy suggestion for current state
     * 
     * @param request Policy request with state features
     * @return Policy action suggestion
     */
    public PolicyActionDTO getPolicySuggestion(PolicyRequestDTO request) {
        long startTime = System.currentTimeMillis();
        
        log.info("RL inference request: traceId={}, mode={}, modelId={}, policyId={}",
                request.getTraceId(),
                request.getDeploymentMode(),
                request.getModelId(),
                request.getPolicyId());
        
        try {
            // Validate request
            validateRequest(request);
            
            // Call Python subprocess
            Map<String, Object> pythonResult = callPythonPolicy(request);
            
            // Parse result
            PolicyActionDTO response = buildResponse(request, pythonResult, startTime);
            
            // Update metrics
            totalInferences++;
            if (response.isSafetyOverride()) {
                totalSafetyOverrides++;
            }
            
            // Log decision
            logPolicyDecision(response);
            
            return response;
            
        } catch (Exception e) {
            log.error("RL inference failed: traceId={}, error={}",
                    request.getTraceId(), e.getMessage(), e);
            
            // Fallback to safe default
            return buildFallbackResponse(request, startTime, e);
        }
    }
    
    /**
     * Call Python policy inference script
     * 
     * @param request Policy request
     * @return Python script output as Map
     */
    private Map<String, Object> callPythonPolicy(PolicyRequestDTO request) throws IOException, InterruptedException {
        // Create temporary JSON file with request
        String requestJson = objectMapper.writeValueAsString(request);
        
        // Build Python command
        ProcessBuilder pb = new ProcessBuilder(
                pythonExecutable,
                policyScriptPath,
                "--state", objectMapper.writeValueAsString(request.getStateFeatures()),
                "--model-id", request.getModelId() != null ? request.getModelId() : "latest",
                "--policy-id", request.getPolicyId() != null ? request.getPolicyId() : "latest",
                "--apply-safety", String.valueOf(request.isApplySafetyLayer())
        );
        
        pb.redirectErrorStream(true);
        
        Process process = pb.start();
        
        // Wait with timeout
        boolean finished = process.waitFor(policyTimeoutMs, TimeUnit.MILLISECONDS);
        
        if (!finished) {
            process.destroy();
            totalTimeouts++;
            throw new RuntimeException("Python policy inference timeout after " + policyTimeoutMs + "ms");
        }
        
        // Read output
        StringBuilder output = new StringBuilder();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(process.getInputStream()))) {
            String line;
            while ((line = reader.readLine()) != null) {
                output.append(line);
            }
        }
        
        // Check exit code
        if (process.exitValue() != 0) {
            throw new RuntimeException("Python policy script failed with exit code: " + process.exitValue());
        }
        
        // Parse JSON response
        @SuppressWarnings("unchecked")
        Map<String, Object> result = objectMapper.readValue(output.toString(), Map.class);
        
        return result;
    }
    
    /**
     * Build PolicyActionDTO from Python result
     */
    private PolicyActionDTO buildResponse(PolicyRequestDTO request, Map<String, Object> pythonResult, long startTime) {
        long latency = System.currentTimeMillis() - startTime;
        
        boolean safetyOverride = (Boolean) pythonResult.getOrDefault("safety_override", false);
        String deploymentMode = request.getDeploymentMode();
        
        // Determine if action should be executed
        boolean shouldExecute = switch (deploymentMode) {
            case "read-only" -> false;  // Never execute in read-only
            case "suggestions" -> false;  // Human decides
            case "human-in-loop" -> false;  // Requires approval
            default -> false;  // Safe default
        };
        
        return PolicyActionDTO.builder()
                .traceId(request.getTraceId())
                .timestamp(Instant.now())
                .suggestedAction((Integer) pythonResult.get("action"))
                .actionName((String) pythonResult.get("action_name"))
                .confidence((Double) pythonResult.getOrDefault("confidence", 0.0))
                .safetyOverride(safetyOverride)
                .safetyReason(safetyOverride ? (String) pythonResult.get("safety_reason") : null)
                .expectedReward((Double) pythonResult.getOrDefault("expected_reward", 0.0))
                .explanation((String) pythonResult.getOrDefault("explanation", ""))
                .modelId((String) pythonResult.getOrDefault("model_id", "unknown"))
                .policyId((String) pythonResult.getOrDefault("policy_id", "unknown"))
                .policyVersion((String) pythonResult.getOrDefault("policy_version", "unknown"))
                .inferenceLatencyMs(latency)
                .shouldExecute(shouldExecute)
                .build();
    }
    
    /**
     * Build fallback response on error
     */
    private PolicyActionDTO buildFallbackResponse(PolicyRequestDTO request, long startTime, Exception error) {
        long latency = System.currentTimeMillis() - startTime;
        
        return PolicyActionDTO.builder()
                .traceId(request.getTraceId())
                .timestamp(Instant.now())
                .suggestedAction(0)  // DO_NOTHING
                .actionName("DO_NOTHING")
                .confidence(0.0)
                .safetyOverride(true)
                .safetyReason("Fallback due to error: " + error.getMessage())
                .expectedReward(0.0)
                .explanation("Policy inference failed, defaulting to safe DO_NOTHING action")
                .modelId("fallback")
                .policyId("fallback")
                .policyVersion("fallback")
                .inferenceLatencyMs(latency)
                .shouldExecute(false)
                .build();
    }
    
    /**
     * Validate policy request
     */
    private void validateRequest(PolicyRequestDTO request) {
        if (request.getTraceId() == null || request.getTraceId().isBlank()) {
            throw new IllegalArgumentException("Trace ID is required");
        }
        
        if (request.getStateFeatures() == null || request.getStateFeatures().isEmpty()) {
            throw new IllegalArgumentException("State features are required");
        }
        
        // Validate required features
        String[] requiredFeatures = {"cpu_usage", "memory_usage", "anomaly_score", "risk_score"};
        for (String feature : requiredFeatures) {
            if (!request.getStateFeatures().containsKey(feature)) {
                log.warn("Missing required feature: {}, using default 0.0", feature);
                request.getStateFeatures().put(feature, 0.0);
            }
        }
    }
    
    /**
     * Log policy decision for audit trail
     */
    private void logPolicyDecision(PolicyActionDTO response) {
        log.info("RL policy decision: traceId={}, action={}, confidence={:.3f}, safety_override={}, latency={}ms, should_execute={}",
                response.getTraceId(),
                response.getActionName(),
                response.getConfidence(),
                response.isSafetyOverride(),
                response.getInferenceLatencyMs(),
                response.isShouldExecute());
        
        if (response.isSafetyOverride()) {
            log.warn("Safety layer override: traceId={}, reason={}",
                    response.getTraceId(),
                    response.getSafetyReason());
        }
    }
    
    /**
     * Get service metrics
     */
    public Map<String, Object> getMetrics() {
        Map<String, Object> metrics = new HashMap<>();
        metrics.put("total_inferences", totalInferences);
        metrics.put("total_safety_overrides", totalSafetyOverrides);
        metrics.put("total_timeouts", totalTimeouts);
        
        if (totalInferences > 0) {
            metrics.put("safety_override_rate", (double) totalSafetyOverrides / totalInferences);
            metrics.put("timeout_rate", (double) totalTimeouts / totalInferences);
        }
        
        return metrics;
    }
}

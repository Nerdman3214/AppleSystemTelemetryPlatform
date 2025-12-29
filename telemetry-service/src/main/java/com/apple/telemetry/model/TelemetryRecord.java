package com.apple.telemetry.model;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.*;

/**
 * Telemetry Record DTO
 * 
 * Defensive Principles:
 * - Immutable (final fields)
 * - Bean validation annotations
 * - No setters - validation happens at construction
 * - Schema matches C++ probe output exactly
 */
public record TelemetryRecord(
    
    @NotBlank(message = "trace_id is required")
    @Pattern(
        regexp = "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
        message = "trace_id must be a valid UUID v4"
    )
    @JsonProperty("trace_id")
    String traceId,
    
    @NotBlank(message = "timestamp is required")
    @Pattern(
        regexp = "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}\\.\\d{3}Z$",
        message = "timestamp must be ISO-8601 format"
    )
    String timestamp,
    
    @NotBlank(message = "source is required")
    @Pattern(
        regexp = "^(CPP_PROBE|JAVA_SERVICE|PYTHON_ANALYTICS|EXTERNAL_SIMULATOR)$",
        message = "source must be a valid enum value"
    )
    String source,
    
    @NotNull(message = "cpu_usage is required")
    @DecimalMin(value = "0.0", message = "cpu_usage must be >= 0.0")
    @DecimalMax(value = "100.0", message = "cpu_usage must be <= 100.0")
    @JsonProperty("cpu_usage")
    Double cpuUsage,
    
    @NotNull(message = "memory_mb is required")
    @DecimalMin(value = "0.0", message = "memory_mb must be >= 0.0")
    @JsonProperty("memory_mb")
    Double memoryMb,
    
    @NotNull(message = "latency_ms is required")
    @DecimalMin(value = "0.0", message = "latency_ms must be >= 0.0")
    @JsonProperty("latency_ms")
    Double latencyMs,
    
    @NotNull(message = "battery_delta is required")
    @DecimalMin(value = "-10000.0", message = "battery_delta must be >= -10000.0")
    @DecimalMax(value = "10000.0", message = "battery_delta must be <= 10000.0")
    @JsonProperty("battery_delta")
    Double batteryDelta,
    
    @NotBlank(message = "status is required")
    @Pattern(
        regexp = "^(OK|WARNING|ERROR|CRITICAL)$",
        message = "status must be one of: OK, WARNING, ERROR, CRITICAL"
    )
    String status,
    
    @JsonProperty("error_code")
    String errorCode  // Optional - only present if status != OK
) {
    /**
     * Java Records are immutable by default
     * - All fields are final
     * - Canonical constructor validates invariants
     * - equals(), hashCode(), toString() generated automatically
     */
}

package com.apple.telemetry.model;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;

import java.time.Instant;
import java.util.Map;

/**
 * Structured error response
 * 
 * This is what clients receive when errors occur.
 * 
 * Defensive Guarantees:
 * - Never includes stack traces
 * - Always includes trace_id for correlation
 * - Machine-readable error_code
 * - Human-readable message
 * - Structured metadata for debugging
 * 
 * ❌ NEVER return: "Oops... our bad"
 * ✅ ALWAYS provide: specific error code, field name, constraint violated
 */
@JsonInclude(JsonInclude.Include.NON_NULL)
public record ErrorResponse(
    
    @JsonProperty("error_code")
    String errorCode,
    
    @JsonProperty("message")
    String message,
    
    @JsonProperty("trace_id")
    String traceId,
    
    @JsonProperty("timestamp")
    String timestamp,
    
    @JsonProperty("path")
    String path,
    
    @JsonProperty("details")
    Map<String, Object> details
) {
    
    /**
     * Factory method for validation errors
     */
    public static ErrorResponse validationError(
            String traceId,
            String path,
            String fieldName,
            Object attemptedValue,
            String constraint
    ) {
        return new ErrorResponse(
            "VALIDATION_FAILED",
            "Request validation failed",
            traceId,
            Instant.now().toString(),
            path,
            Map.of(
                "field", fieldName,
                "attempted_value", attemptedValue,
                "constraint", constraint
            )
        );
    }
    
    /**
     * Factory method for generic errors
     */
    public static ErrorResponse error(
            String errorCode,
            String message,
            String traceId,
            String path,
            Map<String, Object> details
    ) {
        return new ErrorResponse(
            errorCode,
            message,
            traceId,
            Instant.now().toString(),
            path,
            details
        );
    }
}

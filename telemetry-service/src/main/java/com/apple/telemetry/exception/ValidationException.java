package com.apple.telemetry.exception;

/**
 * Thrown when telemetry data fails validation
 * 
 * Examples:
 * - CPU usage out of range [0.0, 100.0]
 * - Memory value negative
 * - Missing required fields
 * - Invalid trace_id format
 * 
 * Never use generic "validation failed" - always specify field and constraint
 */
public class ValidationException extends TelemetryException {
    
    private final String fieldName;
    private final Object attemptedValue;
    private final String constraint;
    
    public ValidationException(
            String message, 
            String traceId, 
            String fieldName,
            Object attemptedValue,
            String constraint
    ) {
        super(message, traceId, "VALIDATION_FAILED");
        this.fieldName = fieldName;
        this.attemptedValue = attemptedValue;
        this.constraint = constraint;
    }
    
    public String getFieldName() {
        return fieldName;
    }
    
    public Object getAttemptedValue() {
        return attemptedValue;
    }
    
    public String getConstraint() {
        return constraint;
    }
}

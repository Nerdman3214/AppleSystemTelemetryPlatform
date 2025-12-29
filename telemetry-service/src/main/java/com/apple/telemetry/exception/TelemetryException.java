package com.apple.telemetry.exception;

/**
 * Base exception for all telemetry-related errors
 * 
 * Defensive Philosophy:
 * - Never use generic RuntimeException
 * - Always include trace_id for correlation
 * - Preserve root cause
 * - Machine-readable error codes
 */
public abstract class TelemetryException extends RuntimeException {
    
    private final String traceId;
    private final String errorCode;
    
    protected TelemetryException(String message, String traceId, String errorCode) {
        super(message);
        this.traceId = traceId;
        this.errorCode = errorCode;
    }
    
    protected TelemetryException(String message, String traceId, String errorCode, Throwable cause) {
        super(message, cause);
        this.traceId = traceId;
        this.errorCode = errorCode;
    }
    
    public String getTraceId() {
        return traceId;
    }
    
    public String getErrorCode() {
        return errorCode;
    }
}

package com.apple.telemetry.exception;

/**
 * Thrown when internal processing fails
 * 
 * Examples:
 * - Failed to persist telemetry
 * - Database write error
 * - File system error
 * - Internal service error
 * 
 * Client receives sanitized error, full details logged internally
 */
public class ProcessingException extends TelemetryException {
    
    public ProcessingException(String message, String traceId) {
        super(message, traceId, "PROCESSING_FAILED");
    }
    
    public ProcessingException(String message, String traceId, Throwable cause) {
        super(message, traceId, "PROCESSING_FAILED", cause);
    }
}

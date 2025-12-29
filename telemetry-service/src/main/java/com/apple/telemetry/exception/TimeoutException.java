package com.apple.telemetry.exception;

/**
 * Thrown when an operation exceeds its SLA/timeout
 * 
 * Examples:
 * - Request processing took > 500ms
 * - Database query timeout
 * - External API call timeout
 * - Resource acquisition timeout
 * 
 * Helps identify performance regressions and bottlenecks
 */
public class TimeoutException extends TelemetryException {
    
    private final long timeoutMs;
    private final long actualMs;
    
    public TimeoutException(
            String message, 
            String traceId, 
            long timeoutMs, 
            long actualMs
    ) {
        super(message, traceId, "TIMEOUT_EXCEEDED");
        this.timeoutMs = timeoutMs;
        this.actualMs = actualMs;
    }
    
    public long getTimeoutMs() {
        return timeoutMs;
    }
    
    public long getActualMs() {
        return actualMs;
    }
}

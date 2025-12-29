package com.apple.telemetry.exception;

/**
 * Thrown when a downstream dependency fails
 * 
 * Examples:
 * - Python analytics service timeout
 * - External API unreachable
 * - Circuit breaker open
 * - Dependency health check failed
 * 
 * System should degrade gracefully, not cascade failure
 */
public class DependencyException extends TelemetryException {
    
    private final String dependencyName;
    
    public DependencyException(String message, String traceId, String dependencyName) {
        super(message, traceId, "DEPENDENCY_FAILED");
        this.dependencyName = dependencyName;
    }
    
    public DependencyException(
            String message, 
            String traceId, 
            String dependencyName, 
            Throwable cause
    ) {
        super(message, traceId, "DEPENDENCY_FAILED", cause);
        this.dependencyName = dependencyName;
    }
    
    public String getDependencyName() {
        return dependencyName;
    }
}

package com.apple.telemetry.exception;

/**
 * Thrown when Python analytics engine execution fails.
 * Defensive: Captures exit code, stderr, and timeout information for debugging.
 */
public class AnalyticsExecutionException extends TelemetryException {
    private final Integer exitCode;
    private final String stderr;
    private final Long executionTimeMs;

    public AnalyticsExecutionException(String message, Integer exitCode, String stderr, Long executionTimeMs, String traceId) {
        super(message, traceId);
        this.exitCode = exitCode;
        this.stderr = stderr;
        this.executionTimeMs = executionTimeMs;
    }

    public Integer getExitCode() {
        return exitCode;
    }

    public String getStderr() {
        return stderr;
    }

    public Long getExecutionTimeMs() {
        return executionTimeMs;
    }

    @Override
    public String toString() {
        return String.format(
            "AnalyticsExecutionException{message='%s', exitCode=%d, executionTimeMs=%d, stderr='%s', traceId='%s'}",
            getMessage(),
            exitCode,
            executionTimeMs,
            stderr != null ? stderr.substring(0, Math.min(100, stderr.length())) : "null",
            getTraceId()
        );
    }
}

package com.apple.telemetry.exception;

/**
 * Thrown when requested feature data does not exist in the feature store.
 * Defensive: Captures the requested path/date for debugging.
 */
public class FeatureNotFoundException extends TelemetryException {
    private final String requestedPath;
    private final String requestedDate;

    public FeatureNotFoundException(String message, String requestedPath, String requestedDate, String traceId) {
        super(message, traceId);
        this.requestedPath = requestedPath;
        this.requestedDate = requestedDate;
    }

    public String getRequestedPath() {
        return requestedPath;
    }

    public String getRequestedDate() {
        return requestedDate;
    }

    @Override
    public String toString() {
        return String.format(
            "FeatureNotFoundException{message='%s', requestedPath='%s', requestedDate='%s', traceId='%s'}",
            getMessage(),
            requestedPath,
            requestedDate,
            getTraceId()
        );
    }
}

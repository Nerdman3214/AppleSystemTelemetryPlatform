package com.apple.telemetry.exception;

/**
 * Thrown when telemetry ingestion fails
 * 
 * Examples:
 * - C++ probe unreachable
 * - Invalid JSON format
 * - Schema mismatch
 * - Network failure during ingestion
 * 
 * This is different from ValidationException - data format is correct,
 * but the ingestion process itself failed
 */
public class TelemetryIngestionException extends TelemetryException {
    
    public TelemetryIngestionException(String message, String traceId) {
        super(message, traceId, "TELEMETRY_INGESTION_FAILED");
    }
    
    public TelemetryIngestionException(String message, String traceId, Throwable cause) {
        super(message, traceId, "TELEMETRY_INGESTION_FAILED", cause);
    }
}

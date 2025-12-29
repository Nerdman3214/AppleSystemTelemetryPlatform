package com.apple.telemetry.model;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.time.Instant;

/**
 * Success response for telemetry ingestion
 * 
 * Confirms that:
 * - Data was accepted
 * - Validation passed
 * - Persistence succeeded
 * - trace_id for correlation
 */
public record TelemetryResponse(
    
    @JsonProperty("trace_id")
    String traceId,
    
    @JsonProperty("status")
    String status,
    
    @JsonProperty("timestamp")
    String timestamp
) {
    
    public static TelemetryResponse accepted(String traceId) {
        return new TelemetryResponse(
            traceId,
            "ACCEPTED",
            Instant.now().toString()
        );
    }
}

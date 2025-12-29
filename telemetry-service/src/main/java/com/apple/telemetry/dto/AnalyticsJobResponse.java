package com.apple.telemetry.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
 * Response for analytics job trigger endpoint.
 * Defensive: Returns job metadata including execution time and status.
 */
public class AnalyticsJobResponse {
    @JsonProperty("trace_id")
    private String traceId;

    @JsonProperty("status")
    private String status;

    @JsonProperty("records_processed")
    private Integer recordsProcessed;

    @JsonProperty("features_generated")
    private Integer featuresGenerated;

    @JsonProperty("invalid_records")
    private Integer invalidRecords;

    @JsonProperty("execution_time_ms")
    private Long executionTimeMs;

    @JsonProperty("message")
    private String message;

    public AnalyticsJobResponse(String traceId, String status, String message) {
        this.traceId = traceId;
        this.status = status;
        this.message = message;
    }

    // Getters and setters
    public String getTraceId() { return traceId; }
    public void setTraceId(String traceId) { this.traceId = traceId; }

    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }

    public Integer getRecordsProcessed() { return recordsProcessed; }
    public void setRecordsProcessed(Integer recordsProcessed) { this.recordsProcessed = recordsProcessed; }

    public Integer getFeaturesGenerated() { return featuresGenerated; }
    public void setFeaturesGenerated(Integer featuresGenerated) { this.featuresGenerated = featuresGenerated; }

    public Integer getInvalidRecords() { return invalidRecords; }
    public void setInvalidRecords(Integer invalidRecords) { this.invalidRecords = invalidRecords; }

    public Long getExecutionTimeMs() { return executionTimeMs; }
    public void setExecutionTimeMs(Long executionTimeMs) { this.executionTimeMs = executionTimeMs; }

    public String getMessage() { return message; }
    public void setMessage(String message) { this.message = message; }
}

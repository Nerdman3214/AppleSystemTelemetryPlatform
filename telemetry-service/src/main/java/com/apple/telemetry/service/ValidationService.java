package com.apple.telemetry.service;

import com.apple.telemetry.exception.ValidationException;
import com.apple.telemetry.model.TelemetryRecord;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.time.format.DateTimeParseException;
import java.util.regex.Pattern;

/**
 * Validation Service - Defensive Programming in Action
 * 
 * Philosophy:
 * - Validate at the boundary (before business logic)
 * - Fail fast with explicit errors
 * - Never accept malformed data
 * - Each validation has a clear constraint message
 * 
 * Validates BEFORE persistence, BEFORE analytics, BEFORE anything
 */
@Service
public class ValidationService {
    
    private static final Pattern UUID_PATTERN = Pattern.compile(
        "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
    );
    
    private static final Pattern ISO8601_PATTERN = Pattern.compile(
        "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}\\.\\d{3}Z$"
    );
    
    @Value("${telemetry.validation.cpu-usage-min}")
    private double cpuMin;
    
    @Value("${telemetry.validation.cpu-usage-max}")
    private double cpuMax;
    
    @Value("${telemetry.validation.memory-min}")
    private double memoryMin;
    
    @Value("${telemetry.validation.latency-min}")
    private double latencyMin;
    
    @Value("${telemetry.validation.battery-delta-max}")
    private double batteryMax;
    
    /**
     * Validate complete telemetry record
     * 
     * @throws ValidationException with specific field, value, and constraint
     */
    public void validate(TelemetryRecord record) {
        validateTraceId(record.traceId());
        validateTimestamp(record.timestamp());
        validateSource(record.source());
        validateCpuUsage(record.cpuUsage(), record.traceId());
        validateMemory(record.memoryMb(), record.traceId());
        validateLatency(record.latencyMs(), record.traceId());
        validateBatteryDelta(record.batteryDelta(), record.traceId());
        validateStatus(record.status());
    }
    
    private void validateTraceId(String traceId) {
        if (traceId == null || traceId.isBlank()) {
            throw new ValidationException(
                "trace_id is required",
                "UNKNOWN",  // No trace_id yet
                "trace_id",
                traceId,
                "non-null, non-blank UUID v4"
            );
        }
        
        if (!UUID_PATTERN.matcher(traceId).matches()) {
            throw new ValidationException(
                "trace_id must be a valid UUID v4",
                traceId,
                "trace_id",
                traceId,
                "UUID v4 format: xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx"
            );
        }
    }
    
    private void validateTimestamp(String timestamp) {
        if (timestamp == null || timestamp.isBlank()) {
            throw new ValidationException(
                "timestamp is required",
                "UNKNOWN",
                "timestamp",
                timestamp,
                "non-null, non-blank ISO-8601 timestamp"
            );
        }
        
        if (!ISO8601_PATTERN.matcher(timestamp).matches()) {
            throw new ValidationException(
                "timestamp must be in ISO-8601 format",
                "UNKNOWN",
                "timestamp",
                timestamp,
                "ISO-8601 format: YYYY-MM-DDTHH:MM:SS.sssZ"
            );
        }
        
        // Defensive: Ensure timestamp is not in the future
        try {
            Instant ts = Instant.parse(timestamp);
            Instant now = Instant.now();
            
            if (ts.isAfter(now)) {
                throw new ValidationException(
                    "timestamp cannot be in the future",
                    "UNKNOWN",
                    "timestamp",
                    timestamp,
                    "timestamp <= current_time"
                );
            }
        } catch (DateTimeParseException e) {
            throw new ValidationException(
                "timestamp failed to parse as ISO-8601",
                "UNKNOWN",
                "timestamp",
                timestamp,
                "valid ISO-8601 timestamp"
            );
        }
    }
    
    private void validateSource(String source) {
        if (source == null || source.isBlank()) {
            throw new ValidationException(
                "source is required",
                "UNKNOWN",
                "source",
                source,
                "non-null, valid enum value"
            );
        }
        
        if (!source.matches("^(CPP_PROBE|JAVA_SERVICE|PYTHON_ANALYTICS|EXTERNAL_SIMULATOR)$")) {
            throw new ValidationException(
                "source must be a valid enum value",
                "UNKNOWN",
                "source",
                source,
                "one of: CPP_PROBE, JAVA_SERVICE, PYTHON_ANALYTICS, EXTERNAL_SIMULATOR"
            );
        }
    }
    
    private void validateCpuUsage(Double cpuUsage, String traceId) {
        if (cpuUsage == null) {
            throw new ValidationException(
                "cpu_usage is required",
                traceId,
                "cpu_usage",
                null,
                "non-null numeric value"
            );
        }
        
        if (Double.isNaN(cpuUsage) || Double.isInfinite(cpuUsage)) {
            throw new ValidationException(
                "cpu_usage must be a finite number",
                traceId,
                "cpu_usage",
                cpuUsage,
                "finite numeric value (not NaN or Infinity)"
            );
        }
        
        if (cpuUsage < cpuMin || cpuUsage > cpuMax) {
            throw new ValidationException(
                String.format("cpu_usage value %.2f is outside valid range", cpuUsage),
                traceId,
                "cpu_usage",
                cpuUsage,
                String.format("[%.1f, %.1f]", cpuMin, cpuMax)
            );
        }
    }
    
    private void validateMemory(Double memoryMb, String traceId) {
        if (memoryMb == null) {
            throw new ValidationException(
                "memory_mb is required",
                traceId,
                "memory_mb",
                null,
                "non-null numeric value"
            );
        }
        
        if (Double.isNaN(memoryMb) || Double.isInfinite(memoryMb)) {
            throw new ValidationException(
                "memory_mb must be a finite number",
                traceId,
                "memory_mb",
                memoryMb,
                "finite numeric value (not NaN or Infinity)"
            );
        }
        
        if (memoryMb < memoryMin) {
            throw new ValidationException(
                String.format("memory_mb value %.2f is negative", memoryMb),
                traceId,
                "memory_mb",
                memoryMb,
                String.format(">= %.1f", memoryMin)
            );
        }
    }
    
    private void validateLatency(Double latencyMs, String traceId) {
        if (latencyMs == null) {
            throw new ValidationException(
                "latency_ms is required",
                traceId,
                "latency_ms",
                null,
                "non-null numeric value"
            );
        }
        
        if (Double.isNaN(latencyMs) || Double.isInfinite(latencyMs)) {
            throw new ValidationException(
                "latency_ms must be a finite number",
                traceId,
                "latency_ms",
                latencyMs,
                "finite numeric value (not NaN or Infinity)"
            );
        }
        
        if (latencyMs < latencyMin) {
            throw new ValidationException(
                String.format("latency_ms value %.2f is negative", latencyMs),
                traceId,
                "latency_ms",
                latencyMs,
                String.format(">= %.1f", latencyMin)
            );
        }
    }
    
    private void validateBatteryDelta(Double batteryDelta, String traceId) {
        if (batteryDelta == null) {
            throw new ValidationException(
                "battery_delta is required",
                traceId,
                "battery_delta",
                null,
                "non-null numeric value"
            );
        }
        
        if (Double.isNaN(batteryDelta) || Double.isInfinite(batteryDelta)) {
            throw new ValidationException(
                "battery_delta must be a finite number",
                traceId,
                "battery_delta",
                batteryDelta,
                "finite numeric value (not NaN or Infinity)"
            );
        }
        
        if (batteryDelta < -batteryMax || batteryDelta > batteryMax) {
            throw new ValidationException(
                String.format("battery_delta value %.2f is outside reasonable range", batteryDelta),
                traceId,
                "battery_delta",
                batteryDelta,
                String.format("[%.1f, %.1f]", -batteryMax, batteryMax)
            );
        }
    }
    
    private void validateStatus(String status) {
        if (status == null || status.isBlank()) {
            throw new ValidationException(
                "status is required",
                "UNKNOWN",
                "status",
                status,
                "non-null, valid enum value"
            );
        }
        
        if (!status.matches("^(OK|WARNING|ERROR|CRITICAL)$")) {
            throw new ValidationException(
                "status must be a valid enum value",
                "UNKNOWN",
                "status",
                status,
                "one of: OK, WARNING, ERROR, CRITICAL"
            );
        }
    }
}

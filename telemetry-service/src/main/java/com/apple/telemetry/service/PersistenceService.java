package com.apple.telemetry.service;

import com.apple.telemetry.exception.ProcessingException;
import com.apple.telemetry.model.TelemetryRecord;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import jakarta.annotation.PostConstruct;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardOpenOption;
import java.time.Instant;

/**
 * Persistence Service - Simple, Reliable, Immutable
 * 
 * Defensive Principles:
 * - Raw telemetry is immutable once written
 * - Failed telemetry is stored separately
 * - Nothing is silently dropped
 * - Append-only (no updates/deletes)
 * - One file per day for manageability
 * 
 * Phase 2: File-based JSON storage (boring but reliable)
 * Phase 3+: Could migrate to PostgreSQL, but file-based proves the pattern
 */
@Service
public class PersistenceService {
    
    private static final Logger logger = LoggerFactory.getLogger(PersistenceService.class);
    
    private final ObjectMapper objectMapper;
    
    @Value("${telemetry.storage.path}")
    private String storagePath;
    
    @Value("${telemetry.storage.failed-path}")
    private String failedPath;
    
    public PersistenceService() {
        this.objectMapper = new ObjectMapper();
        this.objectMapper.enable(SerializationFeature.INDENT_OUTPUT);
    }
    
    @PostConstruct
    public void initialize() {
        try {
            Files.createDirectories(Paths.get(storagePath));
            Files.createDirectories(Paths.get(failedPath));
            logger.info("Persistence directories initialized: storage={}, failed={}", 
                       storagePath, failedPath);
        } catch (IOException e) {
            logger.error("Failed to create persistence directories", e);
            throw new RuntimeException("Persistence initialization failed", e);
        }
    }
    
    /**
     * Persist valid telemetry record
     * 
     * @throws ProcessingException if persistence fails
     */
    public void persist(TelemetryRecord record) {
        String fileName = generateFileName(record.timestamp());
        Path filePath = Paths.get(storagePath, fileName);
        
        try {
            String json = objectMapper.writeValueAsString(record);
            String line = json.replace("\n", "") + "\n";  // Single line JSON for easy parsing
            
            Files.writeString(
                filePath,
                line,
                StandardOpenOption.CREATE,
                StandardOpenOption.APPEND
            );
            
            logger.debug("Persisted telemetry record: trace_id={}, file={}",
                        record.traceId(), fileName);
            
        } catch (IOException e) {
            logger.error("Failed to persist telemetry: trace_id={}, file={}",
                        record.traceId(), fileName, e);
            
            // Defensive: Try to save to failed directory
            saveFailed(record, e);
            
            throw new ProcessingException(
                "Failed to persist telemetry data",
                record.traceId(),
                e
            );
        }
    }
    
    /**
     * Save failed telemetry to separate location
     * 
     * Defensive: Even if main persistence fails, we don't lose data
     */
    private void saveFailed(TelemetryRecord record, Exception cause) {
        try {
            String fileName = "failed_" + generateFileName(Instant.now().toString());
            Path filePath = Paths.get(failedPath, fileName);
            
            String json = objectMapper.writeValueAsString(record);
            String errorInfo = String.format(
                "\n// FAILED: %s - %s\n",
                cause.getClass().getSimpleName(),
                cause.getMessage()
            );
            
            Files.writeString(
                filePath,
                json + errorInfo,
                StandardOpenOption.CREATE,
                StandardOpenOption.APPEND
            );
            
            logger.warn("Saved failed telemetry to recovery directory: trace_id={}",
                       record.traceId());
            
        } catch (IOException failedSaveError) {
            // Last resort: Log to console
            logger.error("CRITICAL: Failed to save telemetry to both primary and failed directories: trace_id={}",
                        record.traceId(), failedSaveError);
        }
    }
    
    /**
     * Generate filename based on date for daily rotation
     * 
     * Format: telemetry_YYYY-MM-DD.jsonl
     */
    private String generateFileName(String timestamp) {
        // Extract date from ISO-8601 timestamp
        String date = timestamp.substring(0, 10);  // YYYY-MM-DD
        return String.format("telemetry_%s.jsonl", date);
    }
}

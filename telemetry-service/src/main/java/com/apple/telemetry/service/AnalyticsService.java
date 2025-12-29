package com.apple.telemetry.service;

import com.apple.telemetry.dto.AnalyticsJobResponse;
import com.apple.telemetry.dto.FeatureOutputDTO;
import com.apple.telemetry.exception.AnalyticsExecutionException;
import com.apple.telemetry.exception.FeatureNotFoundException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.io.BufferedReader;
import java.io.File;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/**
 * Analytics Service - Read-Only Interface to Python Analytics Engine
 * 
 * Defensive Principles:
 * - Java does NOT compute features (owned by Python)
 * - Java ONLY triggers and reads (clear ownership boundary)
 * - Full trace_id propagation for subprocess debugging
 * - Explicit timeout handling for subprocess execution
 * - Never silently ignore stderr from Python
 * 
 * Language Separation:
 * - C++ → Java: System metrics collection → Ingestion
 * - Java → Python: Trigger analytics jobs
 * - Python → Java: Read computed features (via filesystem)
 */
@Service
public class AnalyticsService {
    
    private static final Logger logger = LoggerFactory.getLogger(AnalyticsService.class);
    private final ObjectMapper objectMapper;
    
    @Value("${analytics.python.executable:python3}")
    private String pythonExecutable;
    
    @Value("${analytics.python.script.path:python/demo_analytics.py}")
    private String pythonScriptPath;
    
    @Value("${analytics.input.path:data/telemetry}")
    private String telemetryInputPath;
    
    @Value("${analytics.feature.store.path:python/data/features}")
    private String featureStorePath;
    
    @Value("${analytics.execution.timeout.seconds:300}")
    private long executionTimeoutSeconds;
    
    public AnalyticsService(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }
    
    /**
     * Trigger Python analytics engine to process telemetry data.
     * 
     * Defensive:
     * - Propagates trace_id via environment variable
     * - Captures stdout, stderr for debugging
     * - Enforces timeout to prevent hanging
     * - Throws typed exception on failure (no silent failures)
     * 
     * @param traceId Correlation ID for this analytics job
     * @return Job response with execution metadata
     * @throws AnalyticsExecutionException if Python process fails
     */
    public AnalyticsJobResponse triggerAnalyticsJob(String traceId) {
        MDC.put("trace_id", traceId);
        logger.info("Triggering analytics job: pythonScript={}, inputPath={}", 
                   pythonScriptPath, telemetryInputPath);
        
        long startTime = System.currentTimeMillis();
        
        try {
            // Build Python subprocess command
            ProcessBuilder processBuilder = new ProcessBuilder(
                pythonExecutable,
                pythonScriptPath,
                "--input", telemetryInputPath,
                "--output", featureStorePath
            );
            
            // Set working directory to project root
            processBuilder.directory(new File("."));
            
            // Propagate trace_id to Python via environment
            processBuilder.environment().put("TRACE_ID", traceId);
            
            // Capture stdout and stderr separately
            processBuilder.redirectErrorStream(false);
            
            // Start process
            Process process = processBuilder.start();
            
            // Capture output streams
            StringBuilder stdout = new StringBuilder();
            StringBuilder stderr = new StringBuilder();
            
            // Read stdout
            try (BufferedReader stdoutReader = new BufferedReader(
                    new InputStreamReader(process.getInputStream()))) {
                String line;
                while ((line = stdoutReader.readLine()) != null) {
                    stdout.append(line).append("\n");
                    logger.debug("Python stdout: {}", line);
                }
            }
            
            // Read stderr
            try (BufferedReader stderrReader = new BufferedReader(
                    new InputStreamReader(process.getErrorStream()))) {
                String line;
                while ((line = stderrReader.readLine()) != null) {
                    stderr.append(line).append("\n");
                    logger.warn("Python stderr: {}", line);
                }
            }
            
            // Wait for completion with timeout
            boolean completed = process.waitFor(executionTimeoutSeconds, TimeUnit.SECONDS);
            long executionTimeMs = System.currentTimeMillis() - startTime;
            
            if (!completed) {
                process.destroyForcibly();
                throw new AnalyticsExecutionException(
                    "Analytics job exceeded timeout",
                    null,
                    "Process killed after " + executionTimeoutSeconds + " seconds",
                    executionTimeMs,
                    traceId
                );
            }
            
            int exitCode = process.exitValue();
            
            // Defensive: Non-zero exit code is a failure
            if (exitCode != 0) {
                throw new AnalyticsExecutionException(
                    "Analytics job failed with non-zero exit code",
                    exitCode,
                    stderr.toString(),
                    executionTimeMs,
                    traceId
                );
            }
            
            logger.info("Analytics job completed successfully: executionTimeMs={}", executionTimeMs);
            
            // Build success response
            AnalyticsJobResponse response = new AnalyticsJobResponse(
                traceId,
                "SUCCESS",
                "Analytics job completed successfully"
            );
            response.setExecutionTimeMs(executionTimeMs);
            
            return response;
            
        } catch (IOException e) {
            long executionTimeMs = System.currentTimeMillis() - startTime;
            logger.error("Failed to start analytics process", e);
            throw new AnalyticsExecutionException(
                "Failed to start Python analytics engine: " + e.getMessage(),
                null,
                e.getMessage(),
                executionTimeMs,
                traceId
            );
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            long executionTimeMs = System.currentTimeMillis() - startTime;
            logger.error("Analytics job interrupted", e);
            throw new AnalyticsExecutionException(
                "Analytics job was interrupted",
                null,
                e.getMessage(),
                executionTimeMs,
                traceId
            );
        } finally {
            MDC.remove("trace_id");
        }
    }
    
    /**
     * Read feature outputs for a specific date.
     * 
     * Defensive:
     * - Read-only access to Python's feature store
     * - Throws typed exception if features don't exist
     * - Never modifies feature files
     * 
     * @param date Date to retrieve features for (YYYY-MM-DD)
     * @param traceId Correlation ID
     * @return List of feature outputs for the date
     * @throws FeatureNotFoundException if no features exist for the date
     */
    public List<FeatureOutputDTO> getFeaturesByDate(String date, String traceId) {
        MDC.put("trace_id", traceId);
        logger.info("Reading features for date: {}", date);
        
        try {
            // Validate date format
            LocalDate.parse(date, DateTimeFormatter.ISO_LOCAL_DATE);
            
            // Construct path: python/data/features/YYYY-MM-DD/
            Path datePath = Paths.get(featureStorePath, date);
            
            if (!Files.exists(datePath) || !Files.isDirectory(datePath)) {
                throw new FeatureNotFoundException(
                    "No features found for date: " + date,
                    datePath.toString(),
                    date,
                    traceId
                );
            }
            
            // Read all JSON files in the date directory
            List<FeatureOutputDTO> features = new ArrayList<>();
            
            try (Stream<Path> files = Files.list(datePath)) {
                List<Path> jsonFiles = files
                    .filter(Files::isRegularFile)
                    .filter(p -> p.toString().endsWith(".json"))
                    .collect(Collectors.toList());
                
                if (jsonFiles.isEmpty()) {
                    throw new FeatureNotFoundException(
                        "No feature files found for date: " + date,
                        datePath.toString(),
                        date,
                        traceId
                    );
                }
                
                for (Path jsonFile : jsonFiles) {
                    try {
                        String json = Files.readString(jsonFile);
                        FeatureOutputDTO feature = objectMapper.readValue(json, FeatureOutputDTO.class);
                        features.add(feature);
                        logger.debug("Loaded feature file: {}", jsonFile.getFileName());
                    } catch (IOException e) {
                        logger.error("Failed to parse feature file: {}", jsonFile, e);
                        // Continue processing other files (defensive: partial data better than none)
                    }
                }
            }
            
            logger.info("Loaded {} feature outputs for date: {}", features.size(), date);
            return features;
            
        } catch (IOException e) {
            logger.error("Failed to read features from filesystem", e);
            throw new FeatureNotFoundException(
                "Failed to read feature data: " + e.getMessage(),
                featureStorePath + "/" + date,
                date,
                traceId
            );
        } finally {
            MDC.remove("trace_id");
        }
    }
    
    /**
     * Get latest available feature date.
     * 
     * @param traceId Correlation ID
     * @return Latest date string (YYYY-MM-DD) or null if no features exist
     */
    public String getLatestFeatureDate(String traceId) {
        MDC.put("trace_id", traceId);
        logger.info("Finding latest feature date");
        
        try {
            Path featureStoreDir = Paths.get(featureStorePath);
            
            if (!Files.exists(featureStoreDir)) {
                logger.warn("Feature store directory does not exist: {}", featureStorePath);
                return null;
            }
            
            try (Stream<Path> dateDirs = Files.list(featureStoreDir)) {
                return dateDirs
                    .filter(Files::isDirectory)
                    .map(Path::getFileName)
                    .map(Path::toString)
                    .filter(name -> name.matches("\\d{4}-\\d{2}-\\d{2}"))
                    .max(String::compareTo)
                    .orElse(null);
            }
            
        } catch (IOException e) {
            logger.error("Failed to list feature dates", e);
            return null;
        } finally {
            MDC.remove("trace_id");
        }
    }
}

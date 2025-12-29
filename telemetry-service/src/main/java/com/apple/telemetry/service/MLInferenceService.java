package com.apple.telemetry.service;

import com.apple.telemetry.dto.ml.ModelMetadataDTO;
import com.apple.telemetry.dto.ml.PredictionRequestDTO;
import com.apple.telemetry.dto.ml.PredictionResultDTO;
import com.apple.telemetry.exception.AnalyticsExecutionException;
import com.apple.telemetry.exception.FeatureNotFoundException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.datatype.jsr310.JavaTimeModule;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.TimeUnit;

/**
 * ML Inference Service
 * 
 * Apple-Grade Separation of Concerns:
 * - Java: Read features, call Python inference, serve results
 * - Python: All ML logic, training, SHAP, drift detection
 * 
 * Defensive:
 * - Read-only access to model registry
 * - Validates features exist before calling inference
 * - Timeout protection for inference calls
 * - Never trains or modifies models
 * 
 * Interview Answer:
 * "This service calls the Python offline inference engine. Java reads
 * features from Phase 3, passes them to Python subprocess, gets
 * predictions with SHAP explanations back. Java never touches the
 * ML models directly - it's a display layer only."
 */
@Service
public class MLInferenceService {
    
    private static final Logger logger = LoggerFactory.getLogger(MLInferenceService.class);
    
    @Value("${ml.python.executable:python3}")
    private String pythonExecutable;
    
    @Value("${ml.inference.script:python/run_inference.py}")
    private String inferenceScript;
    
    @Value("${ml.timeout.seconds:600}")
    private long timeoutSeconds;
    
    @Value("${ml.model.registry.dir:python/models}")
    private String modelRegistryDir;
    
    @Value("${analytics.features.output:python/data/features}")
    private String featuresOutputDir;
    
    private final ObjectMapper objectMapper;
    
    public MLInferenceService() {
        this.objectMapper = new ObjectMapper();
        this.objectMapper.registerModule(new JavaTimeModule());
    }
    
    /**
     * Get all available models from registry
     * 
     * Defensive:
     * - Read-only access
     * - Returns empty list if registry empty
     * - Filters for models that pass quality gates
     * 
     * @param passedGatesOnly Whether to filter for quality-passing models
     * @return List of model metadata
     */
    public List<ModelMetadataDTO> listModels(boolean passedGatesOnly) throws IOException {
        logger.info("Listing models from registry (passedGatesOnly={})", passedGatesOnly);
        
        Path registryPath = Paths.get(modelRegistryDir);
        
        if (!Files.exists(registryPath)) {
            logger.warn("Model registry directory not found: {}", registryPath);
            return new ArrayList<>();
        }
        
        List<ModelMetadataDTO> models = new ArrayList<>();
        
        // Read all metadata files
        try (DirectoryStream<Path> stream = Files.newDirectoryStream(registryPath, "*.metadata.json")) {
            for (Path metadataFile : stream) {
                try {
                    ModelMetadataDTO metadata = objectMapper.readValue(
                        metadataFile.toFile(),
                        ModelMetadataDTO.class
                    );
                    
                    // Filter by quality gates if requested
                    if (!passedGatesOnly || Boolean.TRUE.equals(metadata.getPassesQualityGates())) {
                        models.add(metadata);
                    }
                    
                } catch (IOException e) {
                    logger.error("Failed to read metadata file: {}", metadataFile, e);
                }
            }
        }
        
        logger.info("Found {} models", models.size());
        return models;
    }
    
    /**
     * Get metadata for specific model
     * 
     * @param modelId Model ID (hash)
     * @return Model metadata
     */
    public ModelMetadataDTO getModelMetadata(String modelId) throws IOException {
        Path metadataFile = Paths.get(modelRegistryDir, modelId + ".metadata.json");
        
        if (!Files.exists(metadataFile)) {
            throw new FeatureNotFoundException(
                "Model not found: " + modelId,
                modelId,
                LocalDate.now()
            );
        }
        
        return objectMapper.readValue(metadataFile.toFile(), ModelMetadataDTO.class);
    }
    
    /**
     * Run inference on features
     * 
     * Defensive Pipeline:
     * 1. Validate features exist for requested date
     * 2. Validate model exists
     * 3. Call Python inference engine (subprocess)
     * 4. Parse predictions with SHAP explanations
     * 5. Return results
     * 
     * @param request Prediction request
     * @return List of predictions
     */
    public List<PredictionResultDTO> runInference(PredictionRequestDTO request)
            throws IOException, InterruptedException, AnalyticsExecutionException {
        
        logger.info("Running inference for date={}, model={}", 
                   request.getFeatureDate(), request.getModelId());
        
        // Step 1: Validate features exist
        String dateStr = request.getFeatureDate().format(DateTimeFormatter.ISO_DATE);
        Path featuresPath = Paths.get(featuresOutputDir, dateStr);
        
        if (!Files.exists(featuresPath)) {
            throw new FeatureNotFoundException(
                "Features not found for date: " + dateStr,
                featuresPath.toString(),
                request.getFeatureDate()
            );
        }
        
        // Step 2: Validate model exists
        ModelMetadataDTO metadata = getModelMetadata(request.getModelId());
        
        logger.info("Model validated: type={}, passes_gates={}", 
                   metadata.getModelType(), metadata.getPassesQualityGates());
        
        // Step 3: Call Python inference
        long startTime = System.currentTimeMillis();
        
        ProcessBuilder processBuilder = new ProcessBuilder(
            pythonExecutable,
            inferenceScript,
            "--model-id", request.getModelId(),
            "--feature-date", dateStr,
            "--check-drift", request.getCheckDrift().toString(),
            "--include-shap", request.getIncludeShap().toString()
        );
        
        processBuilder.redirectErrorStream(false);
        
        Process process = processBuilder.start();
        
        // Capture stdout and stderr
        StringBuilder stdout = new StringBuilder();
        StringBuilder stderr = new StringBuilder();
        
        Thread stdoutThread = new Thread(() -> {
            try (BufferedReader reader = new BufferedReader(
                    new InputStreamReader(process.getInputStream()))) {
                String line;
                while ((line = reader.readLine()) != null) {
                    stdout.append(line).append("\n");
                }
            } catch (IOException e) {
                logger.error("Failed to read stdout", e);
            }
        });
        
        Thread stderrThread = new Thread(() -> {
            try (BufferedReader reader = new BufferedReader(
                    new InputStreamReader(process.getErrorStream()))) {
                String line;
                while ((line = reader.readLine()) != null) {
                    stderr.append(line).append("\n");
                }
            } catch (IOException e) {
                logger.error("Failed to read stderr", e);
            }
        });
        
        stdoutThread.start();
        stderrThread.start();
        
        // Wait with timeout
        boolean finished = process.waitFor(timeoutSeconds, TimeUnit.SECONDS);
        
        stdoutThread.join();
        stderrThread.join();
        
        long executionTimeMs = System.currentTimeMillis() - startTime;
        
        if (!finished) {
            process.destroy();
            throw new AnalyticsExecutionException(
                "Inference timeout after " + timeoutSeconds + " seconds",
                -1,
                "Timeout",
                executionTimeMs
            );
        }
        
        int exitCode = process.exitValue();
        
        if (exitCode != 0) {
            throw new AnalyticsExecutionException(
                "Inference failed",
                exitCode,
                stderr.toString(),
                executionTimeMs
            );
        }
        
        logger.info("Inference completed in {}ms", executionTimeMs);
        
        // Step 4: Parse predictions
        // Expected format: JSON array of PredictionResultDTO
        List<PredictionResultDTO> predictions = objectMapper.readValue(
            stdout.toString(),
            new TypeReference<List<PredictionResultDTO>>() {}
        );
        
        logger.info("Parsed {} predictions", predictions.size());
        
        return predictions;
    }
    
    /**
     * Get best model for problem type
     * 
     * @param problemType "classification" or "regression"
     * @return Model ID of best model
     */
    public String getBestModel(String problemType) throws IOException {
        List<ModelMetadataDTO> models = listModels(true);  // Only quality-passing
        
        // Filter by problem type and sort by ROC-AUC
        ModelMetadataDTO best = models.stream()
            .filter(m -> problemType.equals(m.getProblemType()))
            .max((m1, m2) -> {
                Double auc1 = (Double) m1.getMetrics().getOrDefault("roc_auc", 0.0);
                Double auc2 = (Double) m2.getMetrics().getOrDefault("roc_auc", 0.0);
                return Double.compare(auc1, auc2);
            })
            .orElse(null);
        
        if (best == null) {
            throw new FeatureNotFoundException(
                "No models found for problem type: " + problemType,
                problemType,
                LocalDate.now()
            );
        }
        
        logger.info("Best {} model: {} (ROC-AUC={})", 
                   problemType, best.getModelId(), best.getMetrics().get("roc_auc"));
        
        return best.getModelId();
    }
}

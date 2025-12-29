package com.apple.telemetry.controller;

import com.apple.telemetry.dto.AnalyticsJobResponse;
import com.apple.telemetry.dto.FeatureOutputDTO;
import com.apple.telemetry.dto.ml.ModelMetadataDTO;
import com.apple.telemetry.dto.ml.PredictionRequestDTO;
import com.apple.telemetry.dto.ml.PredictionResultDTO;
import com.apple.telemetry.model.TelemetryRecord;
import com.apple.telemetry.model.TelemetryResponse;
import com.apple.telemetry.service.AnalyticsService;
import com.apple.telemetry.service.MLInferenceService;
import com.apple.telemetry.service.PersistenceService;
import com.apple.telemetry.service.ValidationService;
import jakarta.validation.Valid;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

/**
 * Telemetry Controller - API Entry Point
 * 
 * Defensive Flow:
 * 1. Extract trace_id immediately
 * 2. Set MDC for logging correlation
 * 3. Validate BEFORE business logic
 * 4. Persist safely
 * 5. Return structured response
 * 6. Clean up MDC
 * 
 * Never:
 * - Skip validation
 * - Swallow errors
 * - Return generic messages
 * - Lose correlation ID
 */
@RestController
@RequestMapping("/api/v1")
public class TelemetryController {
    
    private static final Logger logger = LoggerFactory.getLogger(TelemetryController.class);
    
    private final ValidationService validationService;
    private final PersistenceService persistenceService;
    private final AnalyticsService analyticsService;
    private final MLInferenceService mlInferenceService;
    
    public TelemetryController(
            ValidationService validationService,
            PersistenceService persistenceService,
            AnalyticsService analyticsService,
            MLInferenceService mlInferenceService
    ) {
        this.validationService = validationService;
        this.persistenceService = persistenceService;
        this.analyticsService = analyticsService;
        this.mlInferenceService = mlInferenceService;
    }
    
    /**
     * Ingest telemetry data
     * 
     * POST /api/v1/telemetry
     * 
     * Success (201): Returns trace_id and timestamp
     * Validation Error (400): Returns structured error with field/constraint details
     * Processing Error (500): Returns sanitized error (full details in logs)
     */
    @PostMapping("/telemetry")
    public ResponseEntity<TelemetryResponse> ingestTelemetry(
            @Valid @RequestBody TelemetryRecord record
    ) {
        // Defensive: Set correlation ID for all logs in this request
        String traceId = record.traceId();
        MDC.put("trace_id", traceId);
        
        try {
            logger.info("Telemetry ingestion started: source={}, timestamp={}",
                       record.source(), record.timestamp());
            
            // Step 1: Validate BEFORE processing
            // This throws ValidationException with specific field/constraint on failure
            validationService.validate(record);
            logger.debug("Validation passed");
            
            // Step 2: Persist (append-only, immutable)
            // This throws ProcessingException on failure
            persistenceService.persist(record);
            logger.info("Telemetry persisted successfully");
            
            // Step 3: Return structured success response
            TelemetryResponse response = TelemetryResponse.accepted(traceId);
            
            logger.info("Telemetry ingestion completed successfully");
            
            return ResponseEntity
                .status(HttpStatus.CREATED)
                .body(response);
            
        } finally {
            // Defensive: Always clean up MDC to prevent leaks
            MDC.clear();
        }
    }
    
    /**
     * Health check endpoint
     * 
     * GET /api/v1/health
     */
    @GetMapping("/health")
    public ResponseEntity<String> health() {
        return ResponseEntity.ok("OK");
    }
    
    /**
     * Trigger analytics job to process telemetry data.
     * 
     * POST /api/v1/analytics/trigger
     * 
     * Defensive:
     * - Triggers Python analytics engine as subprocess
     * - Returns job metadata (execution time, status)
     * - Propagates trace_id for correlation
     * 
     * Success (200): Returns job response with execution metadata
     * Execution Error (500): Returns error if Python process fails
     */
    @PostMapping("/analytics/trigger")
    public ResponseEntity<AnalyticsJobResponse> triggerAnalytics() {
        String traceId = UUID.randomUUID().toString();
        MDC.put("trace_id", traceId);
        
        try {
            logger.info("Analytics job trigger requested");
            
            AnalyticsJobResponse response = analyticsService.triggerAnalyticsJob(traceId);
            
            logger.info("Analytics job triggered successfully");
            return ResponseEntity.ok(response);
            
        } finally {
            MDC.clear();
        }
    }
    
    /**
     * Get computed features for a specific date.
     * 
     * GET /api/v1/analytics/features?date=YYYY-MM-DD
     * 
     * Defensive:
     * - Read-only access to Python's feature store
     * - Returns immutable feature outputs with full lineage
     * - Never modifies feature data
     * 
     * Success (200): Returns list of feature outputs
     * Not Found (404): No features exist for the requested date
     */
    @GetMapping("/analytics/features")
    public ResponseEntity<List<FeatureOutputDTO>> getFeatures(
            @RequestParam(required = false) String date
    ) {
        String traceId = UUID.randomUUID().toString();
        MDC.put("trace_id", traceId);
        
        try {
            // If no date specified, use latest available
            if (date == null || date.isEmpty()) {
                date = analyticsService.getLatestFeatureDate(traceId);
                if (date == null) {
                    logger.warn("No feature data available");
                    return ResponseEntity.notFound().build();
                }
                logger.info("Using latest feature date: {}", date);
            }
            
            List<FeatureOutputDTO> features = analyticsService.getFeaturesByDate(date, traceId);
            
            logger.info("Returning {} feature outputs for date: {}", features.size(), date);
            return ResponseEntity.ok(features);
            
        } finally {
            MDC.clear();
        }
    }
    
    /**
     * List available ML models
     * 
     * GET /api/v1/ml/models
     * 
     * Defensive:
     * - Read-only access to model registry
     * - Can filter for quality-passing models only
     * 
     * Interview Answer:
     * "Java has read-only access to model metadata. This endpoint lists
     * available models with their quality metrics so users can see which
     * models passed quality gates."
     */
    @GetMapping("/ml/models")
    public ResponseEntity<List<ModelMetadataDTO>> listModels(
            @RequestParam(required = false, defaultValue = "true") Boolean passedGatesOnly
    ) {
        String traceId = UUID.randomUUID().toString();
        MDC.put("trace_id", traceId);
        
        try {
            logger.info("Listing ML models (passedGatesOnly={})", passedGatesOnly);
            
            List<ModelMetadataDTO> models = mlInferenceService.listModels(passedGatesOnly);
            
            logger.info("Found {} models", models.size());
            
            return ResponseEntity.ok(models);
            
        } catch (Exception e) {
            logger.error("Failed to list models", e);
            throw new RuntimeException("Failed to list models: " + e.getMessage(), e);
            
        } finally {
            MDC.clear();
        }
    }
    
    /**
     * Get specific model metadata
     * 
     * GET /api/v1/ml/models/{modelId}
     * 
     * Returns quality metrics, training date, feature version
     */
    @GetMapping("/ml/models/{modelId}")
    public ResponseEntity<ModelMetadataDTO> getModel(@PathVariable String modelId) {
        String traceId = UUID.randomUUID().toString();
        MDC.put("trace_id", traceId);
        
        try {
            logger.info("Fetching model metadata: {}", modelId);
            
            ModelMetadataDTO metadata = mlInferenceService.getModelMetadata(modelId);
            
            return ResponseEntity.ok(metadata);
            
        } catch (Exception e) {
            logger.error("Failed to get model metadata", e);
            throw new RuntimeException("Failed to get model: " + e.getMessage(), e);
            
        } finally {
            MDC.clear();
        }
    }
    
    /**
     * Run ML inference
     * 
     * POST /api/v1/ml/predict
     * 
     * Defensive Pipeline:
     * 1. Validate features exist for date
     * 2. Validate model exists and passes quality gates
     * 3. Call Python offline inference
     * 4. Return predictions with SHAP explanations
     * 
     * Interview Answer:
     * "This calls the Python offline inference engine. We load features
     * from Phase 3, pass them to Python, get predictions with SHAP
     * explanations and drift warnings back. Java never touches the ML
     * models - it's pure orchestration."
     */
    @PostMapping("/ml/predict")
    public ResponseEntity<List<PredictionResultDTO>> predict(
            @Valid @RequestBody PredictionRequestDTO request
    ) {
        String traceId = UUID.randomUUID().toString();
        MDC.put("trace_id", traceId);
        
        try {
            logger.info("Running inference: date={}, model={}", 
                       request.getFeatureDate(), request.getModelId());
            
            List<PredictionResultDTO> predictions = mlInferenceService.runInference(request);
            
            // Log summary
            long positive = predictions.stream()
                .filter(p -> p.getPrediction() == 1)
                .count();
            
            logger.info("Inference complete: {}/{} positive predictions", 
                       positive, predictions.size());
            
            return ResponseEntity.ok(predictions);
            
        } catch (Exception e) {
            logger.error("Inference failed", e);
            throw new RuntimeException("Inference failed: " + e.getMessage(), e);
            
        } finally {
            MDC.clear();
        }
    }
    
    /**
     * Get best model for problem type
     * 
     * GET /api/v1/ml/best-model
     * 
     * Returns model ID of best model by ROC-AUC
     */
    @GetMapping("/ml/best-model")
    public ResponseEntity<String> getBestModel(
            @RequestParam(defaultValue = "classification") String problemType
    ) {
        String traceId = UUID.randomUUID().toString();
        MDC.put("trace_id", traceId);
        
        try {
            logger.info("Finding best model for problem type: {}", problemType);
            
            String modelId = mlInferenceService.getBestModel(problemType);
            
            logger.info("Best model: {}", modelId);
            
            return ResponseEntity.ok(modelId);
            
        } catch (Exception e) {
            logger.error("Failed to find best model", e);
            throw new RuntimeException("Failed to find best model: " + e.getMessage(), e);
            
        } finally {
            MDC.clear();
        }
    }
}


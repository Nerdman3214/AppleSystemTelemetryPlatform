package com.apple.telemetry.dto.ml;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;

import java.time.LocalDate;

/**
 * Request for ML predictions
 * 
 * Apple-Grade Design:
 * - Reads features from Phase 3 feature store
 * - Date specifies which feature file to load
 * - Calls offline inference (no real-time training)
 * 
 * Interview Answer:
 * "Java doesn't do ML. It reads feature files from Phase 3, calls the
 * Python offline inference engine, and displays predictions with
 * SHAP explanations. This maintains separation of concerns."
 */
public class PredictionRequestDTO {
    
    @NotNull(message = "Feature date is required")
    @JsonProperty("feature_date")
    private LocalDate featureDate;
    
    @NotNull(message = "Model ID is required")
    @JsonProperty("model_id")
    private String modelId;
    
    @JsonProperty("check_drift")
    private Boolean checkDrift = true;
    
    @JsonProperty("include_shap")
    private Boolean includeShap = true;
    
    // Constructors
    
    public PredictionRequestDTO() {
    }
    
    public PredictionRequestDTO(LocalDate featureDate, String modelId) {
        this.featureDate = featureDate;
        this.modelId = modelId;
    }
    
    // Getters and Setters
    
    public LocalDate getFeatureDate() {
        return featureDate;
    }
    
    public void setFeatureDate(LocalDate featureDate) {
        this.featureDate = featureDate;
    }
    
    public String getModelId() {
        return modelId;
    }
    
    public void setModelId(String modelId) {
        this.modelId = modelId;
    }
    
    public Boolean getCheckDrift() {
        return checkDrift;
    }
    
    public void setCheckDrift(Boolean checkDrift) {
        this.checkDrift = checkDrift;
    }
    
    public Boolean getIncludeShap() {
        return includeShap;
    }
    
    public void setIncludeShap(Boolean includeShap) {
        this.includeShap = includeShap;
    }
}

package com.apple.telemetry.dto.ml;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.Map;

/**
 * Model Metadata from Registry
 * 
 * Read-Only Access:
 * - Java can list available models
 * - View model quality metrics
 * - Check which models pass quality gates
 * - Never modify or train models
 * 
 * Interview Answer:
 * "Java has read-only access to model metadata. It can list models,
 * check their quality metrics, and select which model to use for
 * inference. Training is Python-only, offline."
 */
public class ModelMetadataDTO {
    
    @JsonProperty("model_id")
    private String modelId;
    
    @JsonProperty("model_type")
    private String modelType;
    
    @JsonProperty("problem_type")
    private String problemType;
    
    @JsonProperty("training_date")
    private String trainingDate;
    
    @JsonProperty("author")
    private String author;
    
    @JsonProperty("feature_version")
    private String featureVersion;
    
    @JsonProperty("dataset_version")
    private String datasetVersion;
    
    @JsonProperty("passes_quality_gates")
    private Boolean passesQualityGates;
    
    @JsonProperty("metrics")
    private Map<String, Object> metrics;
    
    // Constructors
    
    public ModelMetadataDTO() {
    }
    
    // Getters and Setters
    
    public String getModelId() {
        return modelId;
    }
    
    public void setModelId(String modelId) {
        this.modelId = modelId;
    }
    
    public String getModelType() {
        return modelType;
    }
    
    public void setModelType(String modelType) {
        this.modelType = modelType;
    }
    
    public String getProblemType() {
        return problemType;
    }
    
    public void setProblemType(String problemType) {
        this.problemType = problemType;
    }
    
    public String getTrainingDate() {
        return trainingDate;
    }
    
    public void setTrainingDate(String trainingDate) {
        this.trainingDate = trainingDate;
    }
    
    public String getAuthor() {
        return author;
    }
    
    public void setAuthor(String author) {
        this.author = author;
    }
    
    public String getFeatureVersion() {
        return featureVersion;
    }
    
    public void setFeatureVersion(String featureVersion) {
        this.featureVersion = featureVersion;
    }
    
    public String getDatasetVersion() {
        return datasetVersion;
    }
    
    public void setDatasetVersion(String datasetVersion) {
        this.datasetVersion = datasetVersion;
    }
    
    public Boolean getPassesQualityGates() {
        return passesQualityGates;
    }
    
    public void setPassesQualityGates(Boolean passesQualityGates) {
        this.passesQualityGates = passesQualityGates;
    }
    
    public Map<String, Object> getMetrics() {
        return metrics;
    }
    
    public void setMetrics(Map<String, Object> metrics) {
        this.metrics = metrics;
    }
}

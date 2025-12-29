package com.apple.telemetry.dto.ml;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;
import java.util.Map;

/**
 * ML Prediction Result
 * 
 * Defensive Design:
 * - Contains prediction with confidence
 * - SHAP explanation for transparency
 * - Drift warning if distribution shifted
 * - Model metadata for audit trail
 * 
 * Interview Answer:
 * "Every prediction includes: the prediction itself, confidence level,
 * SHAP values showing which features contributed, and a drift warning
 * if the input data distribution has changed. This is explainability-first."
 */
public class PredictionResultDTO {
    
    @JsonProperty("prediction")
    private Integer prediction;
    
    @JsonProperty("probability")
    private Double probability;
    
    @JsonProperty("risk_score")
    private Double riskScore;
    
    @JsonProperty("model_confidence")
    private String modelConfidence;  // "high", "medium", "low"
    
    // Explainability
    @JsonProperty("shap_values")
    private Map<String, Double> shapValues;
    
    @JsonProperty("top_contributing_features")
    private List<FeatureContribution> topContributingFeatures;
    
    // Quality signals
    @JsonProperty("drift_detected")
    private Boolean driftDetected;
    
    @JsonProperty("drift_warning")
    private String driftWarning;
    
    // Metadata
    @JsonProperty("model_id")
    private String modelId;
    
    @JsonProperty("prediction_timestamp")
    private String predictionTimestamp;
    
    @JsonProperty("feature_version")
    private String featureVersion;
    
    // Nested class for feature contributions
    public static class FeatureContribution {
        @JsonProperty("feature")
        private String feature;
        
        @JsonProperty("shap_value")
        private Double shapValue;
        
        public FeatureContribution() {}
        
        public FeatureContribution(String feature, Double shapValue) {
            this.feature = feature;
            this.shapValue = shapValue;
        }
        
        // Getters and Setters
        
        public String getFeature() {
            return feature;
        }
        
        public void setFeature(String feature) {
            this.feature = feature;
        }
        
        public Double getShapValue() {
            return shapValue;
        }
        
        public void setShapValue(Double shapValue) {
            this.shapValue = shapValue;
        }
    }
    
    // Constructors
    
    public PredictionResultDTO() {
    }
    
    // Getters and Setters
    
    public Integer getPrediction() {
        return prediction;
    }
    
    public void setPrediction(Integer prediction) {
        this.prediction = prediction;
    }
    
    public Double getProbability() {
        return probability;
    }
    
    public void setProbability(Double probability) {
        this.probability = probability;
    }
    
    public Double getRiskScore() {
        return riskScore;
    }
    
    public void setRiskScore(Double riskScore) {
        this.riskScore = riskScore;
    }
    
    public String getModelConfidence() {
        return modelConfidence;
    }
    
    public void setModelConfidence(String modelConfidence) {
        this.modelConfidence = modelConfidence;
    }
    
    public Map<String, Double> getShapValues() {
        return shapValues;
    }
    
    public void setShapValues(Map<String, Double> shapValues) {
        this.shapValues = shapValues;
    }
    
    public List<FeatureContribution> getTopContributingFeatures() {
        return topContributingFeatures;
    }
    
    public void setTopContributingFeatures(List<FeatureContribution> topContributingFeatures) {
        this.topContributingFeatures = topContributingFeatures;
    }
    
    public Boolean getDriftDetected() {
        return driftDetected;
    }
    
    public void setDriftDetected(Boolean driftDetected) {
        this.driftDetected = driftDetected;
    }
    
    public String getDriftWarning() {
        return driftWarning;
    }
    
    public void setDriftWarning(String driftWarning) {
        this.driftWarning = driftWarning;
    }
    
    public String getModelId() {
        return modelId;
    }
    
    public void setModelId(String modelId) {
        this.modelId = modelId;
    }
    
    public String getPredictionTimestamp() {
        return predictionTimestamp;
    }
    
    public void setPredictionTimestamp(String predictionTimestamp) {
        this.predictionTimestamp = predictionTimestamp;
    }
    
    public String getFeatureVersion() {
        return featureVersion;
    }
    
    public void setFeatureVersion(String featureVersion) {
        this.featureVersion = featureVersion;
    }
}

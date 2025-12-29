package com.apple.telemetry.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

/**
 * DTO for complete feature output from Python analytics engine.
 * Maps to Python's FeatureOutput Pydantic model (immutable).
 * Defensive: Includes full lineage (trace_ids) and version for reproducibility.
 */
public class FeatureOutputDTO {
    @JsonProperty("features")
    private WindowedFeaturesDTO features;

    @JsonProperty("anomalies")
    private AnomalyDetectionDTO anomalies;

    @JsonProperty("version")
    private String version;

    @JsonProperty("source_record_ids")
    private List<String> sourceRecordIds;

    @JsonProperty("feature_extraction_timestamp")
    private String featureExtractionTimestamp;

    // Getters and setters
    public WindowedFeaturesDTO getFeatures() { return features; }
    public void setFeatures(WindowedFeaturesDTO features) { this.features = features; }

    public AnomalyDetectionDTO getAnomalies() { return anomalies; }
    public void setAnomalies(AnomalyDetectionDTO anomalies) { this.anomalies = anomalies; }

    public String getVersion() { return version; }
    public void setVersion(String version) { this.version = version; }

    public List<String> getSourceRecordIds() { return sourceRecordIds; }
    public void setSourceRecordIds(List<String> sourceRecordIds) { this.sourceRecordIds = sourceRecordIds; }

    public String getFeatureExtractionTimestamp() { return featureExtractionTimestamp; }
    public void setFeatureExtractionTimestamp(String featureExtractionTimestamp) { 
        this.featureExtractionTimestamp = featureExtractionTimestamp; 
    }
}

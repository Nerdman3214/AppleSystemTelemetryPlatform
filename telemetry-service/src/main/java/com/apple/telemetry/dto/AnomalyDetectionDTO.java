package com.apple.telemetry.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.math.BigDecimal;

/**
 * DTO for anomaly detection results from Python analytics engine.
 * Maps to Python's AnomalyDetection Pydantic model.
 * Defensive: Boolean flags for detected anomalies, optional metric details.
 */
public class AnomalyDetectionDTO {
    @JsonProperty("latency_spike_detected")
    private Boolean latencySpikeDetected;

    @JsonProperty("latency_z_score")
    private BigDecimal latencyZScore;

    @JsonProperty("memory_leak_detected")
    private Boolean memoryLeakDetected;

    @JsonProperty("memory_growth_slope_mb_per_min")
    private BigDecimal memoryGrowthSlopeMbPerMin;

    @JsonProperty("cpu_anomaly_detected")
    private Boolean cpuAnomalyDetected;

    @JsonProperty("cpu_z_score")
    private BigDecimal cpuZScore;

    @JsonProperty("battery_regression_detected")
    private Boolean batteryRegressionDetected;

    @JsonProperty("battery_drain_increase_percent")
    private BigDecimal batteryDrainIncreasePercent;

    @JsonProperty("crash_spike_detected")
    private Boolean crashSpikeDetected;

    @JsonProperty("crash_rate_current")
    private BigDecimal crashRateCurrent;

    @JsonProperty("crash_rate_baseline")
    private BigDecimal crashRateBaseline;

    // Getters and setters
    public Boolean getLatencySpikeDetected() { return latencySpikeDetected; }
    public void setLatencySpikeDetected(Boolean latencySpikeDetected) { 
        this.latencySpikeDetected = latencySpikeDetected; 
    }

    public BigDecimal getLatencyZScore() { return latencyZScore; }
    public void setLatencyZScore(BigDecimal latencyZScore) { this.latencyZScore = latencyZScore; }

    public Boolean getMemoryLeakDetected() { return memoryLeakDetected; }
    public void setMemoryLeakDetected(Boolean memoryLeakDetected) { 
        this.memoryLeakDetected = memoryLeakDetected; 
    }

    public BigDecimal getMemoryGrowthSlopeMbPerMin() { return memoryGrowthSlopeMbPerMin; }
    public void setMemoryGrowthSlopeMbPerMin(BigDecimal memoryGrowthSlopeMbPerMin) { 
        this.memoryGrowthSlopeMbPerMin = memoryGrowthSlopeMbPerMin; 
    }

    public Boolean getCpuAnomalyDetected() { return cpuAnomalyDetected; }
    public void setCpuAnomalyDetected(Boolean cpuAnomalyDetected) { 
        this.cpuAnomalyDetected = cpuAnomalyDetected; 
    }

    public BigDecimal getCpuZScore() { return cpuZScore; }
    public void setCpuZScore(BigDecimal cpuZScore) { this.cpuZScore = cpuZScore; }

    public Boolean getBatteryRegressionDetected() { return batteryRegressionDetected; }
    public void setBatteryRegressionDetected(Boolean batteryRegressionDetected) { 
        this.batteryRegressionDetected = batteryRegressionDetected; 
    }

    public BigDecimal getBatteryDrainIncreasePercent() { return batteryDrainIncreasePercent; }
    public void setBatteryDrainIncreasePercent(BigDecimal batteryDrainIncreasePercent) { 
        this.batteryDrainIncreasePercent = batteryDrainIncreasePercent; 
    }

    public Boolean getCrashSpikeDetected() { return crashSpikeDetected; }
    public void setCrashSpikeDetected(Boolean crashSpikeDetected) { 
        this.crashSpikeDetected = crashSpikeDetected; 
    }

    public BigDecimal getCrashRateCurrent() { return crashRateCurrent; }
    public void setCrashRateCurrent(BigDecimal crashRateCurrent) { this.crashRateCurrent = crashRateCurrent; }

    public BigDecimal getCrashRateBaseline() { return crashRateBaseline; }
    public void setCrashRateBaseline(BigDecimal crashRateBaseline) { this.crashRateBaseline = crashRateBaseline; }
}

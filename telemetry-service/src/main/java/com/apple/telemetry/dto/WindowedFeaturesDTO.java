package com.apple.telemetry.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.math.BigDecimal;

/**
 * DTO for windowed feature aggregates computed by Python analytics engine.
 * Maps to Python's WindowedFeatures Pydantic model.
 * Defensive: All fields nullable since not all metrics may be present in every window.
 */
public class WindowedFeaturesDTO {
    @JsonProperty("window_start")
    private String windowStart;

    @JsonProperty("window_end")
    private String windowEnd;

    @JsonProperty("record_count")
    private Integer recordCount;

    // Latency features
    @JsonProperty("latency_mean")
    private BigDecimal latencyMean;

    @JsonProperty("latency_median")
    private BigDecimal latencyMedian;

    @JsonProperty("latency_p95")
    private BigDecimal latencyP95;

    @JsonProperty("latency_p99")
    private BigDecimal latencyP99;

    @JsonProperty("latency_min")
    private BigDecimal latencyMin;

    @JsonProperty("latency_max")
    private BigDecimal latencyMax;

    // Memory features
    @JsonProperty("memory_mean_mb")
    private BigDecimal memoryMeanMb;

    @JsonProperty("memory_max_mb")
    private BigDecimal memoryMaxMb;

    @JsonProperty("memory_growth_slope_mb_per_min")
    private BigDecimal memoryGrowthSlopeMbPerMin;

    // CPU features
    @JsonProperty("cpu_mean_percent")
    private BigDecimal cpuMeanPercent;

    @JsonProperty("cpu_max_percent")
    private BigDecimal cpuMaxPercent;

    @JsonProperty("cpu_volatility")
    private BigDecimal cpuVolatility;

    // Battery features
    @JsonProperty("battery_mean_percent")
    private BigDecimal batteryMeanPercent;

    @JsonProperty("battery_min_percent")
    private BigDecimal batteryMinPercent;

    @JsonProperty("battery_drain_rate_percent_per_hour")
    private BigDecimal batteryDrainRatePercentPerHour;

    // Crash features
    @JsonProperty("crash_count")
    private Integer crashCount;

    @JsonProperty("crash_rate")
    private BigDecimal crashRate;

    // Getters and setters
    public String getWindowStart() { return windowStart; }
    public void setWindowStart(String windowStart) { this.windowStart = windowStart; }

    public String getWindowEnd() { return windowEnd; }
    public void setWindowEnd(String windowEnd) { this.windowEnd = windowEnd; }

    public Integer getRecordCount() { return recordCount; }
    public void setRecordCount(Integer recordCount) { this.recordCount = recordCount; }

    public BigDecimal getLatencyMean() { return latencyMean; }
    public void setLatencyMean(BigDecimal latencyMean) { this.latencyMean = latencyMean; }

    public BigDecimal getLatencyMedian() { return latencyMedian; }
    public void setLatencyMedian(BigDecimal latencyMedian) { this.latencyMedian = latencyMedian; }

    public BigDecimal getLatencyP95() { return latencyP95; }
    public void setLatencyP95(BigDecimal latencyP95) { this.latencyP95 = latencyP95; }

    public BigDecimal getLatencyP99() { return latencyP99; }
    public void setLatencyP99(BigDecimal latencyP99) { this.latencyP99 = latencyP99; }

    public BigDecimal getLatencyMin() { return latencyMin; }
    public void setLatencyMin(BigDecimal latencyMin) { this.latencyMin = latencyMin; }

    public BigDecimal getLatencyMax() { return latencyMax; }
    public void setLatencyMax(BigDecimal latencyMax) { this.latencyMax = latencyMax; }

    public BigDecimal getMemoryMeanMb() { return memoryMeanMb; }
    public void setMemoryMeanMb(BigDecimal memoryMeanMb) { this.memoryMeanMb = memoryMeanMb; }

    public BigDecimal getMemoryMaxMb() { return memoryMaxMb; }
    public void setMemoryMaxMb(BigDecimal memoryMaxMb) { this.memoryMaxMb = memoryMaxMb; }

    public BigDecimal getMemoryGrowthSlopeMbPerMin() { return memoryGrowthSlopeMbPerMin; }
    public void setMemoryGrowthSlopeMbPerMin(BigDecimal memoryGrowthSlopeMbPerMin) { 
        this.memoryGrowthSlopeMbPerMin = memoryGrowthSlopeMbPerMin; 
    }

    public BigDecimal getCpuMeanPercent() { return cpuMeanPercent; }
    public void setCpuMeanPercent(BigDecimal cpuMeanPercent) { this.cpuMeanPercent = cpuMeanPercent; }

    public BigDecimal getCpuMaxPercent() { return cpuMaxPercent; }
    public void setCpuMaxPercent(BigDecimal cpuMaxPercent) { this.cpuMaxPercent = cpuMaxPercent; }

    public BigDecimal getCpuVolatility() { return cpuVolatility; }
    public void setCpuVolatility(BigDecimal cpuVolatility) { this.cpuVolatility = cpuVolatility; }

    public BigDecimal getBatteryMeanPercent() { return batteryMeanPercent; }
    public void setBatteryMeanPercent(BigDecimal batteryMeanPercent) { this.batteryMeanPercent = batteryMeanPercent; }

    public BigDecimal getBatteryMinPercent() { return batteryMinPercent; }
    public void setBatteryMinPercent(BigDecimal batteryMinPercent) { this.batteryMinPercent = batteryMinPercent; }

    public BigDecimal getBatteryDrainRatePercentPerHour() { return batteryDrainRatePercentPerHour; }
    public void setBatteryDrainRatePercentPerHour(BigDecimal batteryDrainRatePercentPerHour) { 
        this.batteryDrainRatePercentPerHour = batteryDrainRatePercentPerHour; 
    }

    public Integer getCrashCount() { return crashCount; }
    public void setCrashCount(Integer crashCount) { this.crashCount = crashCount; }

    public BigDecimal getCrashRate() { return crashRate; }
    public void setCrashRate(BigDecimal crashRate) { this.crashRate = crashRate; }
}

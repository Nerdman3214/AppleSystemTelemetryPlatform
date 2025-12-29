#pragma once

#include "telemetry_types.hpp"
#include <memory>
#include <string>

namespace apple::telemetry {

/**
 * MetricsCollector - Responsible for collecting system performance metrics
 * 
 * Defensive Guarantees:
 * - RAII only, no manual memory management
 * - No raw pointers in public API
 * - Explicit error return types
 * - Bounds checking on all values
 * - Never crashes the host process
 * - Never emits corrupt data
 */
class MetricsCollector {
public:
    // RAII: Smart pointer for safe ownership
    using Ptr = std::unique_ptr<MetricsCollector>;
    
    /**
     * Factory method for creating collector
     * Returns nullptr on initialization failure
     */
    static Ptr create();
    
    /**
     * Collect current system metrics
     * Returns either a validated TelemetryRecord or an ErrorResult
     * 
     * @return Result containing TelemetryRecord on success, ErrorResult on failure
     */
    Result<TelemetryRecord> collectMetrics();
    
    /**
     * Serialize telemetry record to JSON
     * Returns JSON string on success, ErrorResult on failure
     */
    Result<std::string> serializeToJson(const TelemetryRecord& record) const;
    
    // Delete copy/move to enforce unique ownership
    MetricsCollector(const MetricsCollector&) = delete;
    MetricsCollector& operator=(const MetricsCollector&) = delete;
    MetricsCollector(MetricsCollector&&) = delete;
    MetricsCollector& operator=(MetricsCollector&&) = delete;
    
    ~MetricsCollector() = default;
    
private:
    // Private implementation details
    struct Impl;
    std::unique_ptr<Impl> pImpl;  // RAII: Unique ownership of implementation
    
    // Private constructor - use create() factory
    MetricsCollector();
    
    // Internal validation functions
    static bool isValidCpuUsage(double value);
    static bool isValidMemory(double value);
    static bool isValidLatency(double value);
    static bool isValidBatteryDelta(double value);
    
    // System-specific metric collection
    Result<double> getCpuUsage() const;
    Result<double> getMemoryUsage() const;
    Result<double> measureLatency() const;
    Result<double> getBatteryDelta() const;
    
    // UUID generation for trace_id
    std::string generateTraceId() const;
    
    // ISO-8601 timestamp generation
    std::string getCurrentTimestamp() const;
};

} // namespace apple::telemetry

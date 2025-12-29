#include "../include/telemetry_types.hpp"
#include <cmath>
#include <limits>

namespace apple::telemetry {

// Validation constants
constexpr double MIN_CPU_USAGE = 0.0;
constexpr double MAX_CPU_USAGE = 100.0;
constexpr double MIN_MEMORY = 0.0;
constexpr double MIN_LATENCY = 0.0;
constexpr double MAX_BATTERY_DELTA = 10000.0;  // Reasonable max for mAh

std::variant<TelemetryRecord, ErrorResult> TelemetryRecord::create(
    std::string trace_id,
    std::string timestamp,
    TelemetrySource source,
    double cpu_usage,
    double memory_mb,
    double latency_ms,
    double battery_delta,
    HealthStatus status,
    std::optional<std::string> error_code
) {
    // Defensive: Validate all inputs before constructing
    
    // Validate CPU usage range
    if (std::isnan(cpu_usage) || cpu_usage < MIN_CPU_USAGE || cpu_usage > MAX_CPU_USAGE) {
        return ErrorResult{
            ErrorCode::INVALID_CPU_RANGE,
            "CPU usage must be between 0.0 and 100.0",
            "cpu_usage"
        };
    }
    
    // Validate memory is non-negative
    if (std::isnan(memory_mb) || memory_mb < MIN_MEMORY) {
        return ErrorResult{
            ErrorCode::INVALID_MEMORY_VALUE,
            "Memory usage must be non-negative",
            "memory_mb"
        };
    }
    
    // Validate latency is non-negative
    if (std::isnan(latency_ms) || latency_ms < MIN_LATENCY) {
        return ErrorResult{
            ErrorCode::INVALID_LATENCY_VALUE,
            "Latency must be non-negative",
            "latency_ms"
        };
    }
    
    // Validate battery delta is reasonable
    if (std::isnan(battery_delta) || 
        battery_delta < -MAX_BATTERY_DELTA || 
        battery_delta > MAX_BATTERY_DELTA) {
        return ErrorResult{
            ErrorCode::INVALID_BATTERY_VALUE,
            "Battery delta out of reasonable range",
            "battery_delta"
        };
    }
    
    // Validate trace_id is not empty
    if (trace_id.empty()) {
        return ErrorResult{
            ErrorCode::VALIDATION_FAILED,
            "trace_id cannot be empty",
            "trace_id"
        };
    }
    
    // Validate timestamp is not empty
    if (timestamp.empty()) {
        return ErrorResult{
            ErrorCode::VALIDATION_FAILED,
            "timestamp cannot be empty",
            "timestamp"
        };
    }
    
    // All validations passed - construct record
    return TelemetryRecord{
        std::move(trace_id),
        std::move(timestamp),
        source,
        cpu_usage,
        memory_mb,
        latency_ms,
        battery_delta,
        status,
        std::move(error_code)
    };
}

} // namespace apple::telemetry

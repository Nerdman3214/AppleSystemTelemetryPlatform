#pragma once

#include <string>
#include <chrono>
#include <optional>
#include <variant>

namespace apple::telemetry {

/**
 * Defensive Philosophy:
 * "Failure is data, not an exception."
 * 
 * - No exceptions cross module boundaries
 * - All errors are explicit return types
 * - RAII everywhere, no raw pointers
 * - Input validation at all entry points
 */

// Error codes for telemetry operations
enum class ErrorCode {
    SUCCESS = 0,
    INVALID_CPU_RANGE,
    INVALID_MEMORY_VALUE,
    INVALID_LATENCY_VALUE,
    INVALID_BATTERY_VALUE,
    SYSTEM_CALL_FAILED,
    SERIALIZATION_FAILED,
    VALIDATION_FAILED
};

// Error result with context
struct ErrorResult {
    ErrorCode code;
    std::string message;
    std::string field_name;
    
    ErrorResult(ErrorCode c, std::string msg, std::string field = "")
        : code(c), message(std::move(msg)), field_name(std::move(field)) {}
};

// Source identifier for telemetry
enum class TelemetrySource {
    CPP_PROBE,
    JAVA_SERVICE,
    PYTHON_ANALYTICS,
    EXTERNAL_SIMULATOR
};

// System health status
enum class HealthStatus {
    OK,
    WARNING,
    ERROR,
    CRITICAL
};

// Core telemetry record - immutable once constructed
struct TelemetryRecord {
    std::string trace_id;
    std::string timestamp;  // ISO-8601 format
    TelemetrySource source;
    double cpu_usage;       // 0.0 - 100.0
    double memory_mb;       // Must be >= 0
    double latency_ms;      // Must be >= 0
    double battery_delta;   // mAh (can be negative for charging)
    HealthStatus status;
    std::optional<std::string> error_code;
    
    // Defensive: Validate on construction
    static std::variant<TelemetryRecord, ErrorResult> create(
        std::string trace_id,
        std::string timestamp,
        TelemetrySource source,
        double cpu_usage,
        double memory_mb,
        double latency_ms,
        double battery_delta,
        HealthStatus status = HealthStatus::OK,
        std::optional<std::string> error_code = std::nullopt
    );
    
private:
    // Private constructor - use create() factory method
    TelemetryRecord(
        std::string tid,
        std::string ts,
        TelemetrySource src,
        double cpu,
        double mem,
        double lat,
        double bat,
        HealthStatus st,
        std::optional<std::string> ec
    ) : trace_id(std::move(tid)),
        timestamp(std::move(ts)),
        source(src),
        cpu_usage(cpu),
        memory_mb(mem),
        latency_ms(lat),
        battery_delta(bat),
        status(st),
        error_code(std::move(ec)) {}
};

// Result type - either success with value or error
template<typename T>
using Result = std::variant<T, ErrorResult>;

} // namespace apple::telemetry

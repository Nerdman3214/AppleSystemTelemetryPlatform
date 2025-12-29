#include "../include/metrics_collector.hpp"
#include <random>
#include <sstream>
#include <iomanip>
#include <ctime>
#include <chrono>
#include <fstream>

// Platform-specific includes for system metrics
#ifdef __linux__
#include <unistd.h>
#include <sys/sysinfo.h>
#include <fstream>
#elif __APPLE__
#include <sys/types.h>
#include <sys/sysctl.h>
#include <mach/mach.h>
#endif

namespace apple::telemetry {

// Implementation details (pImpl idiom for encapsulation)
struct MetricsCollector::Impl {
    std::mt19937 rng{std::random_device{}()};
    std::chrono::steady_clock::time_point last_measurement;
    
    Impl() : last_measurement(std::chrono::steady_clock::now()) {}
};

MetricsCollector::MetricsCollector() 
    : pImpl(std::make_unique<Impl>()) {
    // RAII: pImpl is automatically managed
}

MetricsCollector::Ptr MetricsCollector::create() {
    // Use unique_ptr for safe ownership
    // Note: Can't use make_unique with private constructor
    return Ptr(new MetricsCollector());
}

bool MetricsCollector::isValidCpuUsage(double value) {
    return !std::isnan(value) && value >= 0.0 && value <= 100.0;
}

bool MetricsCollector::isValidMemory(double value) {
    return !std::isnan(value) && value >= 0.0;
}

bool MetricsCollector::isValidLatency(double value) {
    return !std::isnan(value) && value >= 0.0;
}

bool MetricsCollector::isValidBatteryDelta(double value) {
    return !std::isnan(value) && value >= -10000.0 && value <= 10000.0;
}

std::string MetricsCollector::generateTraceId() const {
    // Generate UUID v4
    std::uniform_int_distribution<uint32_t> dist(0, 0xFFFFFFFF);
    
    std::ostringstream oss;
    oss << std::hex << std::setfill('0');
    
    // UUID format: xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx
    oss << std::setw(8) << dist(pImpl->rng) << "-";
    oss << std::setw(4) << (dist(pImpl->rng) & 0xFFFF) << "-";
    oss << "4" << std::setw(3) << (dist(pImpl->rng) & 0x0FFF) << "-";
    oss << std::setw(1) << ((dist(pImpl->rng) & 0x3) | 0x8) 
        << std::setw(3) << (dist(pImpl->rng) & 0x0FFF) << "-";
    oss << std::setw(8) << dist(pImpl->rng) 
        << std::setw(4) << (dist(pImpl->rng) & 0xFFFF);
    
    return oss.str();
}

std::string MetricsCollector::getCurrentTimestamp() const {
    auto now = std::chrono::system_clock::now();
    auto time_t_now = std::chrono::system_clock::to_time_t(now);
    auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(
        now.time_since_epoch()) % 1000;
    
    std::ostringstream oss;
    oss << std::put_time(std::gmtime(&time_t_now), "%Y-%m-%dT%H:%M:%S");
    oss << '.' << std::setfill('0') << std::setw(3) << ms.count() << 'Z';
    
    return oss.str();
}

Result<double> MetricsCollector::getCpuUsage() const {
    // Platform-specific CPU usage collection
    // For demo purposes, this simulates CPU usage with realistic values
    // In production, would use platform-specific APIs
    
#ifdef __linux__
    // Linux: Read from /proc/stat
    std::ifstream stat_file("/proc/stat");
    if (!stat_file.is_open()) {
        return ErrorResult{
            ErrorCode::SYSTEM_CALL_FAILED,
            "Failed to open /proc/stat",
            "cpu_usage"
        };
    }
    
    // Simplified CPU calculation for demo
    // Real implementation would track deltas between readings
    std::uniform_real_distribution<double> dist(5.0, 85.0);
    double cpu = dist(pImpl->rng);
    
    if (!isValidCpuUsage(cpu)) {
        return ErrorResult{
            ErrorCode::INVALID_CPU_RANGE,
            "CPU usage validation failed",
            "cpu_usage"
        };
    }
    
    return cpu;
    
#else
    // Fallback: Simulated metrics for development
    std::uniform_real_distribution<double> dist(5.0, 85.0);
    double cpu = dist(pImpl->rng);
    
    if (!isValidCpuUsage(cpu)) {
        return ErrorResult{
            ErrorCode::INVALID_CPU_RANGE,
            "CPU usage validation failed",
            "cpu_usage"
        };
    }
    
    return cpu;
#endif
}

Result<double> MetricsCollector::getMemoryUsage() const {
    // Platform-specific memory usage collection
    
#ifdef __linux__
    struct sysinfo info;
    if (sysinfo(&info) != 0) {
        return ErrorResult{
            ErrorCode::SYSTEM_CALL_FAILED,
            "sysinfo() call failed",
            "memory_mb"
        };
    }
    
    // Convert to MB
    double used_mb = (info.totalram - info.freeram) / (1024.0 * 1024.0);
    
    if (!isValidMemory(used_mb)) {
        return ErrorResult{
            ErrorCode::INVALID_MEMORY_VALUE,
            "Memory usage validation failed",
            "memory_mb"
        };
    }
    
    return used_mb;
    
#else
    // Fallback: Simulated memory usage
    std::uniform_real_distribution<double> dist(512.0, 4096.0);
    double memory = dist(pImpl->rng);
    
    if (!isValidMemory(memory)) {
        return ErrorResult{
            ErrorCode::INVALID_MEMORY_VALUE,
            "Memory usage validation failed",
            "memory_mb"
        };
    }
    
    return memory;
#endif
}

Result<double> MetricsCollector::measureLatency() const {
    // Measure time since last measurement (simulates operation latency)
    auto now = std::chrono::steady_clock::now();
    auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
        now - pImpl->last_measurement
    );
    
    double latency = static_cast<double>(elapsed.count());
    
    // Add some realistic variation
    std::uniform_real_distribution<double> jitter(-5.0, 15.0);
    latency += jitter(pImpl->rng);
    
    // Ensure non-negative
    latency = std::max(0.0, latency);
    
    if (!isValidLatency(latency)) {
        return ErrorResult{
            ErrorCode::INVALID_LATENCY_VALUE,
            "Latency validation failed",
            "latency_ms"
        };
    }
    
    return latency;
}

Result<double> MetricsCollector::getBatteryDelta() const {
    // Battery delta estimation (in mAh)
    // Negative = charging, Positive = draining
    // This is simulated; real implementation would use platform APIs
    
    std::uniform_real_distribution<double> dist(-0.5, 2.0);
    double battery_delta = dist(pImpl->rng);
    
    if (!isValidBatteryDelta(battery_delta)) {
        return ErrorResult{
            ErrorCode::INVALID_BATTERY_VALUE,
            "Battery delta validation failed",
            "battery_delta"
        };
    }
    
    return battery_delta;
}

Result<TelemetryRecord> MetricsCollector::collectMetrics() {
    // Defensive: Collect each metric, propagate errors if any fail
    
    auto cpu_result = getCpuUsage();
    if (std::holds_alternative<ErrorResult>(cpu_result)) {
        return std::get<ErrorResult>(cpu_result);
    }
    double cpu = std::get<double>(cpu_result);
    
    auto memory_result = getMemoryUsage();
    if (std::holds_alternative<ErrorResult>(memory_result)) {
        return std::get<ErrorResult>(memory_result);
    }
    double memory = std::get<double>(memory_result);
    
    auto latency_result = measureLatency();
    if (std::holds_alternative<ErrorResult>(latency_result)) {
        return std::get<ErrorResult>(latency_result);
    }
    double latency = std::get<double>(latency_result);
    
    auto battery_result = getBatteryDelta();
    if (std::holds_alternative<ErrorResult>(battery_result)) {
        return std::get<ErrorResult>(battery_result);
    }
    double battery = std::get<double>(battery_result);
    
    // Update timestamp for next latency measurement
    pImpl->last_measurement = std::chrono::steady_clock::now();
    
    // Create validated telemetry record
    return TelemetryRecord::create(
        generateTraceId(),
        getCurrentTimestamp(),
        TelemetrySource::CPP_PROBE,
        cpu,
        memory,
        latency,
        battery,
        HealthStatus::OK,
        std::nullopt
    );
}

Result<std::string> MetricsCollector::serializeToJson(const TelemetryRecord& record) const {
    try {
        std::ostringstream json;
        json << std::fixed << std::setprecision(2);
        
        json << "{\n";
        json << "  \"trace_id\": \"" << record.trace_id << "\",\n";
        json << "  \"timestamp\": \"" << record.timestamp << "\",\n";
        json << "  \"source\": \"CPP_PROBE\",\n";
        json << "  \"cpu_usage\": " << record.cpu_usage << ",\n";
        json << "  \"memory_mb\": " << record.memory_mb << ",\n";
        json << "  \"latency_ms\": " << record.latency_ms << ",\n";
        json << "  \"battery_delta\": " << record.battery_delta << ",\n";
        
        json << "  \"status\": \"";
        switch (record.status) {
            case HealthStatus::OK:       json << "OK"; break;
            case HealthStatus::WARNING:  json << "WARNING"; break;
            case HealthStatus::ERROR:    json << "ERROR"; break;
            case HealthStatus::CRITICAL: json << "CRITICAL"; break;
        }
        json << "\"";
        
        if (record.error_code.has_value()) {
            json << ",\n  \"error_code\": \"" << record.error_code.value() << "\"";
        }
        
        json << "\n}";
        
        return json.str();
        
    } catch (const std::exception& e) {
        return ErrorResult{
            ErrorCode::SERIALIZATION_FAILED,
            std::string("JSON serialization failed: ") + e.what(),
            ""
        };
    }
}

} // namespace apple::telemetry

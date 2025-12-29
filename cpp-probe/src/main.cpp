#include "../include/metrics_collector.hpp"
#include <iostream>
#include <thread>
#include <chrono>

/**
 * Demo application for C++ telemetry probe
 * 
 * Demonstrates:
 * - RAII-based resource management
 * - Explicit error handling via Result types
 * - Defensive validation
 * - No raw pointers
 * - No exceptions crossing boundaries
 */

int main() {
    using namespace apple::telemetry;
    
    std::cout << "=== Apple Telemetry C++ Probe ===" << std::endl;
    std::cout << "Defensive Programming Demonstration\n" << std::endl;
    
    // RAII: Create collector with smart pointer
    auto collector = MetricsCollector::create();
    if (!collector) {
        std::cerr << "ERROR: Failed to create metrics collector" << std::endl;
        return 1;
    }
    
    std::cout << "✓ Metrics collector initialized\n" << std::endl;
    
    // Collect metrics 5 times with 2-second intervals
    for (int i = 0; i < 5; ++i) {
        std::cout << "--- Collection " << (i + 1) << " ---" << std::endl;
        
        // Defensive: Explicit error handling
        auto result = collector->collectMetrics();
        
        if (std::holds_alternative<ErrorResult>(result)) {
            // Handle error explicitly
            const auto& error = std::get<ErrorResult>(result);
            std::cerr << "ERROR [" << static_cast<int>(error.code) << "]: " 
                     << error.message;
            if (!error.field_name.empty()) {
                std::cerr << " (field: " << error.field_name << ")";
            }
            std::cerr << std::endl;
            continue;
        }
        
        // Success: Extract telemetry record
        const auto& record = std::get<TelemetryRecord>(result);
        
        // Serialize to JSON
        auto json_result = collector->serializeToJson(record);
        
        if (std::holds_alternative<ErrorResult>(json_result)) {
            const auto& error = std::get<ErrorResult>(json_result);
            std::cerr << "ERROR: Serialization failed: " << error.message << std::endl;
            continue;
        }
        
        const auto& json = std::get<std::string>(json_result);
        std::cout << json << std::endl;
        
        std::cout << std::endl;
        
        // Wait before next collection
        if (i < 4) {
            std::this_thread::sleep_for(std::chrono::seconds(2));
        }
    }
    
    std::cout << "=== Collection Complete ===" << std::endl;
    std::cout << "\nDefensive guarantees maintained:" << std::endl;
    std::cout << "  ✓ No raw pointers" << std::endl;
    std::cout << "  ✓ RAII resource management" << std::endl;
    std::cout << "  ✓ Explicit error handling" << std::endl;
    std::cout << "  ✓ Input validation" << std::endl;
    std::cout << "  ✓ No exceptions across boundaries" << std::endl;
    
    // RAII: collector automatically cleaned up
    return 0;
}

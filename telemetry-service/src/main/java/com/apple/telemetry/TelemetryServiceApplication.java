package com.apple.telemetry;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Apple Telemetry Service - Phase 2
 * 
 * Defensive Engineering Principles:
 * - Typed exceptions, not generic errors
 * - Explicit validation before business logic
 * - Structured logging with correlation IDs
 * - Never hide failures
 * - Fail-safe degradation
 */
@SpringBootApplication
public class TelemetryServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(TelemetryServiceApplication.class, args);
    }
}

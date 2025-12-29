# Apple System Telemetry Platform - Phase 2

> **Production-Grade Telemetry Ingestion with Defensive Programming**

[![Java 21](https://img.shields.io/badge/Java-21-orange.svg)](https://openjdk.org/projects/jdk/21/)
[![C++17](https://img.shields.io/badge/C++-17-blue.svg)](https://en.cppreference.com/w/cpp/17)
[![Spring Boot 3.2](https://img.shields.io/badge/Spring%20Boot-3.2-green.svg)](https://spring.io/projects/spring-boot)

---

## 🎯 Phase 2 - What We Built

**Scope:** Backend telemetry ingestion pipeline with defensive programming from the ground up.

✅ **C++ Performance Probe** — RAII, no raw pointers, explicit error types  
✅ **Java Spring Boot Service** — Typed exceptions, validation-first, structured errors  
✅ **File-Based Persistence** — Immutable, append-only, fail-safe  
✅ **Structured Logging** — JSON logs with correlation IDs  
✅ **Global Exception Handling** — Never hide failures  

---

## 🏗️ Architecture

```
┌─────────────────────────────────┐
│   C++ Performance Probe         │
│   - Collects CPU, memory,       │
│     latency, battery metrics    │
│   - RAII resource management    │
│   - Explicit Result<T, Error>   │
│   - No exceptions across        │
│     module boundaries           │
└────────────┬────────────────────┘
             │ JSON
             ↓
┌─────────────────────────────────┐
│   Java Telemetry Service        │
│   - POST /api/v1/telemetry      │
│   - Validation before logic     │
│   - Typed exception hierarchy   │
│   - Structured error responses  │
│   - Correlation ID propagation  │
└────────────┬────────────────────┘
             │
             ↓
┌─────────────────────────────────┐
│   File-Based Persistence        │
│   - Append-only JSONL           │
│   - Immutable once written      │
│   - Failed records saved        │
│     separately                  │
│   - Daily file rotation         │
└─────────────────────────────────┘
```

---

## 🛠️ Tech Stack

| Component | Technology | Version | Purpose |
|-----------|-----------|---------|---------|
| **C++ Probe** | C++17 | GCC 9+ / Clang 10+ | System metrics collection |
| **Build System** | CMake | 3.15+ | C++ compilation |
| **Backend** | Spring Boot | 3.2.1 | REST API framework |
| **Java** | OpenJDK | 21 | Language runtime |
| **Build Tool** | Maven | 3.8+ | Dependency management |
| **Logging** | Logback + Logstash | Latest | Structured JSON logs |
| **Validation** | Jakarta Validation | Latest | Bean validation |

---

## 📁 Project Structure

```
AppleSystemTelemetryPlatform/
│
├── cpp-probe/                      # C++ Telemetry Probe
│   ├── include/
│   │   ├── telemetry_types.hpp     # Core data types (Result, TelemetryRecord)
│   │   └── metrics_collector.hpp   # Metrics collection interface
│   ├── src/
│   │   ├── telemetry_types.cpp     # Validation logic
│   │   ├── metrics_collector.cpp   # System metrics implementation
│   │   └── main.cpp                # Demo application
│   └── CMakeLists.txt              # Build configuration
│
├── telemetry-service/              # Java Spring Boot Service
│   ├── src/main/java/com/apple/telemetry/
│   │   ├── TelemetryServiceApplication.java
│   │   ├── controller/
│   │   │   └── TelemetryController.java       # REST API endpoints
│   │   ├── service/
│   │   │   ├── ValidationService.java         # Input validation
│   │   │   └── PersistenceService.java        # Storage layer
│   │   ├── model/
│   │   │   ├── TelemetryRecord.java           # DTO with validation
│   │   │   ├── ErrorResponse.java             # Structured errors
│   │   │   └── TelemetryResponse.java         # Success response
│   │   ├── exception/
│   │   │   ├── TelemetryException.java        # Base exception
│   │   │   ├── ValidationException.java       # Validation failures
│   │   │   ├── TelemetryIngestionException.java
│   │   │   ├── ProcessingException.java
│   │   │   ├── DependencyException.java
│   │   │   └── TimeoutException.java
│   │   └── config/
│   │       └── GlobalExceptionHandler.java    # @ControllerAdvice
│   ├── src/main/resources/
│   │   ├── application.yml                    # App configuration
│   │   └── logback-spring.xml                 # Logging config
│   └── pom.xml                                # Maven dependencies
│
├── data/                                       # Data storage
│   ├── telemetry-storage/                     # Valid telemetry
│   ├── telemetry-failed/                      # Failed records
│   └── telemetry_schema.json                  # JSON schema
│
├── design/                                     # Design documents
│   ├── design_doc.md                          # System design
│   └── PROJECT_STATUS.md                      # Phase tracking
│
└── README.md                                   # This file
```

---

## 🚀 Quick Start

### Prerequisites

- **Java 21+** — [OpenJDK Download](https://openjdk.org/projects/jdk/21/)
- **Maven 3.8+** — [Maven Download](https://maven.apache.org/download.cgi)
- **CMake 3.15+** — [CMake Download](https://cmake.org/download/)
- **GCC 9+ or Clang 10+** — C++17 support required

### Build & Run C++ Probe

```bash
cd cpp-probe
mkdir build && cd build
cmake ..
make
./bin/telemetry_probe
```

**Expected Output:**
```json
{
  "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
  "timestamp": "2025-12-28T10:23:45.123Z",
  "source": "CPP_PROBE",
  "cpu_usage": 45.20,
  "memory_mb": 1024.50,
  "latency_ms": 23.40,
  "battery_delta": 0.80,
  "status": "OK"
}
```

### Build & Run Java Service

```bash
cd telemetry-service
mvn clean install
mvn spring-boot:run
```

**Service starts on:** `http://localhost:8080`

### Test the API

**Health Check:**
```bash
curl http://localhost:8080/api/v1/health
```

**Submit Telemetry:**
```bash
curl -X POST http://localhost:8080/api/v1/telemetry \
  -H "Content-Type: application/json" \
  -d '{
    "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
    "timestamp": "2025-12-28T10:23:45.123Z",
    "source": "CPP_PROBE",
    "cpu_usage": 45.2,
    "memory_mb": 1024.5,
    "latency_ms": 23.4,
    "battery_delta": 0.8,
    "status": "OK"
  }'
```

**Success Response (201 Created):**
```json
{
  "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
  "status": "ACCEPTED",
  "timestamp": "2025-12-28T10:23:45.456Z"
}
```

**Test Validation Error:**
```bash
curl -X POST http://localhost:8080/api/v1/telemetry \
  -H "Content-Type: application/json" \
  -d '{
    "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
    "timestamp": "2025-12-28T10:23:45.123Z",
    "source": "CPP_PROBE",
    "cpu_usage": 150.0,
    "memory_mb": 1024.5,
    "latency_ms": 23.4,
    "battery_delta": 0.8,
    "status": "OK"
  }'
```

**Error Response (400 Bad Request):**
```json
{
  "error_code": "VALIDATION_FAILED",
  "message": "Request validation failed",
  "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
  "timestamp": "2025-12-28T10:23:45.789Z",
  "path": "/api/v1/telemetry",
  "details": {
    "field": "cpu_usage",
    "attempted_value": 150.0,
    "constraint": "[0.0, 100.0]"
  }
}
```

---

## 🛡️ Defensive Programming Highlights

### ❌ What We DON'T Do (Common Anti-Patterns)

```java
// NEVER
throw new ResponseStatusException(HttpStatus.INTERNAL_SERVER_ERROR, "Oops... our bad.");

// NEVER
catch (Exception e) {
    // silent
}

// NEVER
String error = "Error occurred";  // Generic, useless
```

### ✅ What We DO (Defensive, Professional)

**1. Typed Exception Hierarchy**
```java
ValidationException          — Field + constraint + attempted value
TelemetryIngestionException  — Root cause preserved
ProcessingException          — Internal failures logged, sanitized for client
DependencyException          — Dependency name included
TimeoutException             — Expected vs actual time
```

**2. Structured Error Responses**
```json
{
  "error_code": "VALIDATION_FAILED",
  "message": "CPU usage value 150.0 is outside valid range",
  "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
  "timestamp": "2025-12-28T10:23:45.789Z",
  "path": "/api/v1/telemetry",
  "details": {
    "field": "cpu_usage",
    "attempted_value": 150.0,
    "constraint": "[0.0, 100.0]"
  }
}
```

**3. Correlation IDs Everywhere**
```java
// Controller sets MDC
MDC.put("trace_id", record.traceId());

// All logs include trace_id
logger.error("Processing failed: trace_id={}", traceId, exception);

// Response includes trace_id
return ErrorResponse.error(traceId, ...);

// MDC cleaned up in finally block
MDC.clear();
```

**4. Validation Before Logic**
```java
// ✅ Validate first
validationService.validate(record);

// Then process
persistenceService.persist(record);
```

**5. C++ RAII & Explicit Errors**
```cpp
// No raw pointers
std::unique_ptr<MetricsCollector> collector;

// Explicit error returns (no exceptions across boundaries)
Result<TelemetryRecord> collectMetrics();

// Returns either: TelemetryRecord or ErrorResult
```

---

## 📊 Data Flow

### Happy Path

```
1. C++ Probe collects metrics
2. Validates locally (CPU range, memory >= 0, etc.)
3. Serializes to JSON
4. POSTs to Java service
5. Java extracts trace_id → sets MDC
6. ValidationService validates schema & ranges
7. PersistenceService appends to JSONL file
8. Returns 201 Created with trace_id
9. MDC cleared
```

### Error Path (Validation Failure)

```
1. Client sends malformed data (CPU = 150.0)
2. Java extracts trace_id → sets MDC
3. ValidationService detects violation
4. Throws ValidationException(field, value, constraint)
5. GlobalExceptionHandler catches
6. Logs full error internally with trace_id
7. Returns 400 Bad Request with structured error
8. Client sees field/constraint, no stack trace
9. Engineers can search logs by trace_id
```

### Error Path (Processing Failure)

```
1. Validation passes
2. Persistence fails (disk full, permissions, etc.)
3. PersistenceService attempts to save to failed directory
4. Throws ProcessingException with root cause
5. GlobalExceptionHandler catches
6. Logs full stack trace internally
7. Returns 500 Internal Server Error (sanitized)
8. Client sees generic message + trace_id
9. Engineers debug with trace_id in logs
```

---

## 📋 API Reference

### POST /api/v1/telemetry

**Ingest telemetry data**

**Request:**
```json
{
  "trace_id": "uuid-v4",
  "timestamp": "ISO-8601",
  "source": "CPP_PROBE | JAVA_SERVICE | PYTHON_ANALYTICS | EXTERNAL_SIMULATOR",
  "cpu_usage": 0.0 - 100.0,
  "memory_mb": >= 0.0,
  "latency_ms": >= 0.0,
  "battery_delta": -10000.0 to 10000.0,
  "status": "OK | WARNING | ERROR | CRITICAL",
  "error_code": "optional string"
}
```

**Responses:**

| Status | Meaning | Body |
|--------|---------|------|
| 201 | Accepted and persisted | `{"trace_id": "...", "status": "ACCEPTED", "timestamp": "..."}` |
| 400 | Validation failed | Structured error with field/constraint details |
| 500 | Processing failed | Sanitized error (details in logs) |

---

## 🔍 Observability

### Structured Logging

**Format:** JSON (via Logstash encoder)

**Every log includes:**
- `timestamp` — ISO-8601
- `trace_id` — Correlation ID (from MDC)
- `severity` — DEBUG, INFO, WARNING, ERROR
- `logger` — Class name
- `message` — Log message
- `thread` — Thread name

**Example Log Entry:**
```json
{
  "timestamp": "2025-12-28T10:23:45.123Z",
  "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
  "severity": "ERROR",
  "logger": "com.apple.telemetry.service.PersistenceService",
  "message": "Failed to persist telemetry data",
  "thread": "http-nio-8080-exec-1",
  "stack_trace": "..."
}
```

### Log Files

- **Console:** Structured JSON for development
- **File:** `logs/telemetry-service.log` (rotated daily, 30-day retention, 1GB cap)

### Querying Logs by trace_id

```bash
# Find all logs for a specific request
grep "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d" logs/telemetry-service.log
```

---

## 🧪 Testing Strategy

### Manual Testing

**1. Valid Data:**
```bash
curl -X POST http://localhost:8080/api/v1/telemetry \
  -H "Content-Type: application/json" \
  -d @test-data/valid-telemetry.json
```

**2. Invalid CPU:**
```bash
curl -X POST http://localhost:8080/api/v1/telemetry \
  -H "Content-Type: application/json" \
  -d '{"trace_id": "...", "cpu_usage": 150.0, ...}'
```

**3. Missing Field:**
```bash
curl -X POST http://localhost:8080/api/v1/telemetry \
  -H "Content-Type: application/json" \
  -d '{"trace_id": "...", ...}'  # Missing cpu_usage
```

**4. Future Timestamp:**
```bash
curl -X POST http://localhost:8080/api/v1/telemetry \
  -H "Content-Type: application/json" \
  -d '{"timestamp": "2099-01-01T00:00:00.000Z", ...}'
```

### Verify Persistence

```bash
# Check stored telemetry
cat data/telemetry-storage/telemetry_2025-12-28.jsonl

# Check failed records
cat data/telemetry-failed/failed_telemetry_2025-12-28.jsonl
```

---

## 🎯 Phase 2 Exit Criteria

**All requirements met:**

- ✅ C++ probe emits validated telemetry (RAII, no raw pointers)
- ✅ Java service rejects invalid data explicitly (typed exceptions)
- ✅ Custom exception hierarchy exists (5 types + base)
- ✅ Global exception handler implemented (@ControllerAdvice)
- ✅ Persistence layer stores raw telemetry (append-only, immutable)
- ✅ Logs are structured & traceable (JSON, trace_id in MDC)
- ✅ No generic error messages (field + constraint always included)

---

## 💡 Interview Talking Points

### "How do you handle errors in distributed systems?"

> "We use typed exceptions with explicit error codes, so every failure mode is documented and actionable. For example, instead of throwing a generic `ResponseStatusException`, we throw `ValidationException` with the field name, attempted value, and constraint violated. Every error includes a correlation ID (`trace_id`) that flows through all layers, allowing us to trace failures end-to-end across C++, Java, and eventually Python."

### "Explain your approach to defensive programming."

> "We validate at the boundary before any business logic runs. In C++, we use RAII and `std::variant<T, ErrorResult>` for explicit error handling without exceptions crossing module boundaries. In Java, validation happens in a dedicated `ValidationService` before persistence. If validation fails, we throw a typed exception with specific details — never a generic 'error occurred' message."

### "How do you ensure observability?"

> "Every request gets a unique `trace_id` that propagates through all components. We use SLF4J's MDC to attach the `trace_id` to every log in that request's context. Logs are structured JSON with timestamps, severity, logger, and the trace_id. This means if a user reports an issue, we can search logs by their trace_id and see exactly what happened across the entire system."

### "What makes this production-grade?"

> "Three things: First, explicit failure modes — we have 5 typed exception classes, each representing a specific failure category. Second, immutable, append-only persistence with a separate recovery directory for failed writes. Third, graceful degradation — if persistence fails, we attempt to save to a recovery location before returning an error, so data is never silently lost."

---

## 🚧 Next Steps (Phase 3)

- Integration tests with end-to-end correlation ID propagation
- Circuit breaker pattern for dependency failures
- Performance benchmarking (target: 10,000 events/s)
- Python analytics engine (percentiles, regression detection)

---

## 📚 Documentation

- [Design Document](design/design_doc.md) — Complete system design
- [Project Status](design/PROJECT_STATUS.md) — Phase tracking

---

**Phase 2 Status:** ✅ COMPLETE  
**Last Updated:** December 28, 2025  
**Author:** Steven

# Apple System Telemetry & Optimization Platform
## Design Document — Phase 1

**Version:** 1.0  
**Date:** December 27, 2025  
**Author:** Steven  
**Status:** Design Phase

---

## Table of Contents

1. [Problem Statement](#1-problem-statement)
2. [System Architecture](#2-system-architecture)
3. [Telemetry Data Model](#3-telemetry-data-model)
4. [Defensive Programming Guarantees](#4-defensive-programming-guarantees)
5. [Error Taxonomy](#5-error-taxonomy)
6. [API Design](#6-api-design)
7. [Defensive Design by Language](#7-defensive-design-by-language)
8. [Observability & Logging Strategy](#8-observability--logging-strategy)
9. [Failure Modes & Graceful Degradation](#9-failure-modes--graceful-degradation)
10. [Performance Considerations](#10-performance-considerations)
11. [Security & Privacy](#11-security--privacy)
12. [Phase 1 Exit Criteria](#12-phase-1-exit-criteria)

---

## 1. Problem Statement

### 1.1 Problem We Are Solving

Modern distributed systems generate massive amounts of telemetry data — CPU usage, memory consumption, network latency, battery drain, error rates — but **raw data alone does not produce actionable insight**.

Engineering teams need:

- **Trustworthy metrics** with explicit provenance
- **Reproducible analysis** with clear methodology
- **Clear failure signals** that don't hide root causes
- **Safe degradation** when components fail or are unavailable

Too often, systems fail silently, logs lack context, and errors provide no path to resolution.

### 1.2 Project Goal

Design and implement a **multi-language telemetry platform** that:

1. **Collects** system performance data with minimal overhead
2. **Validates** and persists it safely with strict schema enforcement
3. **Analyzes** it for regressions, anomalies, and trends
4. **Exposes** insights via well-designed APIs
5. **Never hides failures** — all errors are observable, attributable, and actionable

This is not an academic exercise. This simulates real operational challenges found in production systems at scale.

### 1.3 Core Principles

- **Errors are data** — they must be structured, logged, and queryable
- **Fail fast, fail safe** — detect problems early, degrade gracefully
- **Correlation over guesswork** — every request is traceable end-to-end
- **Typed contracts over generic exceptions** — explicit failure modes
- **Metrics without context are noise** — always include attribution

---

## 2. System Architecture

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────┐
│      C++ Performance Probe              │
│  (Native metric collection)             │
│  - CPU, Memory, Latency sampling        │
│  - RAII, bounds checking, no raw ptrs   │
└──────────────┬──────────────────────────┘
               │ Validated Metrics
               ↓
┌─────────────────────────────────────────┐
│      Java Telemetry Service             │
│  (Validation, Persistence, APIs)        │
│  - Input validation                     │
│  - Typed error handling                 │
│  - Correlation ID propagation           │
│  - RESTful APIs                         │
└──────────────┬──────────────────────────┘
               │ Structured Logs + APIs
               ↓
┌─────────────────────────────────────────┐
│      Python Analytics Engine            │
│  (Statistical Analysis & Insights)      │
│  - Regression detection                 │
│  - Anomaly identification               │
│  - Trend analysis                       │
│  - Schema validation on ingestion       │
└──────────────┬──────────────────────────┘
               │
               ↓
      [ Reports, Alerts, Dashboards ]
```

### 2.2 Ownership Boundaries

Each layer has **clear, explicit responsibilities** and does not know too much about other layers.

| Layer                    | Responsibility                                      | Language  |
|--------------------------|-----------------------------------------------------|-----------|
| **Performance Probe**    | Fast, safe metric collection with minimal overhead | C++17     |
| **Telemetry Service**    | Validation, persistence, API exposure               | Java 21   |
| **Analytics Engine**     | Statistical analysis, trend detection, insights     | Python 3.10 |

**Key Design Decision:** Each layer validates its own inputs and handles its own failures. No layer assumes another layer is correct.

### 2.3 Communication Protocol

- **C++ → Java:** Structured metric payloads (JSON or binary protocol)
- **Java → Python:** REST API or message queue
- **All layers:** Propagate `trace_id` for end-to-end correlation

---

## 3. Telemetry Data Model

### 3.1 Core Telemetry Record

Every metric event **must** contain the following fields:

| Field           | Type      | Description                                     | Defensive Purpose                |
|-----------------|-----------|-------------------------------------------------|----------------------------------|
| `trace_id`      | UUID      | Unique identifier for request tracing           | Correlation across layers        |
| `timestamp`     | ISO-8601  | When the metric was collected                   | Ordering, replay, analysis       |
| `source`        | enum      | Component that generated the metric             | Attribution, filtering           |
| `cpu_usage`     | float     | CPU utilization (0.0 - 100.0)                   | Performance tracking             |
| `memory_mb`     | float     | Memory consumption in megabytes                 | Capacity planning                |
| `latency_ms`    | float     | Operation latency in milliseconds               | User experience impact           |
| `battery_delta` | float     | Estimated battery drain (mAh)                   | Energy efficiency                |
| `status`        | enum      | Health status: OK, WARNING, ERROR, CRITICAL     | Alerting, health checks          |
| `error_code`    | string?   | Optional error code if status != OK             | Failure analysis                 |
| `metadata`      | map       | Additional context (key-value pairs)            | Extensibility without breaking changes |

### 3.2 Schema Validation Rules

**Mandatory checks at ingestion:**

1. `trace_id` must be a valid UUID v4
2. `timestamp` must be in ISO-8601 format and not in the future
3. `cpu_usage` must be in range [0.0, 100.0]
4. `memory_mb` must be non-negative
5. `latency_ms` must be non-negative
6. `source` must be a recognized component
7. `status` must be a valid enum value

**Defensive Rule:** If validation fails, reject the record immediately with a descriptive error. **Never accept malformed data.**

### 3.3 Source Enum

```
PERFORMANCE_PROBE_CPP
TELEMETRY_SERVICE_JAVA
ANALYTICS_ENGINE_PYTHON
EXTERNAL_SIMULATOR
```

### 3.4 Status Enum

```
OK         — Normal operation
WARNING    — Degraded but functional
ERROR      — Operation failed
CRITICAL   — System instability
```

---

## 4. Defensive Programming Guarantees

### 4.1 Global Rules (All Languages)

These are **non-negotiable system invariants**:

#### 🚫 Forbidden

- **Silent failures** — if something fails, it must be logged
- **Catch-all exceptions** — no `catch (Exception e)` without re-throwing or logging
- **Generic error messages** — "Oops, our bad" or "Error occurred"
- **Missing context** — errors without `trace_id`, timestamps, or root cause
- **Swallowing errors** — empty catch blocks or ignored return codes

#### ✅ Required

- **Typed errors** — domain-specific exceptions (e.g., `TelemetryValidationException`)
- **Structured logs** — JSON-formatted, queryable, machine-readable
- **Correlation IDs** — every request carries a `trace_id`
- **Fail-safe behavior** — degrade gracefully, never cascade failures
- **Explicit contracts** — APIs document all possible error states

### 4.2 Defensive Mindset

> "Assume all external input is malicious or malformed until proven otherwise."

This applies to:

- User input
- Data from other services
- File system reads
- Network responses
- Configuration files

**Never trust. Always validate.**

---

## 5. Error Taxonomy

### 5.1 Java Error Categories

Instead of generic `Exception` or `RuntimeException`, we define **typed, domain-specific errors**:

| Error Type                     | Meaning                                    | Example                                      |
|--------------------------------|--------------------------------------------|----------------------------------------------|
| `ValidationException`          | Input failed schema validation             | CPU usage out of range                       |
| `TelemetryIngestionException`  | Failed to ingest telemetry data            | C++ probe unreachable                        |
| `ProcessingException`          | Internal processing failure                | Database write failed                        |
| `DependencyException`          | Downstream dependency failure              | Python analytics service timeout             |
| `TimeoutException`             | Operation exceeded SLA                     | Request took >500ms                          |
| `ResourceExhaustedException`   | System resource limit reached              | Out of memory, disk full                     |

### 5.2 Error Response Structure

**All errors returned via API must follow this structure:**

```json
{
  "error_code": "TELEMETRY_VALIDATION_FAILED",
  "message": "CPU usage value 150.0 exceeds valid range [0.0, 100.0]",
  "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
  "timestamp": "2025-03-05T19:12:44.123Z",
  "field": "cpu_usage",
  "attempted_value": 150.0,
  "valid_range": "[0.0, 100.0]"
}
```

**Why this matters:**

- Clients can handle errors programmatically
- Logs remain rich and queryable
- Debugging is actionable
- No internal stack traces leak to users

### 5.3 Error Severity Levels

| Severity   | Meaning                              | Action                                  |
|------------|--------------------------------------|-----------------------------------------|
| `DEBUG`    | Diagnostic information               | Log only                                |
| `INFO`     | Normal operational event             | Log only                                |
| `WARNING`  | Degraded but functional              | Log + metric                            |
| `ERROR`    | Operation failed                     | Log + metric + alert                    |
| `CRITICAL` | System-level failure                 | Log + metric + alert + escalate         |

---

## 6. API Design

### 6.1 Telemetry Ingestion Endpoint

**Endpoint:** `POST /api/v1/telemetry`

**Request Body:**

```json
{
  "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
  "timestamp": "2025-03-05T19:12:44.123Z",
  "source": "PERFORMANCE_PROBE_CPP",
  "cpu_usage": 45.2,
  "memory_mb": 1024.5,
  "latency_ms": 23.4,
  "battery_delta": 0.8,
  "status": "OK"
}
```

**Success Response (201 Created):**

```json
{
  "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
  "status": "ACCEPTED",
  "timestamp": "2025-03-05T19:12:44.456Z"
}
```

**Error Response (400 Bad Request):**

```json
{
  "error_code": "VALIDATION_FAILED",
  "message": "CPU usage value out of range",
  "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
  "timestamp": "2025-03-05T19:12:44.456Z",
  "details": {
    "field": "cpu_usage",
    "value": 150.0,
    "constraint": "[0.0, 100.0]"
  }
}
```

### 6.2 Contract Guarantees

1. **Never returns raw stack traces** — internal errors are sanitized
2. **Always returns a `trace_id`** — even for errors
3. **Errors are machine-readable** — structured JSON, not plain text
4. **Failures are logged internally** — with full context

### 6.3 Metrics Query Endpoint (Future)

**Endpoint:** `GET /api/v1/metrics`

**Query Parameters:**

- `start_time` (ISO-8601)
- `end_time` (ISO-8601)
- `source` (optional filter)
- `status` (optional filter)

**Response:** Array of telemetry records matching criteria

---

## 7. Defensive Design by Language

### 7.1 C++ Defensive Guarantees

**Principles:**

1. **RAII Everywhere** — no manual memory management
2. **No Raw Pointers** — use `std::unique_ptr`, `std::shared_ptr`
3. **Bounds Checking** — validate array/vector access
4. **Explicit Failure Returns** — use `std::optional<T>` or `std::expected<T, E>`
5. **Input Validation at Boundaries** — never assume caller correctness

**Example Philosophy:**

> "C++ code never assumes correctness of external input. Every entry point validates. Every allocation is guarded. Every pointer is owned."

**Forbidden Patterns:**

```cpp
// ❌ NEVER
char* buffer = new char[size];  // Raw ownership
int value = array[index];       // Unchecked access
void processData(Data* data);   // Raw pointer parameter
```

**Required Patterns:**

```cpp
// ✅ ALWAYS
auto buffer = std::make_unique<char[]>(size);
if (index < array.size()) { /* safe access */ }
void processData(const std::shared_ptr<Data>& data);
```

### 7.2 Java Defensive Guarantees

**Principles:**

1. **Typed Exceptions** — no generic `Exception` or `RuntimeException`
2. **Input Validation** — validate at controller layer, not deep in logic
3. **Immutable DTOs** — prevent accidental mutation
4. **Null Safety** — use `Optional<T>` where appropriate
5. **Correlation ID Propagation** — attach `trace_id` to all logs

**Example Philosophy:**

> "Java code validates at the boundary, propagates typed errors, and never hides failures."

**Forbidden Patterns:**

```java
// ❌ NEVER
throw new RuntimeException("Error occurred");
catch (Exception e) { /* silent */ }
throw new ResponseStatusException(HttpStatus.INTERNAL_SERVER_ERROR, "Oops");
```

**Required Patterns:**

```java
// ✅ ALWAYS
throw new ValidationException("CPU usage out of range", traceId, fieldName);
catch (SpecificException e) { 
    logger.error("Failed to process telemetry", e);
    throw new ProcessingException("Telemetry processing failed", traceId, e);
}
```

**Spring Boot Error Handling Strategy:**

- Use `@ControllerAdvice` for global error handling
- Return structured error responses
- Never leak internal details
- Always log full context internally

### 7.3 Python Defensive Guarantees

**Principles:**

1. **Schema Validation** — use Pydantic or dataclasses with validation
2. **Explicit Type Hints** — all public functions have type annotations
3. **Graceful Fallbacks** — analytics failures do not destroy raw data
4. **Logging All Failures** — structured logging with `trace_id`
5. **Never Silence Exceptions** — no empty `except:` blocks

**Example Philosophy:**

> "Python code treats data as untrusted until validated. Analysis failures never cascade to data loss."

**Forbidden Patterns:**

```python
# ❌ NEVER
try:
    process_data()
except:
    pass

def analyze(data):  # No type hints
    # No validation
```

**Required Patterns:**

```python
# ✅ ALWAYS
from typing import List, Optional
from pydantic import BaseModel, validator

class TelemetryRecord(BaseModel):
    trace_id: str
    cpu_usage: float
    
    @validator('cpu_usage')
    def validate_cpu(cls, v):
        if not 0.0 <= v <= 100.0:
            raise ValueError("CPU usage out of range")
        return v

try:
    result = analyze_metrics(data)
except AnalysisException as e:
    logger.error(f"Analysis failed: {e}", extra={"trace_id": trace_id})
    # Fallback: store raw data for later analysis
```

---

## 8. Observability & Logging Strategy

### 8.1 Structured Logging Format

**Every log entry must contain:**

| Field       | Type      | Description                        |
|-------------|-----------|------------------------------------|
| `timestamp` | ISO-8601  | When the event occurred            |
| `trace_id`  | UUID      | Correlation ID                     |
| `component` | string    | Which service/module logged this   |
| `severity`  | enum      | DEBUG, INFO, WARNING, ERROR, CRITICAL |
| `message`   | string    | Human-readable description         |
| `metadata`  | object    | Additional structured context      |

**Example Log Entry (JSON):**

```json
{
  "timestamp": "2025-03-05T19:12:44.123Z",
  "trace_id": "7b2c9e4a-3f1d-4c8b-a9e2-8d7f6b5a4c3d",
  "component": "TelemetryService",
  "severity": "ERROR",
  "message": "Failed to validate telemetry record",
  "metadata": {
    "error_code": "VALIDATION_FAILED",
    "field": "cpu_usage",
    "value": 150.0,
    "constraint": "[0.0, 100.0]"
  }
}
```

### 8.2 Correlation ID Propagation

**Critical Requirement:** The `trace_id` must flow through **all layers**:

1. Generated at entry point (C++ probe or API gateway)
2. Passed to Java service
3. Propagated to Python analytics
4. Included in all logs
5. Returned in all API responses

This enables:

- End-to-end request tracing
- Debugging across service boundaries
- Root cause analysis

### 8.3 Logging Levels

| Level      | Use Case                                           | Example                                    |
|------------|----------------------------------------------------|--------------------------------------------|
| `DEBUG`    | Detailed diagnostic info (dev/staging only)        | "Validating field: cpu_usage"              |
| `INFO`     | Normal operational events                          | "Telemetry record accepted"                |
| `WARNING`  | Unexpected but handled conditions                  | "Slow response from analytics service"     |
| `ERROR`    | Operation failed, but system still functional      | "Failed to process telemetry record"       |
| `CRITICAL` | System-level failure requiring immediate attention | "Database connection pool exhausted"       |

**Production Rule:** Only `INFO` and above in production. `DEBUG` only in development.

---

## 9. Failure Modes & Graceful Degradation

### 9.1 Failure Scenarios

| Scenario                           | Impact                               | Mitigation                                         |
|------------------------------------|--------------------------------------|----------------------------------------------------|
| C++ probe timeout                  | No new metrics collected             | Use cached/fallback metrics, log warning           |
| Java service database down         | Cannot persist telemetry             | Buffer in memory, retry with backoff, alert        |
| Python analytics service crash     | No real-time insights                | Continue collecting data, analyze in batch mode    |
| Network partition                  | Inter-service communication fails    | Circuit breaker pattern, degrade to local mode     |
| Invalid telemetry data             | Corrupt/malformed records            | Reject, log with details, return clear error       |

### 9.2 Degradation Strategy

**Principle:** Never let one component's failure cascade to others.

**Example: C++ Probe Timeout**

```
IF (C++ probe does not respond within 500ms):
    LOG WARNING with trace_id
    RETURN fallback metrics (last known good values)
    INCREMENT timeout_counter metric
    CONTINUE operation
```

**Example: Python Analytics Failure**

```
IF (Python analytics service fails):
    LOG ERROR with trace_id and exception
    STORE raw telemetry data to persistent queue
    RETURN success to caller (data is safe)
    SCHEDULE batch analysis retry
```

### 9.3 Circuit Breaker Pattern

For external dependencies (databases, services), implement circuit breaker:

- **Closed:** Normal operation
- **Open:** Dependency is down, fail fast
- **Half-Open:** Testing if dependency recovered

This prevents cascading failures and reduces unnecessary retry storms.

---

## 10. Performance Considerations

### 10.1 Performance Requirements

| Metric                          | Target           | Why It Matters                          |
|---------------------------------|------------------|-----------------------------------------|
| Metric collection overhead      | < 5% CPU         | Telemetry must not degrade system       |
| API response time (p95)         | < 100ms          | User experience                         |
| Telemetry ingestion rate        | 10,000 events/s  | Scale to production-like loads          |
| Analytics query time (p95)      | < 2s             | Interactive analysis                    |

### 10.2 Optimization Strategy

- **C++ Probe:** Sampling, not continuous polling
- **Java Service:** Connection pooling, async processing
- **Python Analytics:** Vectorized operations (NumPy), batch processing

**Rule:** Measure first, optimize second. No premature optimization.

---

## 11. Security & Privacy

### 11.1 Security Principles

1. **No sensitive data in logs** — PII, credentials, keys must be redacted
2. **Input sanitization** — prevent injection attacks
3. **Rate limiting** — prevent abuse/DoS
4. **Least privilege** — each component has minimal permissions

### 11.2 Privacy Considerations

- Telemetry data may contain user behavior patterns
- Aggregate before exposing via APIs
- Support data retention policies (auto-delete after N days)
- Support opt-out mechanisms

---

## 12. Phase 1 Exit Criteria

Phase 1 is **complete** when:

- ✅ `design_doc.md` exists and covers all required sections
- ✅ Telemetry data model is fully specified
- ✅ Error taxonomy is defined with typed exceptions
- ✅ API contracts are documented with request/response examples
- ✅ Defensive programming rules are documented for each language
- ✅ Observability strategy (logging, correlation) is specified
- ✅ Failure modes and degradation strategies are documented
- ✅ Architecture diagram explains ownership boundaries

**At this point, we are ready for Phase 2: Implementation.**

---

## Next Steps (Phase 2 Preview)

Phase 2 will implement:

1. C++ performance probe with RAII and bounds checking
2. Java Spring Boot service with typed error handling
3. Python analytics engine with schema validation
4. Unit tests for failure scenarios
5. Integration tests with correlation ID propagation

**Review Checkpoint:** Before moving to Phase 2, ensure all Phase 1 deliverables are complete and validated.

---

**Document Status:** ✅ Phase 1 Complete — Ready for Implementation  
**Last Updated:** December 27, 2025

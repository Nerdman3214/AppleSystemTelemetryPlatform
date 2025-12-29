# Apple System Telemetry Platform

**Multi-language defensive telemetry system demonstrating production-grade engineering practices**

**Phase 3 Complete** ✅ - Full integration: C++ collection → Java ingestion → Python analytics → REST API

---

## Project Status

| Phase | Status | Description |
|-------|--------|-------------|
| Phase 1 | ✅ Complete | System design, defensive architecture, schema definition |
| Phase 2 | ✅ Complete | C++ probe (RAII), Java Spring Boot service, typed exceptions |
| Phase 3 | ✅ Complete | Python analytics engine, Java integration, REST API endpoints |

**All defensive programming principles implemented across 3 languages!**

---

## Architecture

```
┌─────────────────┐      ┌───────────────────────┐      ┌──────────────────────┐
│   C++ Probe     │─────▶│   Java Service        │─────▶│  Python Analytics    │
│                 │ JSON │                       │Trigger│                      │
│ - System metrics│      │ - Validation          │      │ - Feature extraction │
│ - RAII patterns │      │ - Persistence         │      │ - Anomaly detection  │
│ - Result<T>     │      │ - REST API            │      │ - Statistical methods│
└─────────────────┘      └───────────────────────┘      └──────────────────────┘
                                  │                              │
                                  │ Read Features                │ Write Features
                                  ▼                              ▼
                         ┌────────────────────────────────────────────┐
                         │   Feature Store (Filesystem)               │
                         │   python/data/features/YYYY-MM-DD/         │
                         │   - Immutable JSON outputs                 │
                         │   - Atomic writes (temp + rename)          │
                         └────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites
- C++17 compiler, CMake 3.15+
- Java 21, Maven 3.8+
- Python 3.11+

### 1. Build C++ Probe
```bash
cd cpp-probe && mkdir -p build && cd build
cmake .. && make
```

### 2. Install Python Dependencies
```bash
cd python && pip install -r requirements.txt
```

### 3. Build Java Service
```bash
cd telemetry-service
mvn clean package
```

### 4. Start Java Service
```bash
java -jar target/telemetry-service-0.0.1-SNAPSHOT.jar
# Service runs on http://localhost:8080
```

### 5. Run End-to-End Test
```bash
./test_integration.sh
```

**Expected Output**: ✓ All integration tests passed (ingestion, analytics, feature retrieval)

---

## API Endpoints

### Telemetry Ingestion
```bash
# Ingest telemetry data
POST /api/v1/telemetry
Content-Type: application/json

{
  "trace_id": "550e8400-e29b-41d4-a716-446655440000",
  "source": "MacBook-Pro-2023",
  "timestamp": "2025-12-28T10:00:00Z",
  "metrics": {
    "cpu_usage": 45.3,
    "memory_mb": 1024.5,
    "latency_ms": 125.7,
    "battery_percent": 78.2
  }
}
```

**Response (201 Created)**:
```json
{
  "trace_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "ACCEPTED",
  "timestamp": "2025-12-28T10:00:01Z"
}
```

### Analytics Operations

#### Trigger Analytics Job
```bash
curl -X POST http://localhost:8080/api/v1/analytics/trigger
```

**Response (200 OK)**:
```json
{
  "trace_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "status": "SUCCESS",
  "message": "Analytics job completed successfully",
  "execution_time_ms": 1234
}
```

#### Get Computed Features
```bash
# Get latest features
curl http://localhost:8080/api/v1/analytics/features

# Get specific date
curl http://localhost:8080/api/v1/analytics/features?date=2025-12-28
```

**Response (200 OK)**:
```json
[
  {
    "features": {
      "window_start": "2025-12-28T00:00:00",
      "window_end": "2025-12-28T01:00:00",
      "record_count": 120,
      "latency_p95": 250.5,
      "latency_p99": 380.2,
      "memory_growth_slope_mb_per_min": 0.5,
      "cpu_volatility": 12.3
    },
    "anomalies": {
      "latency_spike_detected": false,
      "memory_leak_detected": true,
      "memory_growth_slope_mb_per_min": 1.5,
      "cpu_anomaly_detected": false,
      "battery_regression_detected": false
    },
    "version": "1.0.0",
    "source_record_ids": ["uuid1", "uuid2", ...],
    "feature_extraction_timestamp": "2025-12-28T10:30:00Z"
  }
]
```

---

## Complete Documentation

| Document | Description |
|----------|-------------|
| **[INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md)** | Detailed Java ↔ Python integration, subprocess management, feature reading |
| **[README_PHASE3_ANALYTICS.md](README_PHASE3_ANALYTICS.md)** | Python analytics engine deep dive, statistical methods |
| **[README_PHASE2.md](README_PHASE2.md)** | C++ probe and Java service architecture |
| **[design/design_doc.md](design/design_doc.md)** | Complete system design and defensive principles |
| **[design/PROJECT_STATUS.md](design/PROJECT_STATUS.md)** | Phase tracking and completion status |

---

## Key Features

### Multi-Language Architecture
- **C++**: RAII resource management, `Result<T, Error>` pattern, no raw pointers
- **Java**: Typed exception hierarchy, Spring Boot 3.2.1, Jakarta validation, structured logging
- **Python**: Pydantic 2.5.3 validation, pandas/scipy statistics, immutable feature outputs

### Defensive Programming Guarantees

✅ **No Generic Errors**
- Every failure mode has a typed exception with specific fields
- `ValidationException` includes `fieldName`, `attemptedValue`, `constraint`
- `AnalyticsExecutionException` captures `exitCode`, `stderr`, `executionTimeMs`

✅ **No Silent Failures**
- Subprocess failures throw exceptions (non-zero exit = failure)
- Pydantic validation errors preserved in `InvalidDataStore`
- All exceptions handled by `GlobalExceptionHandler`

✅ **Full Traceability**
- `trace_id` (UUID v4) generated in C++/Java
- Propagates through Java service via MDC
- Passed to Python via environment variable
- Included in all log messages and responses

✅ **Immutable Outputs**
- Python feature store uses `frozen=True` Pydantic models
- JSON outputs include `version` and `source_record_ids`
- Atomic writes (temp file + rename) prevent partial reads

✅ **Explainable Methods**
- Z-score anomaly detection (3σ threshold)
- Percentile metrics (p50, p95, p99)
- Linear regression for memory growth
- No black-box ML models

---

## Analytics Capabilities

### Feature Extraction
- **Latency**: mean, median, p95, p99, min, max
- **Memory**: mean, max, growth slope (MB/min)
- **CPU**: mean, max, volatility (std dev)
- **Battery**: mean, min, drain rate (%/hour)
- **Crashes**: count, rate per 1000 sessions

### Anomaly Detection
| Anomaly Type | Method | Threshold |
|--------------|--------|-----------|
| Latency spike | Z-score | > 3σ |
| Memory leak | Linear regression slope | > 1.0 MB/min |
| CPU anomaly | Z-score | > 3σ |
| Battery regression | Percent increase | > 20% vs baseline |
| Crash spike | Rate increase | > 2x baseline |

All methods are **explainable** - no neural networks or black boxes.

---

## Project Structure

```
AppleSystemTelemetryPlatform/
├── cpp-probe/                          # Phase 2: C++ metrics collection
│   ├── include/
│   │   ├── telemetry_types.hpp        # RAII types, Result<T>
│   │   └── metrics_collector.hpp      # System metrics interface
│   └── src/
│       ├── telemetry_types.cpp        # Validation implementation
│       ├── metrics_collector.cpp      # Platform-specific collection
│       └── main.cpp                   # Demo application
│
├── telemetry-service/                  # Phase 2 & 3: Java Spring Boot
│   └── src/main/java/com/apple/telemetry/
│       ├── exception/                 # Typed exception hierarchy (8 classes)
│       │   ├── TelemetryException.java (base)
│       │   ├── ValidationException.java
│       │   ├── AnalyticsExecutionException.java
│       │   ├── FeatureNotFoundException.java
│       │   └── ...
│       ├── dto/                       # Java ↔ Python interop
│       │   ├── WindowedFeaturesDTO.java
│       │   ├── AnomalyDetectionDTO.java
│       │   ├── FeatureOutputDTO.java
│       │   └── AnalyticsJobResponse.java
│       ├── service/
│       │   ├── ValidationService.java      # Pre-ingestion validation
│       │   ├── PersistenceService.java     # JSONL storage
│       │   └── AnalyticsService.java       # Python subprocess management
│       ├── controller/
│       │   └── TelemetryController.java    # REST endpoints
│       ├── config/
│       │   └── GlobalExceptionHandler.java # Centralized error handling
│       └── model/
│           ├── TelemetryRecord.java
│           └── ErrorResponse.java
│
├── python/                             # Phase 3: Analytics engine
│   ├── analytics/
│   │   ├── models.py                  # Pydantic validation models
│   │   ├── feature_extraction.py     # Statistical aggregates
│   │   ├── anomaly_detection.py      # Z-score, thresholds, regression
│   │   ├── feature_store.py          # Immutable storage with atomic writes
│   │   ├── engine.py                 # Orchestrator
│   │   └── logger.py                 # Structured logging (loguru)
│   ├── data/
│   │   ├── features/YYYY-MM-DD/      # Computed features by date
│   │   └── invalid/YYYY-MM-DD/       # Invalid records (never dropped)
│   ├── requirements.txt              # Pinned dependencies (pandas, scipy, etc.)
│   └── demo_analytics.py             # CLI entry point (called by Java)
│
├── design/                            # Phase 1: Design documents
│   ├── design_doc.md                 # Complete system design
│   └── PROJECT_STATUS.md             # Phase tracking
│
├── data/                              # Runtime data
│   ├── telemetry/                    # Ingested telemetry (JSONL)
│   └── telemetry-failed/             # Failed ingestion (for debugging)
│
├── INTEGRATION_GUIDE.md              # Java ↔ Python integration details
├── README_PHASE3_ANALYTICS.md        # Python analytics deep dive
├── README_PHASE2.md                  # C++ & Java documentation
├── test_integration.sh               # End-to-end test script
└── build.sh                          # Build all components
```

---

## What Makes This Different?

### ❌ What We DON'T Do (Generic Microservices)
- Generic `ResponseStatusException(HttpStatus.INTERNAL_SERVER_ERROR, "Oops")`
- Silent subprocess failures
- Unstructured error responses
- Null checks without validation
- Direct Python imports in Java (no JNI/Jython)
- Blocking operations without timeouts
- Partial writes to storage

### ✅ What We DO (Defensive Engineering)
- **Typed exception hierarchy**: Every failure mode has a specific exception class
- **Explicit subprocess management**: Timeout enforcement, exit code validation, stderr capture
- **Trace ID propagation**: Correlation across C++, Java, Python boundaries
- **Read-only access patterns**: Java never modifies Python outputs
- **Immutable feature outputs**: Frozen Pydantic models with full lineage
- **Atomic writes**: Temp file + rename for consistency
- **Defensive validation**: Pydantic at every boundary, no assumptions
- **Structured logging**: JSON logs with trace_id in all layers

---

## Testing

### Unit Tests (Coming Soon)
- C++ tests with Google Test
- Java tests with JUnit 5 and Mockito
- Python tests with pytest

### Integration Tests
Run the complete end-to-end test:
```bash
./test_integration.sh
```

**What it tests**:
1. Java service health check
2. Telemetry ingestion (mocked C++ output)
3. Analytics job trigger (Java → Python subprocess)
4. Feature computation (Python analytics engine)
5. Feature retrieval (Java reads Python output)
6. Feature store filesystem persistence

---

## Production Readiness Checklist

### ✅ Implemented
- [x] Typed exception hierarchy
- [x] Structured logging with trace_id
- [x] Input validation (Jakarta Bean Validation, Pydantic)
- [x] Immutable data structures
- [x] Atomic writes to storage
- [x] Subprocess timeout enforcement
- [x] Error correlation across languages
- [x] Defensive error handling (no silent failures)

### 🔄 Production Hardening (Future Work)
- [ ] Prometheus metrics export
- [ ] Async job processing (Kafka/RabbitMQ)
- [ ] Distributed feature store (S3/HDFS)
- [ ] Circuit breaker for Python analytics
- [ ] Feature cache (Redis) for high-frequency reads
- [ ] Retry logic with exponential backoff
- [ ] Database persistence (PostgreSQL/Cassandra)
- [ ] Container orchestration (Kubernetes)

---

## Interview Talking Points

### "Why three languages instead of one?"

> "Language separation enforces clear ownership boundaries. C++ excels at low-level system metrics with RAII for resource safety. Java provides production-ready ingestion with Spring Boot's ecosystem. Python offers pandas/scipy for statistical computation. The subprocess boundary prevents Python crashes from taking down the ingestion service. Each language does what it's best at, and trace_id propagation maintains debuggability across boundaries."

### "How do you handle Python subprocess failures?"

> "We have defensive subprocess management in `AnalyticsService.java`. We enforce a 300-second timeout and capture both stdout and stderr. If Python exits non-zero, we throw `AnalyticsExecutionException` with the exit code, stderr output, and execution time. This propagates through `GlobalExceptionHandler` with full trace_id correlation. The client gets a 500 response with the trace_id to check logs. We never assume success or silently ignore failures."

### "What if analytics are slow?"

> "We have explicit timeout enforcement (configurable, defaults to 300s). If Python exceeds the timeout, Java forcibly kills the process and throws `AnalyticsExecutionException`. For production, we'd implement async job processing: POST returns 202 Accepted with a job_id, clients poll GET /jobs/{id} for status. This prevents blocking the API thread pool. We'd also add Prometheus metrics to track p95/p99 execution times and alert on regressions."

### "How do you ensure feature data consistency?"

> "Python uses atomic writes: temp file + rename. Java has read-only access and never modifies feature files. Python's Pydantic models are frozen (immutable), and every `FeatureOutput` includes `version` and `source_record_ids` for full lineage. If Java reads during a Python write, filesystem rename semantics ensure it sees either the complete old file or the complete new file - never partial data. We also store invalid records separately so we never silently drop data."

---

## License

MIT License - See LICENSE file for details

---

## Summary

**The Apple System Telemetry Platform demonstrates**:
- ✅ Multi-language integration (C++, Java, Python)
- ✅ Defensive programming at every boundary
- ✅ Typed exception hierarchies (no generic errors)
- ✅ Full observability with trace_id correlation
- ✅ Explainable statistical methods (no black boxes)
- ✅ Production-ready error handling
- ✅ Immutable data with atomic writes
- ✅ Clear separation of concerns

**Built for technical interviews showcasing Apple-level engineering standards.** 🎯

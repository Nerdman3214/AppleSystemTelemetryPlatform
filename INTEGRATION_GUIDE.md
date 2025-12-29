# Apple System Telemetry Platform - Complete Integration Guide

## Phase 3 Complete: Java ↔ Python Analytics Integration

All tasks complete! The system now has end-to-end integration from C++ collection → Java ingestion → Python analytics → Java API exposure.

---

## Architecture Overview

```
┌─────────────┐      ┌──────────────────┐      ┌─────────────────┐
│  C++ Probe  │─────▶│  Java Service    │─────▶│ Python Analytics│
│             │ JSON │                  │Trigger│                 │
│ - System    │      │ - Validation     │      │ - Features      │
│   metrics   │      │ - Persistence    │      │ - Anomalies     │
│ - RAII      │      │ - REST API       │      │ - Statistics    │
└─────────────┘      └──────────────────┘      └─────────────────┘
                              │                          │
                              │ Read Features            │ Write Features
                              ▼                          ▼
                     ┌──────────────────────────────────────┐
                     │   Feature Store (Filesystem)         │
                     │   python/data/features/YYYY-MM-DD/   │
                     └──────────────────────────────────────┘
```

---

## New Components (Phase 3 - Java Integration)

### 1. Exception Classes

#### AnalyticsExecutionException
**Purpose**: Thrown when Python subprocess fails  
**File**: [telemetry-service/src/main/java/com/apple/telemetry/exception/AnalyticsExecutionException.java](telemetry-service/src/main/java/com/apple/telemetry/exception/AnalyticsExecutionException.java)

**Defensive Fields**:
- `exitCode` - Python process exit code
- `stderr` - Captured error output
- `executionTimeMs` - How long it ran before failing
- `traceId` - Correlation ID

**Usage**:
```java
throw new AnalyticsExecutionException(
    "Analytics job failed with non-zero exit code",
    exitCode,
    stderr.toString(),
    executionTimeMs,
    traceId
);
```

#### FeatureNotFoundException
**Purpose**: Thrown when requested features don't exist  
**File**: [telemetry-service/src/main/java/com/apple/telemetry/exception/FeatureNotFoundException.java](telemetry-service/src/main/java/com/apple/telemetry/exception/FeatureNotFoundException.java)

**Defensive Fields**:
- `requestedPath` - Filesystem path that was checked
- `requestedDate` - Date requested (YYYY-MM-DD)
- `traceId` - Correlation ID

---

### 2. DTO Models (Java ↔ Python Interop)

#### WindowedFeaturesDTO
**Purpose**: Maps to Python's `WindowedFeatures` Pydantic model  
**File**: [telemetry-service/src/main/java/com/apple/telemetry/dto/WindowedFeaturesDTO.java](telemetry-service/src/main/java/com/apple/telemetry/dto/WindowedFeaturesDTO.java)

**Fields** (all nullable - defensive):
- **Latency**: `latency_mean`, `latency_p95`, `latency_p99`
- **Memory**: `memory_mean_mb`, `memory_max_mb`, `memory_growth_slope_mb_per_min`
- **CPU**: `cpu_mean_percent`, `cpu_volatility`
- **Battery**: `battery_drain_rate_percent_per_hour`
- **Crashes**: `crash_count`, `crash_rate`

#### AnomalyDetectionDTO
**Purpose**: Maps to Python's `AnomalyDetection` Pydantic model  
**File**: [telemetry-service/src/main/java/com/apple/telemetry/dto/AnomalyDetectionDTO.java](telemetry-service/src/main/java/com/apple/telemetry/dto/AnomalyDetectionDTO.java)

**Fields**:
- `latency_spike_detected` + `latency_z_score`
- `memory_leak_detected` + `memory_growth_slope_mb_per_min`
- `cpu_anomaly_detected` + `cpu_z_score`
- `battery_regression_detected` + `battery_drain_increase_percent`

#### FeatureOutputDTO
**Purpose**: Complete feature output with lineage  
**File**: [telemetry-service/src/main/java/com/apple/telemetry/dto/FeatureOutputDTO.java](telemetry-service/src/main/java/com/apple/telemetry/dto/FeatureOutputDTO.java)

**Structure**:
```json
{
  "features": { /* WindowedFeaturesDTO */ },
  "anomalies": { /* AnomalyDetectionDTO */ },
  "version": "1.0.0",
  "source_record_ids": ["uuid1", "uuid2", ...],
  "feature_extraction_timestamp": "2025-12-28T10:30:00Z"
}
```

**Defensive**: Immutable, includes full lineage back to source telemetry records.

---

### 3. AnalyticsService (Core Integration Layer)

**File**: [telemetry-service/src/main/java/com/apple/telemetry/service/AnalyticsService.java](telemetry-service/src/main/java/com/apple/telemetry/service/AnalyticsService.java)

**Principle**: Java does NOT compute features. Java ONLY triggers and reads.

#### Key Methods

##### `triggerAnalyticsJob(String traceId)`
**Defensive Implementation**:
1. **Subprocess Execution**: Runs Python script as subprocess
2. **Trace ID Propagation**: Sets `TRACE_ID` environment variable
3. **Stream Capture**: Reads stdout/stderr separately
4. **Timeout Enforcement**: Kills process after 300s (configurable)
5. **Exit Code Validation**: Non-zero = failure (no silent failures)
6. **Error Context**: Captures stderr for debugging

**Code**:
```java
ProcessBuilder processBuilder = new ProcessBuilder(
    pythonExecutable,
    pythonScriptPath,
    "--input", telemetryInputPath,
    "--output", featureStorePath
);
processBuilder.environment().put("TRACE_ID", traceId);
```

##### `getFeaturesByDate(String date, String traceId)`
**Read-Only Access**:
- Reads from `python/data/features/YYYY-MM-DD/`
- Deserializes JSON → `FeatureOutputDTO`
- **Never modifies** feature files
- Throws `FeatureNotFoundException` if missing

**Defensive**:
- Validates date format (ISO_LOCAL_DATE)
- Continues on partial parse failures
- Logs each file loaded

##### `getLatestFeatureDate(String traceId)`
**Helper**:
- Scans feature store directory
- Returns most recent date (lexicographic max)
- Used when no date specified in API request

---

### 4. REST API Endpoints

**File**: [telemetry-service/src/main/java/com/apple/telemetry/controller/TelemetryController.java](telemetry-service/src/main/java/com/apple/telemetry/controller/TelemetryController.java)

#### POST /api/v1/analytics/trigger
**Purpose**: Trigger Python analytics job

**Request**: No body required

**Response**:
```json
{
  "trace_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "SUCCESS",
  "message": "Analytics job completed successfully",
  "execution_time_ms": 1234
}
```

**Error Cases**:
- `500` - Python process failed (check logs with trace_id)
- `500` - Process timeout (> 300s)

**Example**:
```bash
curl -X POST http://localhost:8080/api/v1/analytics/trigger
```

---

#### GET /api/v1/analytics/features?date=YYYY-MM-DD
**Purpose**: Retrieve computed features for a date

**Query Params**:
- `date` (optional) - If omitted, returns latest available date

**Response**:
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
      "memory_growth_slope_mb_per_min": 1.5
    },
    "version": "1.0.0",
    "source_record_ids": ["uuid1", "uuid2", ...],
    "feature_extraction_timestamp": "2025-12-28T10:30:00Z"
  }
]
```

**Error Cases**:
- `404` - No features exist for requested date
- `404` - No features available at all (empty feature store)

**Examples**:
```bash
# Get latest features
curl http://localhost:8080/api/v1/analytics/features

# Get specific date
curl http://localhost:8080/api/v1/analytics/features?date=2025-12-28
```

---

### 5. Configuration

**File**: [telemetry-service/src/main/resources/application.yml](telemetry-service/src/main/resources/application.yml)

**New Section**:
```yaml
analytics:
  python:
    executable: python3
    script:
      path: python/demo_analytics.py
  input:
    path: data/telemetry
  feature:
    store:
      path: python/data/features
  execution:
    timeout:
      seconds: 300
```

**Defensive Configuration**:
- Timeout prevents hanging processes
- Paths externalized for different environments
- Python executable configurable (supports venv)

---

## End-to-End Workflow

### 1. Collect Telemetry (C++)
```bash
cd cpp-probe/build
./telemetry_probe > sample.json
```

### 2. Ingest Telemetry (Java)
```bash
curl -X POST http://localhost:8080/api/v1/telemetry \
  -H "Content-Type: application/json" \
  -d @sample.json
```

**What happens**:
- Validation with typed exceptions
- Persistence to `data/telemetry/telemetry.jsonl`
- Returns trace_id for correlation

### 3. Trigger Analytics (Java → Python)
```bash
curl -X POST http://localhost:8080/api/v1/analytics/trigger
```

**What happens**:
1. Java spawns Python subprocess
2. Passes `TRACE_ID` via environment
3. Python reads from `data/telemetry/`
4. Python validates with Pydantic
5. Python computes features (windowed aggregates)
6. Python detects anomalies (z-score, thresholds)
7. Python writes to `python/data/features/YYYY-MM-DD/`
8. Java captures exit code + stderr
9. Returns job metadata

### 4. Query Features (Java reads Python output)
```bash
curl http://localhost:8080/api/v1/analytics/features?date=2025-12-28
```

**What happens**:
1. Java reads from `python/data/features/2025-12-28/`
2. Deserializes JSON → DTOs
3. Returns complete feature outputs with lineage
4. **Never modifies** feature files (read-only)

---

## Defensive Guarantees

### Java → Python Communication

✅ **Explicit Process Control**
- Timeout enforcement (300s default)
- Exit code validation (non-zero = failure)
- stderr capture for debugging

✅ **Trace ID Propagation**
- Java generates trace_id
- Passes via environment variable
- Python logs with same trace_id
- Full correlation across languages

✅ **No Silent Failures**
- Subprocess failures throw `AnalyticsExecutionException`
- Missing features throw `FeatureNotFoundException`
- All exceptions handled by `GlobalExceptionHandler`

### Python → Java Communication

✅ **Read-Only Access**
- Java NEVER writes to feature store
- Java NEVER modifies Python outputs
- Clear ownership boundary

✅ **Immutable Features**
- Python writes frozen Pydantic models
- JSON includes `version` and `source_record_ids`
- Full lineage for reproducibility

✅ **Atomic Writes**
- Python uses temp file + rename
- Java never sees partial writes
- Filesystem-level consistency

---

## Interview Talking Points

### "How does the Java service integrate with Python?"

**Answer**:
> "Java triggers Python as a subprocess with explicit timeout and error handling. We propagate trace_id via environment variables for correlation. Java captures stdout/stderr and validates exit codes - non-zero means failure, we never assume success. For feature reading, Java has read-only access to Python's feature store. This maintains clear ownership: Python owns computation, Java owns API and orchestration."

### "What if Python crashes?"

**Answer**:
> "We have defensive subprocess management. Java enforces a 300-second timeout and captures stderr. If Python exits non-zero, we throw `AnalyticsExecutionException` with exit code, stderr, and execution time. This propagates through `GlobalExceptionHandler` with full trace_id correlation. The client gets a 500 with the trace_id to check logs. We never silently ignore subprocess failures."

### "How do you ensure feature data consistency?"

**Answer**:
> "Python uses atomic writes: temp file + rename. Java never modifies feature files - strictly read-only. Python's Pydantic models are frozen (immutable), and every feature output includes `version` and `source_record_ids` for full lineage. If Java tries to read during a write, it either sees the old complete file or the new complete file - never partial data due to filesystem rename semantics."

### "Why separate Java and Python instead of Python-only?"

**Answer**:
> "Language separation enforces clear boundaries. Java handles high-throughput ingestion with Spring Boot's production-ready features (health checks, metrics, structured logging). Python excels at statistical computation with pandas/scipy. The subprocess boundary prevents Python crashes from taking down the ingestion service. Each language does what it's best at, and we maintain debuggability with trace_id propagation across the boundary."

---

## Testing the Integration

### Prerequisites
```bash
# Build C++ probe
cd cpp-probe
mkdir -p build && cd build
cmake ..
make

# Install Python dependencies
cd ../../python
pip install -r requirements.txt

# Build Java service
cd ../telemetry-service
mvn clean package
```

### Start the Service
```bash
java -jar target/telemetry-service-0.0.1-SNAPSHOT.jar
```

### Generate & Ingest Telemetry
```bash
# Generate sample data
cd cpp-probe/build
./telemetry_probe > /tmp/telemetry.json

# Ingest
curl -X POST http://localhost:8080/api/v1/telemetry \
  -H "Content-Type: application/json" \
  -d @/tmp/telemetry.json
```

### Trigger Analytics
```bash
curl -X POST http://localhost:8080/api/v1/analytics/trigger
```

**Expected Response**:
```json
{
  "trace_id": "...",
  "status": "SUCCESS",
  "execution_time_ms": 1500
}
```

### Query Features
```bash
# Get latest
curl http://localhost:8080/api/v1/analytics/features | jq .

# Get specific date
curl "http://localhost:8080/api/v1/analytics/features?date=$(date +%Y-%m-%d)" | jq .
```

**Expected Response**: Array of `FeatureOutputDTO` with features, anomalies, and lineage.

---

## File Summary

### New Java Files (Phase 3 Integration)
1. `AnalyticsExecutionException.java` - Subprocess failure handling
2. `FeatureNotFoundException.java` - Missing feature handling
3. `WindowedFeaturesDTO.java` - Feature aggregates (Java ↔ Python)
4. `AnomalyDetectionDTO.java` - Anomaly flags (Java ↔ Python)
5. `FeatureOutputDTO.java` - Complete output with lineage
6. `AnalyticsJobResponse.java` - Job trigger response
7. `AnalyticsService.java` - Subprocess management + feature reading
8. `TelemetryController.java` - Updated with analytics endpoints
9. `GlobalExceptionHandler.java` - Added handlers for new exceptions
10. `application.yml` - Analytics configuration

### Existing Python Files (Phase 3 Core)
- `python/analytics/models.py` - Pydantic models
- `python/analytics/feature_extraction.py` - Statistical features
- `python/analytics/anomaly_detection.py` - Z-score, thresholds
- `python/analytics/feature_store.py` - Atomic writes
- `python/analytics/engine.py` - Orchestrator
- `python/demo_analytics.py` - Demo script (callable from Java)

---

## What's Different from Generic Microservices?

### ❌ What We DON'T Do
- Generic `ResponseStatusException` errors
- Silent subprocess failures
- Unstructured error responses
- Direct Python imports in Java (no JNI/Jython)
- Blocking without timeouts
- Partial writes to feature store

### ✅ What We DO
- Typed exception hierarchy for every failure mode
- Explicit subprocess management with timeout + stderr capture
- Trace ID propagation across language boundaries
- Read-only access patterns (Java never modifies Python outputs)
- Immutable feature outputs with full lineage
- Atomic writes (temp + rename)
- Defensive validation at every boundary

---

## Next Steps (Production Hardening)

### Observability
- [ ] Add Prometheus metrics for analytics job duration
- [ ] Track feature store size growth
- [ ] Monitor subprocess failure rates
- [ ] Alert on timeout occurrences

### Scalability
- [ ] Async job triggering (return 202 Accepted, poll for status)
- [ ] Message queue integration (Kafka/RabbitMQ)
- [ ] Parallel Python workers for batch processing
- [ ] Distributed feature store (S3, HDFS)

### Reliability
- [ ] Retry logic for transient subprocess failures
- [ ] Circuit breaker for Python analytics
- [ ] Feature cache (Redis) for high-frequency reads
- [ ] Graceful degradation (serve stale features if Python unavailable)

---

## Summary

**All Phase 3 tasks complete!**

✅ Python analytics engine (feature extraction, anomaly detection)  
✅ Java integration layer (subprocess management, read-only access)  
✅ REST API endpoints (trigger jobs, query features)  
✅ Defensive guarantees (timeouts, trace_id, typed exceptions, immutability)  

**The Apple System Telemetry Platform now demonstrates**:
- Multi-language separation (C++ → Java → Python)
- Defensive programming at every boundary
- Explainable statistical methods (no black boxes)
- Full observability with trace_id correlation
- Production-ready error handling

**Ready for technical interviews!** 🎯

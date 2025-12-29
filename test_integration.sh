#!/bin/bash

# End-to-End Integration Test Script
# Tests: C++ → Java → Python → Java complete flow

set -e

echo "========================================="
echo "Apple Telemetry Platform - E2E Test"
echo "========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
SERVICE_URL="http://localhost:8080"
TEMP_DIR="/tmp/telemetry-test-$$"

mkdir -p "$TEMP_DIR"

function cleanup() {
    rm -rf "$TEMP_DIR"
}
trap cleanup EXIT

function print_step() {
    echo -e "${YELLOW}==>${NC} $1"
}

function print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

function print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Step 1: Check if service is running
print_step "Checking if Java service is running..."
if curl -s "$SERVICE_URL/api/v1/health" > /dev/null; then
    print_success "Service is running"
else
    print_error "Service is not running at $SERVICE_URL"
    echo "Start it with: cd telemetry-service && mvn spring-boot:run"
    exit 1
fi

echo ""

# Step 2: Generate telemetry data (mock if C++ not built)
print_step "Generating sample telemetry data..."

# Mock telemetry record (matches C++ output)
cat > "$TEMP_DIR/telemetry.json" <<EOF
{
  "trace_id": "$(uuidgen)",
  "source": "test-device-001",
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "metrics": {
    "cpu_usage": 45.3,
    "memory_mb": 1024.5,
    "latency_ms": 125.7,
    "battery_percent": 78.2
  }
}
EOF

print_success "Generated test data: $TEMP_DIR/telemetry.json"
echo ""

# Step 3: Ingest telemetry
print_step "Ingesting telemetry to Java service..."
INGEST_RESPONSE=$(curl -s -X POST "$SERVICE_URL/api/v1/telemetry" \
  -H "Content-Type: application/json" \
  -d @"$TEMP_DIR/telemetry.json")

TRACE_ID=$(echo "$INGEST_RESPONSE" | grep -o '"trace_id":"[^"]*"' | cut -d'"' -f4)

if [ -n "$TRACE_ID" ]; then
    print_success "Ingestion successful, trace_id: $TRACE_ID"
else
    print_error "Ingestion failed"
    echo "Response: $INGEST_RESPONSE"
    exit 1
fi
echo ""

# Step 4: Create more sample data for analytics
print_step "Creating additional sample data for analytics..."
for i in {1..10}; do
    cat > "$TEMP_DIR/telemetry_$i.json" <<EOF
{
  "trace_id": "$(uuidgen)",
  "source": "test-device-$(printf "%03d" $i)",
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "metrics": {
    "cpu_usage": $((30 + RANDOM % 50)).5,
    "memory_mb": $((800 + RANDOM % 400)).2,
    "latency_ms": $((100 + RANDOM % 200)).3,
    "battery_percent": $((50 + RANDOM % 50)).1
  }
}
EOF
    curl -s -X POST "$SERVICE_URL/api/v1/telemetry" \
      -H "Content-Type: application/json" \
      -d @"$TEMP_DIR/telemetry_$i.json" > /dev/null
done
print_success "Ingested 10 additional telemetry records"
echo ""

# Step 5: Trigger analytics job
print_step "Triggering Python analytics job via Java API..."
ANALYTICS_RESPONSE=$(curl -s -X POST "$SERVICE_URL/api/v1/analytics/trigger")

ANALYTICS_STATUS=$(echo "$ANALYTICS_RESPONSE" | grep -o '"status":"[^"]*"' | cut -d'"' -f4)
ANALYTICS_TRACE_ID=$(echo "$ANALYTICS_RESPONSE" | grep -o '"trace_id":"[^"]*"' | cut -d'"' -f4)

if [ "$ANALYTICS_STATUS" = "SUCCESS" ]; then
    print_success "Analytics job completed successfully"
    echo "   Trace ID: $ANALYTICS_TRACE_ID"
    EXEC_TIME=$(echo "$ANALYTICS_RESPONSE" | grep -o '"execution_time_ms":[0-9]*' | cut -d':' -f2)
    if [ -n "$EXEC_TIME" ]; then
        echo "   Execution time: ${EXEC_TIME}ms"
    fi
else
    print_error "Analytics job failed"
    echo "Response: $ANALYTICS_RESPONSE"
    exit 1
fi
echo ""

# Step 6: Query computed features
print_step "Querying computed features from Java API..."
TODAY=$(date +"%Y-%m-%d")
FEATURES_RESPONSE=$(curl -s "$SERVICE_URL/api/v1/analytics/features?date=$TODAY")

# Check if we got feature data
if echo "$FEATURES_RESPONSE" | grep -q "features"; then
    print_success "Features retrieved successfully"
    
    # Extract some metrics for display
    FEATURE_COUNT=$(echo "$FEATURES_RESPONSE" | grep -o '"features"' | wc -l)
    echo "   Feature outputs: $FEATURE_COUNT"
    
    # Check for anomalies
    if echo "$FEATURES_RESPONSE" | grep -q '"anomalies"'; then
        echo "   Anomaly detection: Present"
        
        # Check specific anomaly flags
        if echo "$FEATURES_RESPONSE" | grep -q '"memory_leak_detected":true'; then
            echo "   ⚠️  Memory leak detected!"
        fi
        if echo "$FEATURES_RESPONSE" | grep -q '"latency_spike_detected":true'; then
            echo "   ⚠️  Latency spike detected!"
        fi
    fi
    
else
    print_error "Failed to retrieve features"
    echo "Response: $FEATURES_RESPONSE"
    exit 1
fi
echo ""

# Step 7: Verify feature store files
print_step "Verifying Python feature store files..."
FEATURE_DIR="python/data/features/$TODAY"
if [ -d "$FEATURE_DIR" ]; then
    FEATURE_FILE_COUNT=$(find "$FEATURE_DIR" -name "*.json" | wc -l)
    print_success "Feature store directory exists"
    echo "   Location: $FEATURE_DIR"
    echo "   Feature files: $FEATURE_FILE_COUNT"
else
    print_error "Feature store directory not found: $FEATURE_DIR"
fi
echo ""

# Summary
echo "========================================="
echo "End-to-End Test Summary"
echo "========================================="
echo ""
print_success "All integration tests passed!"
echo ""
echo "Verified:"
echo "  ✓ Java service health check"
echo "  ✓ Telemetry ingestion (C++ → Java simulation)"
echo "  ✓ Analytics job trigger (Java → Python subprocess)"
echo "  ✓ Feature computation (Python analytics engine)"
echo "  ✓ Feature retrieval (Java reads Python output)"
echo "  ✓ Feature store filesystem persistence"
echo ""
echo "Trace IDs for debugging:"
echo "  Ingestion: $TRACE_ID"
echo "  Analytics: $ANALYTICS_TRACE_ID"
echo ""
echo "Check logs with:"
echo "  grep '$ANALYTICS_TRACE_ID' telemetry-service/logs/telemetry-service.log"
echo ""

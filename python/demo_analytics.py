#!/usr/bin/env python3
"""
Analytics Demo - Phase 3

Demonstrates:
- Pydantic validation
- Feature extraction
- Statistical anomaly detection
- Feature store with immutability
- Defensive error handling
"""

import json
from datetime import datetime, timedelta
from uuid import uuid4

# Mock data for demonstration
def generate_mock_telemetry(count: int = 100, with_anomalies: bool = False):
    """Generate mock telemetry data for testing"""
    import random
    
    records = []
    base_time = datetime.utcnow() - timedelta(minutes=5)
    
    for i in range(count):
        timestamp = base_time + timedelta(seconds=i * 3)
        
        # Normal behavior
        cpu = random.uniform(20.0, 60.0)
        memory = random.uniform(1000.0, 2000.0)
        latency = random.uniform(10.0, 50.0)
        battery = random.uniform(0.3, 1.2)
        
        # Inject anomalies if requested
        if with_anomalies and i > count * 0.7:
            # Last 30% of data has anomalies
            if i % 10 == 0:
                latency *= 5  # Latency spike
            if i % 7 == 0:
                cpu = 98.0  # CPU overload
            memory += i * 0.5  # Memory leak
        
        record = {
            "trace_id": str(uuid4()),
            "timestamp": timestamp.isoformat() + "Z",
            "source": "CPP_PROBE",
            "cpu_usage": cpu,
            "memory_mb": memory,
            "latency_ms": latency,
            "battery_delta": battery,
            "status": "OK"
        }
        
        records.append(record)
    
    return records


def main():
    """Run analytics demo"""
    from analytics import AnalyticsEngine
    from analytics.logger import get_logger
    
    logger = get_logger(__name__)
    
    print("=" * 60)
    print("Apple Telemetry Analytics Engine - Phase 3 Demo")
    print("=" * 60)
    print()
    
    # Initialize analytics engine
    print("📊 Initializing analytics engine...")
    engine = AnalyticsEngine(
        feature_store_path="./demo_data/features",
        invalid_store_path="./demo_data/invalid",
        window_size_sec=300  # 5 minutes
    )
    print("✓ Analytics engine initialized\n")
    
    # Generate baseline data (normal behavior)
    print("📈 Generating baseline telemetry (normal behavior)...")
    baseline_data = generate_mock_telemetry(count=50, with_anomalies=False)
    print(f"✓ Generated {len(baseline_data)} baseline records\n")
    
    # Process baseline
    print("⚙️  Processing baseline data...")
    baseline_trace_id = str(uuid4())
    baseline_features = engine.process_telemetry_batch(
        baseline_data,
        trace_id=baseline_trace_id
    )
    
    if baseline_features:
        print("✓ Baseline features computed")
        print(f"   - Window: {baseline_features.features.window_duration_sec}s")
        print(f"   - Avg CPU: {baseline_features.features.avg_cpu:.1f}%")
        print(f"   - P95 Latency: {baseline_features.features.p95_latency:.1f}ms")
        print(f"   - Memory Growth: {baseline_features.features.memory_growth:.2f} MB")
        print()
    else:
        print("✗ Failed to compute baseline features\n")
        return
    
    # Generate current data (with anomalies)
    print("🚨 Generating current telemetry (with anomalies)...")
    current_data = generate_mock_telemetry(count=100, with_anomalies=True)
    print(f"✓ Generated {len(current_data)} records with injected anomalies\n")
    
    # Process current data with anomaly detection
    print("⚙️  Processing current data with anomaly detection...")
    current_trace_id = str(uuid4())
    current_features = engine.process_telemetry_batch(
        current_data,
        trace_id=current_trace_id,
        baseline_features=baseline_features
    )
    
    if current_features:
        print("✓ Current features computed")
        print(f"   - Window: {current_features.features.window_duration_sec}s")
        print(f"   - Avg CPU: {current_features.features.avg_cpu:.1f}%")
        print(f"   - P95 Latency: {current_features.features.p95_latency:.1f}ms")
        print(f"   - Memory Growth: {current_features.features.memory_growth:.2f} MB")
        print()
        
        # Display anomaly detection results
        print("🔍 Anomaly Detection Results:")
        print("-" * 40)
        anomalies = current_features.anomalies
        
        if anomalies.any_anomaly:
            print("⚠️  ANOMALIES DETECTED:")
            if anomalies.latency_spike:
                print(f"   • Latency Spike (z-score: {anomalies.latency_spike_zscore:.2f})")
            if anomalies.cpu_overload:
                print("   • CPU Overload (>95%)")
            if anomalies.cpu_volatility_high:
                print("   • High CPU Volatility")
            if anomalies.memory_leak_detected:
                print(f"   • Memory Leak (slope: {anomalies.memory_leak_slope:.2f} MB)")
            if anomalies.battery_regression:
                print(f"   • Battery Regression (+{anomalies.battery_regression_pct:.1f}%)")
        else:
            print("✓ No anomalies detected")
        
        print()
    else:
        print("✗ Failed to compute current features\n")
        return
    
    # Display storage info
    print("💾 Feature Store:")
    print("-" * 40)
    latest_features = engine.get_latest_features(limit=5)
    print(f"✓ {len(latest_features)} feature sets stored")
    
    for i, features in enumerate(latest_features[:3], 1):
        print(f"   {i}. trace_id: {features.trace_id[:8]}...")
        print(f"      generated: {features.generated_at}")
        print(f"      anomalies: {features.anomalies.any_anomaly}")
    
    print()
    print("=" * 60)
    print("Demo Complete - All defensive guarantees maintained:")
    print("  ✓ Pydantic validation on all inputs")
    print("  ✓ Statistical methods (explainable, no black boxes)")
    print("  ✓ Immutable feature outputs")
    print("  ✓ Full traceability to source telemetry")
    print("  ✓ Invalid data stored with error context")
    print("  ✓ Structured logging with trace_id")
    print("=" * 60)


if __name__ == "__main__":
    main()

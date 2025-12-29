"""
Telemetry Data Models with Defensive Validation

Philosophy:
"Data is untrusted until validated. Every field has explicit constraints."

All models use Pydantic v2 for:
- Schema validation
- Type safety
- Explicit error messages
- No silent failures
"""

from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, field_validator, ConfigDict
from uuid import UUID


class TelemetrySource(str, Enum):
    """Source of telemetry data"""
    CPP_PROBE = "CPP_PROBE"
    JAVA_SERVICE = "JAVA_SERVICE"
    PYTHON_ANALYTICS = "PYTHON_ANALYTICS"
    EXTERNAL_SIMULATOR = "EXTERNAL_SIMULATOR"


class HealthStatus(str, Enum):
    """System health status"""
    OK = "OK"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class TelemetryRecord(BaseModel):
    """
    Core telemetry record with defensive validation
    
    Validation Rules (enforced):
    - trace_id: Must be valid UUID
    - timestamp: ISO-8601 format, not in future
    - cpu_usage: [0.0, 100.0]
    - memory_mb: >= 0.0
    - latency_ms: >= 0.0
    - battery_delta: [-10000.0, 10000.0]
    """
    
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        frozen=False  # Allow mutation for analysis
    )
    
    trace_id: str = Field(
        ...,
        description="UUID v4 for request tracing"
    )
    
    timestamp: datetime = Field(
        ...,
        description="When metric was collected (ISO-8601)"
    )
    
    source: TelemetrySource = Field(
        ...,
        description="Component that generated metric"
    )
    
    cpu_usage: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="CPU utilization percentage [0.0, 100.0]"
    )
    
    memory_mb: float = Field(
        ...,
        ge=0.0,
        description="Memory consumption in megabytes (non-negative)"
    )
    
    latency_ms: float = Field(
        ...,
        ge=0.0,
        description="Operation latency in milliseconds (non-negative)"
    )
    
    battery_delta: float = Field(
        ...,
        ge=-10000.0,
        le=10000.0,
        description="Battery drain in mAh (negative = charging)"
    )
    
    status: HealthStatus = Field(
        ...,
        description="Health status at measurement time"
    )
    
    error_code: Optional[str] = Field(
        None,
        description="Error code if status != OK"
    )
    
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional context (extensibility)"
    )
    
    @field_validator('trace_id')
    @classmethod
    def validate_trace_id(cls, v: str) -> str:
        """Validate trace_id is a valid UUID"""
        try:
            UUID(v, version=4)
        except ValueError:
            raise ValueError(f"trace_id must be a valid UUID v4, got: {v}")
        return v
    
    @field_validator('timestamp')
    @classmethod
    def validate_timestamp(cls, v: datetime) -> datetime:
        """Validate timestamp is not in the future"""
        now = datetime.utcnow()
        if v > now:
            raise ValueError(f"timestamp cannot be in the future: {v} > {now}")
        return v


class WindowedFeatures(BaseModel):
    """
    Time-window aggregated features
    
    These are deterministic computations over time windows.
    Every feature is traceable to source telemetry.
    """
    
    model_config = ConfigDict(frozen=True)  # Immutable
    
    window_start: datetime = Field(..., description="Window start (inclusive)")
    window_end: datetime = Field(..., description="Window end (exclusive)")
    window_duration_sec: int = Field(..., ge=0, description="Window size in seconds")
    record_count: int = Field(..., ge=0, description="Number of records in window")
    
    # CPU features
    avg_cpu: Optional[float] = Field(None, ge=0.0, le=100.0)
    min_cpu: Optional[float] = Field(None, ge=0.0, le=100.0)
    max_cpu: Optional[float] = Field(None, ge=0.0, le=100.0)
    std_cpu: Optional[float] = Field(None, ge=0.0)  # Volatility
    
    # Latency features
    avg_latency: Optional[float] = Field(None, ge=0.0)
    p50_latency: Optional[float] = Field(None, ge=0.0)
    p95_latency: Optional[float] = Field(None, ge=0.0)
    p99_latency: Optional[float] = Field(None, ge=0.0)
    latency_jitter: Optional[float] = Field(None, ge=0.0)  # Std dev
    
    # Memory features
    avg_memory: Optional[float] = Field(None, ge=0.0)
    max_memory: Optional[float] = Field(None, ge=0.0)
    memory_growth: Optional[float] = Field(None)  # Can be negative
    
    # Battery features
    avg_battery_delta: Optional[float] = Field(None)
    battery_drain_rate: Optional[float] = Field(None)  # Per second
    
    # Error rate
    error_rate: Optional[float] = Field(None, ge=0.0, le=1.0)
    warning_rate: Optional[float] = Field(None, ge=0.0, le=1.0)


class AnomalyDetection(BaseModel):
    """
    Statistical anomaly detection results
    
    Methods: z-score, EWMA, percentile thresholds
    All methods are explainable (no black boxes)
    """
    
    model_config = ConfigDict(frozen=True)  # Immutable
    
    # Latency anomalies
    latency_spike: bool = Field(..., description="Latency >3σ above baseline")
    latency_spike_zscore: Optional[float] = Field(None, description="Z-score if anomalous")
    
    # CPU anomalies
    cpu_overload: bool = Field(..., description="CPU >95% for sustained period")
    cpu_volatility_high: bool = Field(..., description="CPU variance >threshold")
    
    # Memory anomalies
    memory_leak_detected: bool = Field(..., description="Monotonic memory growth")
    memory_leak_slope: Optional[float] = Field(None, description="MB/sec growth rate")
    
    # Battery anomalies
    battery_regression: bool = Field(..., description="Battery drain significantly increased")
    battery_regression_pct: Optional[float] = Field(None, description="% increase vs baseline")
    
    # Overall health
    any_anomaly: bool = Field(..., description="True if any anomaly detected")


class FeatureOutput(BaseModel):
    """
    Complete feature extraction output
    
    Immutable, versioned, fully traceable to source telemetry
    """
    
    model_config = ConfigDict(frozen=True)  # Immutable once created
    
    trace_id: str = Field(..., description="Correlation ID")
    generated_at: datetime = Field(..., description="When features were computed")
    version: str = Field(default="1.0.0", description="Feature schema version")
    
    features: WindowedFeatures = Field(..., description="Aggregated features")
    anomalies: AnomalyDetection = Field(..., description="Anomaly detection results")
    
    source_record_ids: list[str] = Field(
        ...,
        description="Trace IDs of source telemetry records"
    )


class ValidationError(BaseModel):
    """
    Structured validation error
    
    Defensive: Never silence errors, always provide context
    """
    
    trace_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    error_code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error message")
    field: Optional[str] = Field(None, description="Field that failed validation")
    value: Optional[Any] = Field(None, description="Invalid value")
    constraint: Optional[str] = Field(None, description="Constraint that was violated")

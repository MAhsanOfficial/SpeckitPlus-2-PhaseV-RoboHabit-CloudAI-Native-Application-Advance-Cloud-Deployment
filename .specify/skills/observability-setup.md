# Skill: Observability Setup

**Domain**: Monitoring & Observability
**Complexity**: Advanced
**Prerequisites**: Distributed systems, Kubernetes, Prometheus, Grafana
**Related Skills**: DaprIntegration, KafkaEventStreaming, AsyncPatterns

## Description

Observability Setup is the discipline of implementing comprehensive monitoring, logging, and tracing for distributed systems. This skill encompasses the three pillars of observability: metrics (Prometheus), logs (structured logging), and traces (OpenTelemetry), enabling deep system insights and rapid troubleshooting.

## Core Capabilities

### 1. Structured Logging

**Objective**: Implement consistent, queryable, and contextual logging across all services.

**Logging Standards**:
```python
import logging
import json
from datetime import datetime, timezone
from contextvars import ContextVar
from typing import Optional

# Context variables for request tracking
correlation_id_var: ContextVar[Optional[str]] = ContextVar('correlation_id', default=None)
user_id_var: ContextVar[Optional[str]] = ContextVar('user_id', default=None)

class StructuredLogger:
    """Structured JSON logger for distributed systems"""

    def __init__(self, service_name: str, environment: str = "production"):
        self.service_name = service_name
        self.environment = environment
        self.logger = logging.getLogger(service_name)
        self.logger.setLevel(logging.INFO)

        # JSON formatter
        handler = logging.StreamHandler()
        handler.setFormatter(self._json_formatter())
        self.logger.addHandler(handler)

    def _json_formatter(self):
        """Custom JSON formatter"""
        class JSONFormatter(logging.Formatter):
            def format(self, record):
                log_data = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "level": record.levelname,
                    "service": record.name,
                    "message": record.getMessage(),
                    "correlation_id": correlation_id_var.get(),
                    "user_id": user_id_var.get(),
                    "environment": self.environment
                }

                # Add exception info if present
                if record.exc_info:
                    log_data["exception"] = self.formatException(record.exc_info)

                # Add extra fields
                if hasattr(record, 'extra'):
                    log_data.update(record.extra)

                return json.dumps(log_data)

        return JSONFormatter()

    def info(self, message: str, **kwargs):
        """Log info message with context"""
        self.logger.info(message, extra=kwargs)

    def error(self, message: str, **kwargs):
        """Log error message with context"""
        self.logger.error(message, extra=kwargs)

    def warning(self, message: str, **kwargs):
        """Log warning message with context"""
        self.logger.warning(message, extra=kwargs)

# Usage
logger = StructuredLogger("habit-service", environment="production")

# Set context for request
correlation_id_var.set("req-123-456")
user_id_var.set("user-789")

# Log with context
logger.info("Habit completed", extra={
    "habit_id": "habit-123",
    "streak_count": 5,
    "duration_ms": 150
})

# Output:
# {
#   "timestamp": "2026-02-01T12:00:00Z",
#   "level": "INFO",
#   "service": "habit-service",
#   "message": "Habit completed",
#   "correlation_id": "req-123-456",
#   "user_id": "user-789",
#   "environment": "production",
#   "habit_id": "habit-123",
#   "streak_count": 5,
#   "duration_ms": 150
# }
```

**FastAPI Middleware for Context**:
```python
from fastapi import FastAPI, Request
import uuid

app = FastAPI()

@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """Add correlation ID and user context to all requests"""
    # Extract or generate correlation ID
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    correlation_id_var.set(correlation_id)

    # Extract user ID from JWT (if authenticated)
    user_id = request.state.user_id if hasattr(request.state, 'user_id') else None
    user_id_var.set(user_id)

    # Log request
    logger.info(f"{request.method} {request.url.path}", extra={
        "method": request.method,
        "path": request.url.path,
        "client_ip": request.client.host
    })

    # Process request
    response = await call_next(request)

    # Log response
    logger.info(f"Response {response.status_code}", extra={
        "status_code": response.status_code,
        "method": request.method,
        "path": request.url.path
    })

    # Add correlation ID to response headers
    response.headers["X-Correlation-ID"] = correlation_id

    return response
```

### 2. Prometheus Metrics

**Objective**: Expose application and business metrics for monitoring and alerting.

**Metrics Implementation**:
```python
from prometheus_client import Counter, Histogram, Gauge, generate_latest
from fastapi import FastAPI, Response
import time

app = FastAPI()

# Define metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

habit_completions_total = Counter(
    'habit_completions_total',
    'Total habit completions',
    ['user_id']
)

active_habits_gauge = Gauge(
    'active_habits_total',
    'Number of active habits',
    ['user_id']
)

streak_length_histogram = Histogram(
    'habit_streak_length',
    'Distribution of habit streak lengths',
    buckets=[1, 3, 7, 14, 30, 60, 90, 180, 365]
)

# Metrics middleware
@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    """Track HTTP metrics"""
    start_time = time.time()

    response = await call_next(request)

    duration = time.time() - start_time

    # Record metrics
    http_requests_total.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()

    http_request_duration_seconds.labels(
        method=request.method,
        endpoint=request.url.path
    ).observe(duration)

    return response

# Metrics endpoint
@app.get("/metrics")
async def metrics():
    """Expose Prometheus metrics"""
    return Response(
        content=generate_latest(),
        media_type="text/plain"
    )

# Business metrics
@app.post("/habits/{habit_id}/complete")
async def complete_habit(habit_id: str, user_id: str):
    """Complete habit and track metrics"""
    # Business logic
    await mark_habit_complete(habit_id, user_id)

    # Track business metric
    habit_completions_total.labels(user_id=user_id).inc()

    # Update streak metric
    streak = await get_current_streak(habit_id, user_id)
    streak_length_histogram.observe(streak)

    return {"status": "completed", "streak": streak}
```

**Prometheus Configuration**:
```yaml
# prometheus/prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    cluster: 'habit-tracker'
    environment: 'production'

scrape_configs:
  # Scrape application metrics
  - job_name: 'habit-service'
    kubernetes_sd_configs:
    - role: pod
      namespaces:
        names:
        - default
    relabel_configs:
    - source_labels: [__meta_kubernetes_pod_label_app]
      action: keep
      regex: habit-service
    - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
      action: keep
      regex: true
    - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
      action: replace
      target_label: __metrics_path__
      regex: (.+)
    - source_labels: [__address__, __meta_kubernetes_pod_annotation_prometheus_io_port]
      action: replace
      regex: ([^:]+)(?::\d+)?;(\d+)
      replacement: $1:$2
      target_label: __address__

  # Scrape Dapr metrics
  - job_name: 'dapr'
    kubernetes_sd_configs:
    - role: pod
    relabel_configs:
    - source_labels: [__meta_kubernetes_pod_label_app]
      action: keep
      regex: dapr-.*
    - source_labels: [__address__]
      action: replace
      regex: ([^:]+)(?::\d+)?
      replacement: $1:9090
      target_label: __address__

  # Scrape Kafka metrics
  - job_name: 'kafka'
    static_configs:
    - targets: ['kafka-exporter:9308']
```

### 3. Distributed Tracing (OpenTelemetry)

**Objective**: Trace requests across multiple services for end-to-end visibility.

**OpenTelemetry Setup**:
```python
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.resources import Resource

# Configure OpenTelemetry
resource = Resource.create({
    "service.name": "habit-service",
    "service.version": "1.0.0",
    "deployment.environment": "production"
})

trace.set_tracer_provider(TracerProvider(resource=resource))
tracer = trace.get_tracer(__name__)

# Configure OTLP exporter (sends to Dapr)
otlp_exporter = OTLPSpanExporter(
    endpoint="localhost:4317",  # Dapr sidecar
    insecure=True
)

span_processor = BatchSpanProcessor(otlp_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

# Auto-instrument FastAPI
FastAPIInstrumentor.instrument_app(app)

# Auto-instrument HTTP client
HTTPXClientInstrumentor().instrument()

# Manual tracing
@app.post("/habits/{habit_id}/complete")
async def complete_habit(habit_id: str, user_id: str):
    """Complete habit with distributed tracing"""

    # Create span for business logic
    with tracer.start_as_current_span("complete_habit") as span:
        span.set_attribute("habit.id", habit_id)
        span.set_attribute("user.id", user_id)

        # Database operation (auto-traced)
        habit = await db.fetch_one(
            "SELECT * FROM habits WHERE id = $1",
            habit_id
        )

        # Calculate streak (traced)
        with tracer.start_as_current_span("calculate_streak") as streak_span:
            streak = await calculate_streak(habit_id, user_id)
            streak_span.set_attribute("streak.count", streak)

        # Publish event (traced)
        with tracer.start_as_current_span("publish_event") as event_span:
            await dapr_client.publish_event(
                pubsub_name="kafka-pubsub",
                topic_name="habit.habit.events",
                data={
                    "eventType": "habit.completed.v1",
                    "habitId": habit_id,
                    "userId": user_id,
                    "streak": streak
                }
            )
            event_span.set_attribute("event.type", "habit.completed.v1")

        span.set_attribute("operation.status", "success")

        return {"status": "completed", "streak": streak}
```

**Dapr Tracing Configuration**:
```yaml
# dapr/config/tracing.yaml
apiVersion: dapr.io/v1alpha1
kind: Configuration
metadata:
  name: tracing
  namespace: default
spec:
  tracing:
    samplingRate: "1"  # 100% sampling (adjust for production)
    otel:
      endpointAddress: "otel-collector:4317"
      isSecure: false
      protocol: grpc
  metric:
    enabled: true
```

### 4. Grafana Dashboards

**Objective**: Visualize metrics and traces for operational insights.

**Dashboard Configuration** (JSON):
```json
{
  "dashboard": {
    "title": "Habit Tracker - Service Overview",
    "panels": [
      {
        "title": "Request Rate",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ],
        "type": "graph"
      },
      {
        "title": "Request Duration (p95)",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ],
        "type": "graph"
      },
      {
        "title": "Error Rate",
        "targets": [
          {
            "expr": "rate(http_requests_total{status=~\"5..\"}[5m])",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ],
        "type": "graph"
      },
      {
        "title": "Habit Completions",
        "targets": [
          {
            "expr": "rate(habit_completions_total[5m])",
            "legendFormat": "{{user_id}}"
          }
        ],
        "type": "graph"
      },
      {
        "title": "Kafka Consumer Lag",
        "targets": [
          {
            "expr": "kafka_consumergroup_lag",
            "legendFormat": "{{topic}} - {{consumergroup}}"
          }
        ],
        "type": "graph"
      },
      {
        "title": "Active Habits",
        "targets": [
          {
            "expr": "active_habits_total",
            "legendFormat": "{{user_id}}"
          }
        ],
        "type": "gauge"
      }
    ]
  }
}
```

**Grafana Provisioning** (Kubernetes):
```yaml
# k8s/grafana/configmap-dashboards.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: grafana-dashboards
  namespace: monitoring
data:
  habit-tracker-overview.json: |
    {
      "dashboard": {
        "title": "Habit Tracker - Service Overview",
        "panels": [...]
      }
    }

---
# k8s/grafana/configmap-datasources.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: grafana-datasources
  namespace: monitoring
data:
  datasources.yaml: |
    apiVersion: 1
    datasources:
    - name: Prometheus
      type: prometheus
      access: proxy
      url: http://prometheus:9090
      isDefault: true
    - name: Jaeger
      type: jaeger
      access: proxy
      url: http://jaeger-query:16686
```

### 5. Alerting Rules

**Objective**: Define alerts for critical system conditions.

**Prometheus Alerting Rules**:
```yaml
# prometheus/alerts/habit-tracker-alerts.yaml
groups:
- name: habit-tracker
  interval: 30s
  rules:
  # High error rate
  - alert: HighErrorRate
    expr: |
      rate(http_requests_total{status=~"5.."}[5m]) > 0.05
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "High error rate detected"
      description: "Service {{ $labels.service }} has error rate of {{ $value | humanizePercentage }}"

  # High latency
  - alert: HighLatency
    expr: |
      histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 1
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "High latency detected"
      description: "Service {{ $labels.service }} p95 latency is {{ $value }}s"

  # Kafka consumer lag
  - alert: KafkaConsumerLagHigh
    expr: kafka_consumergroup_lag > 10000
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Kafka consumer lag is high"
      description: "Consumer group {{ $labels.consumergroup }} has lag of {{ $value }} messages"

  # Service down
  - alert: ServiceDown
    expr: up{job="habit-service"} == 0
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: "Service is down"
      description: "Service {{ $labels.job }} is down"

  # High memory usage
  - alert: HighMemoryUsage
    expr: |
      (container_memory_usage_bytes{pod=~"habit-service-.*"} / container_spec_memory_limit_bytes{pod=~"habit-service-.*"}) > 0.9
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "High memory usage"
      description: "Pod {{ $labels.pod }} memory usage is {{ $value | humanizePercentage }}"

  # High CPU usage
  - alert: HighCPUUsage
    expr: |
      rate(container_cpu_usage_seconds_total{pod=~"habit-service-.*"}[5m]) > 0.8
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "High CPU usage"
      description: "Pod {{ $labels.pod }} CPU usage is {{ $value | humanizePercentage }}"
```

**AlertManager Configuration**:
```yaml
# prometheus/alertmanager.yml
global:
  resolve_timeout: 5m

route:
  group_by: ['alertname', 'cluster', 'service']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 12h
  receiver: 'slack'
  routes:
  - match:
      severity: critical
    receiver: 'pagerduty'
  - match:
      severity: warning
    receiver: 'slack'

receivers:
- name: 'slack'
  slack_configs:
  - api_url: 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL'
    channel: '#alerts'
    title: '{{ .GroupLabels.alertname }}'
    text: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'

- name: 'pagerduty'
  pagerduty_configs:
  - service_key: 'YOUR_PAGERDUTY_SERVICE_KEY'
```

### 6. Log Aggregation

**Objective**: Centralize logs for querying and analysis.

**Fluentd Configuration** (Kubernetes DaemonSet):
```yaml
# k8s/logging/fluentd-configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: fluentd-config
  namespace: kube-system
data:
  fluent.conf: |
    # Input: Kubernetes container logs
    <source>
      @type tail
      path /var/log/containers/*.log
      pos_file /var/log/fluentd-containers.log.pos
      tag kubernetes.*
      read_from_head true
      <parse>
        @type json
        time_format %Y-%m-%dT%H:%M:%S.%NZ
      </parse>
    </source>

    # Filter: Add Kubernetes metadata
    <filter kubernetes.**>
      @type kubernetes_metadata
      @id filter_kube_metadata
    </filter>

    # Filter: Parse JSON logs
    <filter kubernetes.**>
      @type parser
      key_name log
      reserve_data true
      <parse>
        @type json
      </parse>
    </filter>

    # Output: Elasticsearch
    <match kubernetes.**>
      @type elasticsearch
      host elasticsearch
      port 9200
      logstash_format true
      logstash_prefix habit-tracker
      <buffer>
        @type file
        path /var/log/fluentd-buffers/kubernetes.system.buffer
        flush_mode interval
        retry_type exponential_backoff
        flush_interval 5s
        retry_forever false
        retry_max_interval 30
        chunk_limit_size 2M
        queue_limit_length 8
        overflow_action block
      </buffer>
    </match>
```

## Validation Criteria

### Structured Logging
- [ ] All logs output as JSON
- [ ] Correlation IDs included in all logs
- [ ] User IDs included where applicable
- [ ] Log levels used appropriately (INFO, WARNING, ERROR)
- [ ] Exception stack traces captured
- [ ] No sensitive data logged (passwords, tokens)

### Prometheus Metrics
- [ ] /metrics endpoint exposed on all services
- [ ] HTTP request metrics tracked (rate, duration, errors)
- [ ] Business metrics tracked (completions, streaks, etc.)
- [ ] Metrics follow naming conventions
- [ ] Histogram buckets configured appropriately
- [ ] Metrics scraped by Prometheus

### Distributed Tracing
- [ ] OpenTelemetry configured on all services
- [ ] Traces include correlation IDs
- [ ] Spans include relevant attributes
- [ ] Database queries traced
- [ ] External API calls traced
- [ ] Traces exported to Jaeger/Zipkin

### Dashboards
- [ ] Grafana dashboards created for all services
- [ ] RED metrics visualized (Rate, Errors, Duration)
- [ ] Business metrics visualized
- [ ] Kafka consumer lag visualized
- [ ] Resource usage visualized (CPU, memory)

### Alerting
- [ ] Critical alerts defined (service down, high error rate)
- [ ] Warning alerts defined (high latency, high lag)
- [ ] Alert thresholds tuned appropriately
- [ ] AlertManager configured with receivers
- [ ] Alerts tested and validated

### Log Aggregation
- [ ] Logs centralized in Elasticsearch/Loki
- [ ] Logs queryable by correlation ID
- [ ] Logs queryable by user ID
- [ ] Log retention policy configured
- [ ] Kibana/Grafana Loki configured for visualization

## Anti-Patterns to Avoid

### ❌ Unstructured Logs
```python
# BAD: Unstructured string logs
logger.info(f"User {user_id} completed habit {habit_id}")

# GOOD: Structured JSON logs
logger.info("Habit completed", extra={
    "user_id": user_id,
    "habit_id": habit_id
})
```

### ❌ Missing Correlation IDs
```python
# BAD: No correlation ID
logger.info("Processing request")

# GOOD: Include correlation ID
correlation_id_var.set(request.headers.get("X-Correlation-ID"))
logger.info("Processing request")
```

### ❌ Too Many Metrics
```python
# BAD: Metric for every user (high cardinality)
user_requests = Counter('user_requests', 'Requests per user', ['user_id'])
user_requests.labels(user_id=user_id).inc()  # Millions of users!

# GOOD: Aggregate metrics
total_requests = Counter('total_requests', 'Total requests')
total_requests.inc()
```

### ❌ No Sampling
```python
# BAD: 100% tracing in production (expensive)
trace.set_tracer_provider(TracerProvider(
    sampler=AlwaysOnSampler()
))

# GOOD: Sample traces in production
trace.set_tracer_provider(TracerProvider(
    sampler=TraceIdRatioBased(0.1)  # 10% sampling
))
```

## References

- [Prometheus Documentation](https://prometheus.io/docs/)
- [OpenTelemetry Documentation](https://opentelemetry.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [Structured Logging Best Practices](https://www.structlog.org/)
- [The Three Pillars of Observability](https://www.oreilly.com/library/view/distributed-systems-observability/9781492033431/)

## Related Skills

- **DaprIntegration**: Dapr metrics and tracing
- **KafkaEventStreaming**: Kafka metrics and monitoring
- **AsyncPatterns**: Tracing async operations
- **HelmChartDesign**: Deploying monitoring stack via Helm

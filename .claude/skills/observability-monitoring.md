# Observability & Monitoring

## Capabilities
- Metrics collection and visualization
- Distributed tracing
- Centralized logging
- Alerting and incident response
- Service Level Objectives (SLOs)
- Performance profiling
- Health dashboards
- Cost monitoring
- Capacity planning

## Analysis
Observability provides visibility into distributed system behavior, enabling rapid issue detection, root cause analysis, and performance optimization. This skill ensures comprehensive monitoring across the three pillars: metrics, logs, and traces. Metrics provide quantitative system health indicators (CPU, memory, request rates, error rates). Distributed tracing reveals request flows across microservices, identifying bottlenecks and failures. Centralized logging aggregates application and infrastructure logs for debugging and audit trails. Alerting proactively notifies teams of anomalies before user impact. SLOs define reliability targets and error budgets, balancing feature velocity with stability. Proper observability reduces mean time to detection (MTTD) and mean time to resolution (MTTR), directly improving system reliability and user experience.

## Implementation Guidelines

### Metrics Collection (Prometheus)

#### Application Metrics
```python
from prometheus_client import Counter, Histogram, Gauge

# Request counter
request_count = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

# Request duration histogram
request_duration = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint']
)

# Active connections gauge
active_connections = Gauge(
    'active_connections',
    'Number of active connections'
)

# Usage
@app.route('/orders')
def get_orders():
    with request_duration.labels('GET', '/orders').time():
        request_count.labels('GET', '/orders', '200').inc()
        return orders
```

#### Kubernetes Metrics
```yaml
# ServiceMonitor for Prometheus Operator
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: order-service
spec:
  selector:
    matchLabels:
      app: order-service
  endpoints:
  - port: metrics
    interval: 30s
    path: /metrics
```

### Distributed Tracing (Jaeger/Zipkin)

#### Dapr Automatic Tracing
```yaml
# Dapr configuration
apiVersion: dapr.io/v1alpha1
kind: Configuration
metadata:
  name: tracing-config
spec:
  tracing:
    samplingRate: "1"  # 100% sampling (reduce in prod)
    zipkin:
      endpointAddress: "http://jaeger-collector:9411/api/v2/spans"
```

#### Manual Instrumentation
```python
from opentelemetry import trace
from opentelemetry.exporter.jaeger import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# Setup tracer
tracer_provider = TracerProvider()
jaeger_exporter = JaegerExporter(
    agent_host_name="jaeger-agent",
    agent_port=6831,
)
tracer_provider.add_span_processor(
    BatchSpanProcessor(jaeger_exporter)
)
trace.set_tracer_provider(tracer_provider)
tracer = trace.get_tracer(__name__)

# Create spans
@app.route('/orders/<order_id>')
def get_order(order_id):
    with tracer.start_as_current_span("get_order") as span:
        span.set_attribute("order.id", order_id)

        # Database query span
        with tracer.start_as_current_span("db_query"):
            order = db.query(order_id)

        # External API call span
        with tracer.start_as_current_span("payment_check"):
            payment = payment_service.check(order_id)

        return order
```

### Centralized Logging (EFK Stack)

#### Structured Logging
```python
import structlog

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ]
)

logger = structlog.get_logger()

# Usage
logger.info(
    "order_created",
    order_id="123",
    user_id="456",
    total=99.99,
    correlation_id="trace-123"
)

# Output:
# {"event": "order_created", "order_id": "123", "user_id": "456",
#  "total": 99.99, "correlation_id": "trace-123",
#  "timestamp": "2024-01-15T10:30:00Z", "level": "info"}
```

#### FluentBit Configuration
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: fluent-bit-config
data:
  fluent-bit.conf: |
    [SERVICE]
        Flush         5
        Log_Level     info
        Parsers_File  parsers.conf

    [INPUT]
        Name              tail
        Path              /var/log/containers/*.log
        Parser            docker
        Tag               kube.*
        Refresh_Interval  5

    [FILTER]
        Name                kubernetes
        Match               kube.*
        Kube_URL            https://kubernetes.default.svc:443
        Merge_Log           On
        K8S-Logging.Parser  On

    [OUTPUT]
        Name  es
        Match *
        Host  elasticsearch
        Port  9200
        Index fluent-bit
```

### Alerting (Prometheus Alertmanager)

#### Alert Rules
```yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: order-service-alerts
spec:
  groups:
  - name: order-service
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
        summary: "High error rate on {{ $labels.instance }}"
        description: "Error rate is {{ $value }} (threshold: 0.05)"

    # High latency
    - alert: HighLatency
      expr: |
        histogram_quantile(0.95,
          rate(http_request_duration_seconds_bucket[5m])
        ) > 1.0
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "High latency on {{ $labels.instance }}"
        description: "P95 latency is {{ $value }}s (threshold: 1s)"

    # Pod down
    - alert: PodDown
      expr: |
        up{job="order-service"} == 0
      for: 1m
      labels:
        severity: critical
      annotations:
        summary: "Pod {{ $labels.instance }} is down"

    # High memory usage
    - alert: HighMemoryUsage
      expr: |
        container_memory_usage_bytes{pod=~"order-service.*"}
        / container_spec_memory_limit_bytes > 0.9
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "High memory usage on {{ $labels.pod }}"
```

### Grafana Dashboards

#### Key Metrics Dashboard
```json
{
  "dashboard": {
    "title": "Order Service Overview",
    "panels": [
      {
        "title": "Request Rate",
        "targets": [{
          "expr": "rate(http_requests_total[5m])"
        }]
      },
      {
        "title": "Error Rate",
        "targets": [{
          "expr": "rate(http_requests_total{status=~\"5..\"}[5m])"
        }]
      },
      {
        "title": "P95 Latency",
        "targets": [{
          "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))"
        }]
      },
      {
        "title": "CPU Usage",
        "targets": [{
          "expr": "rate(container_cpu_usage_seconds_total{pod=~\"order-service.*\"}[5m])"
        }]
      },
      {
        "title": "Memory Usage",
        "targets": [{
          "expr": "container_memory_usage_bytes{pod=~\"order-service.*\"}"
        }]
      }
    ]
  }
}
```

### Service Level Objectives (SLOs)

#### SLO Definition
```yaml
# Availability SLO: 99.9% uptime
# Error budget: 0.1% = 43 minutes/month

# Latency SLO: 95% of requests < 500ms
# Error budget: 5% can exceed 500ms

# SLI (Service Level Indicator) queries
availability_sli: |
  sum(rate(http_requests_total{status!~"5.."}[30d]))
  /
  sum(rate(http_requests_total[30d]))

latency_sli: |
  histogram_quantile(0.95,
    rate(http_request_duration_seconds_bucket[30d])
  )
```

## Production Checklist
- [ ] Prometheus deployed and scraping metrics
- [ ] Application exposes /metrics endpoint
- [ ] ServiceMonitor configured for each service
- [ ] Distributed tracing enabled (Jaeger/Zipkin)
- [ ] Structured logging implemented
- [ ] Log aggregation configured (EFK/ELK)
- [ ] Alert rules defined for critical metrics
- [ ] Alertmanager configured with notification channels
- [ ] Grafana dashboards created for key services
- [ ] SLOs defined and tracked
- [ ] On-call rotation and runbooks established
- [ ] Log retention policies configured
- [ ] Metrics retention policies configured
- [ ] Cost monitoring dashboards created

## Anti-Patterns to Avoid
- ❌ No metrics collection (flying blind)
- ❌ Unstructured logs (hard to query)
- ❌ No distributed tracing (can't debug cross-service issues)
- ❌ Alert fatigue (too many low-priority alerts)
- ❌ No SLOs (no reliability targets)
- ❌ Logging sensitive data (security risk)
- ❌ High cardinality metrics (performance issues)
- ❌ No log sampling (excessive costs)
- ❌ Ignoring alert noise (desensitization)
- ❌ No runbooks (slow incident response)

## Integration with Project Architecture

### Monitoring Stack
```
Application → Prometheus (metrics) → Grafana (visualization)
           → Jaeger (traces)       → Grafana (trace UI)
           → FluentBit (logs)      → Elasticsearch → Kibana
```

### Dapr Observability
```yaml
# Dapr automatically exports:
# - Metrics to Prometheus
# - Traces to Zipkin/Jaeger
# - Logs to stdout (captured by FluentBit)

# Enable in deployment
annotations:
  dapr.io/enabled: "true"
  dapr.io/enable-metrics: "true"
  dapr.io/metrics-port: "9090"
  dapr.io/enable-api-logging: "true"
```

## Cost Optimization
- **Metrics**: Sample high-cardinality metrics, reduce retention
- **Logs**: Use log levels, sample verbose logs, compress storage
- **Traces**: Sample traces (1-10% in production)
- **Storage**: Use tiered storage (hot/warm/cold)

# Observability Fundamentals

## Capabilities
- Structured logging with correlation IDs
- Health endpoint implementation (liveness/readiness)
- Metrics exposure for Prometheus

## Analysis
Observability is the foundation for operating production systems with confidence. This skill focuses on the three essential pillars that enable teams to understand system behavior, detect issues early, and debug problems efficiently. Structured logging provides queryable, machine-readable logs with contextual information that traces requests across service boundaries. Health endpoints enable Kubernetes to make intelligent routing and restart decisions, preventing traffic to unhealthy pods and automatically recovering from failures. Metrics exposure provides quantitative system health indicators that power dashboards, alerts, and capacity planning. Together, these three capabilities transform a black-box system into an observable, debuggable, and reliable service.

## Implementation Guidelines

### Structured Logging

#### JSON Logging Format
```python
import structlog
import logging

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Usage examples
logger.info(
    "order_created",
    order_id="12345",
    user_id="67890",
    total=99.99,
    items_count=3,
    correlation_id="req-abc-123"
)

# Output:
# {
#   "event": "order_created",
#   "order_id": "12345",
#   "user_id": "67890",
#   "total": 99.99,
#   "items_count": 3,
#   "correlation_id": "req-abc-123",
#   "timestamp": "2024-01-15T10:30:00.123456Z",
#   "level": "info",
#   "logger": "order_service"
# }
```

#### Correlation ID Propagation
```python
from fastapi import FastAPI, Request
import uuid

app = FastAPI()

@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    # Extract or generate correlation ID
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))

    # Bind to logger context
    structlog.contextvars.bind_contextvars(
        correlation_id=correlation_id,
        path=request.url.path,
        method=request.method
    )

    # Process request
    response = await call_next(request)

    # Add to response headers
    response.headers["X-Correlation-ID"] = correlation_id

    # Clear context
    structlog.contextvars.clear_contextvars()

    return response

@app.get("/orders/{order_id}")
async def get_order(order_id: str):
    logger = structlog.get_logger()
    logger.info("fetching_order", order_id=order_id)
    # correlation_id automatically included in log
    return {"order_id": order_id}
```

#### Log Levels and Best Practices
```python
# ERROR: System failures requiring immediate attention
logger.error(
    "database_connection_failed",
    error=str(e),
    retry_count=3,
    database_host="postgres.prod"
)

# WARNING: Degraded functionality, potential issues
logger.warning(
    "cache_miss_rate_high",
    cache_hit_rate=0.45,
    threshold=0.80
)

# INFO: Significant business events
logger.info(
    "payment_processed",
    payment_id="pay-123",
    amount=99.99,
    currency="USD"
)

# DEBUG: Detailed diagnostic information (disabled in production)
logger.debug(
    "query_executed",
    query="SELECT * FROM orders WHERE id = ?",
    params=["12345"],
    duration_ms=45
)
```

### Health Endpoints

#### Liveness Probe (Is the app running?)
```python
from fastapi import FastAPI, Response, status

app = FastAPI()

@app.get("/health/live")
async def liveness():
    """
    Liveness probe - checks if application is running.
    Kubernetes restarts pod if this fails.

    Should be simple and fast (<100ms).
    Only fails if app is deadlocked or hung.
    """
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat()
    }
```

#### Readiness Probe (Can the app serve traffic?)
```python
@app.get("/health/ready")
async def readiness():
    """
    Readiness probe - checks if application can serve traffic.
    Kubernetes removes pod from service if this fails.

    Checks critical dependencies:
    - Database connectivity
    - Cache availability
    - Required external services
    """
    checks = {}
    overall_status = "ready"

    # Check database
    try:
        await database.execute("SELECT 1")
        checks["database"] = "healthy"
    except Exception as e:
        checks["database"] = f"unhealthy: {str(e)}"
        overall_status = "not_ready"

    # Check cache
    try:
        await redis.ping()
        checks["cache"] = "healthy"
    except Exception as e:
        checks["cache"] = f"unhealthy: {str(e)}"
        overall_status = "not_ready"

    # Check Kafka connectivity
    try:
        # Quick check - don't wait for full connection
        if kafka_producer.is_connected():
            checks["kafka"] = "healthy"
        else:
            checks["kafka"] = "disconnected"
            overall_status = "not_ready"
    except Exception as e:
        checks["kafka"] = f"unhealthy: {str(e)}"
        overall_status = "not_ready"

    status_code = status.HTTP_200_OK if overall_status == "ready" else status.HTTP_503_SERVICE_UNAVAILABLE

    return Response(
        content=json.dumps({
            "status": overall_status,
            "checks": checks,
            "timestamp": datetime.utcnow().isoformat()
        }),
        status_code=status_code,
        media_type="application/json"
    )
```

#### Startup Probe (Has the app finished starting?)
```python
@app.get("/health/startup")
async def startup():
    """
    Startup probe - checks if application has finished initialization.
    Kubernetes waits for this before checking liveness/readiness.

    Useful for slow-starting applications.
    """
    if not app_initialized:
        return Response(
            content=json.dumps({
                "status": "starting",
                "message": "Application still initializing"
            }),
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            media_type="application/json"
        )

    return {
        "status": "started",
        "timestamp": datetime.utcnow().isoformat()
    }
```

#### Kubernetes Configuration
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: order-service
spec:
  template:
    spec:
      containers:
      - name: order-service
        image: order-service:1.0.0
        ports:
        - containerPort: 8080

        # Startup probe (runs first)
        startupProbe:
          httpGet:
            path: /health/startup
            port: 8080
          initialDelaySeconds: 0
          periodSeconds: 5
          failureThreshold: 30  # 30 * 5s = 2.5 min max startup time

        # Liveness probe (restarts pod if fails)
        livenessProbe:
          httpGet:
            path: /health/live
            port: 8080
          initialDelaySeconds: 60
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3

        # Readiness probe (removes from service if fails)
        readinessProbe:
          httpGet:
            path: /health/ready
            port: 8080
          initialDelaySeconds: 10
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 3
          successThreshold: 1
```

### Metrics Exposure

#### Prometheus Metrics with FastAPI
```python
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi import FastAPI, Response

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
    ['method', 'endpoint'],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0]
)

active_requests = Gauge(
    'active_requests',
    'Number of active requests'
)

database_connections = Gauge(
    'database_connections_active',
    'Number of active database connections'
)

order_processing_total = Counter(
    'order_processing_total',
    'Total orders processed',
    ['status']
)

# Metrics endpoint
@app.get("/metrics")
async def metrics():
    """Expose metrics for Prometheus scraping"""
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )

# Middleware to track metrics
@app.middleware("http")
async def track_metrics(request: Request, call_next):
    active_requests.inc()

    start_time = time.time()

    try:
        response = await call_next(request)

        # Record metrics
        duration = time.time() - start_time
        http_request_duration_seconds.labels(
            method=request.method,
            endpoint=request.url.path
        ).observe(duration)

        http_requests_total.labels(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code
        ).inc()

        return response
    finally:
        active_requests.dec()

# Business metrics
@app.post("/orders")
async def create_order(order: Order):
    try:
        result = await process_order(order)
        order_processing_total.labels(status="success").inc()
        return result
    except Exception as e:
        order_processing_total.labels(status="failed").inc()
        raise
```

#### Custom Metrics Examples
```python
# Gauge: Current value (can go up or down)
queue_depth = Gauge(
    'kafka_consumer_queue_depth',
    'Number of messages in processing queue'
)
queue_depth.set(len(processing_queue))

# Counter: Monotonically increasing value
cache_hits = Counter('cache_hits_total', 'Total cache hits')
cache_misses = Counter('cache_misses_total', 'Total cache misses')

cache_hits.inc()  # Increment by 1
cache_misses.inc()

# Histogram: Distribution of values
response_size_bytes = Histogram(
    'response_size_bytes',
    'HTTP response size in bytes',
    buckets=[100, 1000, 10000, 100000, 1000000]
)
response_size_bytes.observe(len(response_body))

# Summary: Similar to histogram but calculates quantiles
request_latency = Summary(
    'request_latency_seconds',
    'Request latency in seconds'
)
request_latency.observe(duration)
```

#### ServiceMonitor for Prometheus Operator
```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: order-service
  namespace: production
  labels:
    app: order-service
spec:
  selector:
    matchLabels:
      app: order-service
  endpoints:
  - port: metrics
    interval: 30s
    path: /metrics
```

## Production Checklist
- [ ] Structured logging configured with JSON output
- [ ] Correlation IDs propagated across all requests
- [ ] Log levels appropriate (INFO for production, DEBUG disabled)
- [ ] Sensitive data excluded from logs (passwords, tokens, PII)
- [ ] Liveness probe endpoint implemented and tested
- [ ] Readiness probe checks all critical dependencies
- [ ] Health endpoints respond within timeout limits (<3s)
- [ ] Metrics endpoint exposed at /metrics
- [ ] Key business metrics tracked (orders, payments, etc.)
- [ ] HTTP request metrics tracked (rate, duration, errors)
- [ ] ServiceMonitor configured for Prometheus scraping
- [ ] Grafana dashboards created for key metrics
- [ ] Alerts configured for critical metrics

## Anti-Patterns to Avoid
- ❌ Unstructured logs (plain text, hard to query)
- ❌ No correlation IDs (can't trace requests)
- ❌ Logging sensitive data (security risk)
- ❌ Health endpoints that are too slow (>1s)
- ❌ Readiness probe that always returns 200 (defeats purpose)
- ❌ Liveness probe that checks dependencies (causes restart loops)
- ❌ No metrics exposure (flying blind)
- ❌ High-cardinality metrics (performance issues)
- ❌ Metrics without labels (can't filter/aggregate)
- ❌ Excessive logging in hot paths (performance impact)

## Integration with Project Architecture

### Dapr Observability
```yaml
# Dapr automatically provides:
# - Distributed tracing (to Zipkin/Jaeger)
# - Metrics (to Prometheus)
# - Logs (to stdout, captured by FluentBit)

# Enable in deployment
annotations:
  dapr.io/enabled: "true"
  dapr.io/app-id: "order-service"
  dapr.io/enable-metrics: "true"
  dapr.io/metrics-port: "9090"
  dapr.io/enable-api-logging: "true"
```

### Log Aggregation Flow
```
Application → stdout/stderr → FluentBit → Elasticsearch → Kibana
                                                        → Grafana Loki
```

### Metrics Flow
```
Application /metrics → Prometheus → Grafana Dashboards
                                  → Alertmanager → Notifications
```

### Tracing Flow
```
Application → Dapr Sidecar → Jaeger Collector → Jaeger Query → Jaeger UI
                                                              → Grafana
```

## Quick Start Example

```python
# Complete observability setup
from fastapi import FastAPI
import structlog
from prometheus_client import Counter, Histogram, generate_latest

# Configure logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ]
)
logger = structlog.get_logger()

# Configure metrics
requests_total = Counter('requests_total', 'Total requests', ['endpoint', 'status'])
request_duration = Histogram('request_duration_seconds', 'Request duration', ['endpoint'])

app = FastAPI()

# Health endpoints
@app.get("/health/live")
async def liveness():
    return {"status": "alive"}

@app.get("/health/ready")
async def readiness():
    # Check dependencies
    return {"status": "ready"}

# Metrics endpoint
@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(), media_type="text/plain")

# Business endpoint with observability
@app.post("/orders")
async def create_order(order: dict):
    logger.info("order_received", order_id=order["id"])

    with request_duration.labels(endpoint="/orders").time():
        try:
            result = process_order(order)
            requests_total.labels(endpoint="/orders", status="success").inc()
            logger.info("order_created", order_id=order["id"])
            return result
        except Exception as e:
            requests_total.labels(endpoint="/orders", status="error").inc()
            logger.error("order_failed", order_id=order["id"], error=str(e))
            raise
```

## Performance Considerations
- **Logging**: Use async logging, sample verbose logs in production
- **Metrics**: Keep cardinality low (<1000 unique label combinations)
- **Health checks**: Cache dependency checks (5-10s TTL)
- **Correlation IDs**: Use thread-local storage or async context

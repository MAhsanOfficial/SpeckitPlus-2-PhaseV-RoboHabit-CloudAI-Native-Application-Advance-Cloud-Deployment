# Skill: Kubernetes Production

**Domain**: Production Kubernetes Operations
**Complexity**: Advanced
**Prerequisites**: Kubernetes fundamentals, Container orchestration, Production operations
**Related Skills**: CloudDeployment, HelmChartDesign, ObservabilitySetup, SecurityHardening

## Description

Kubernetes Production is the discipline of deploying and operating production-grade applications on Kubernetes with high availability, reliability, and performance. This skill encompasses health checks (readiness/liveness probes), resource management (requests/limits), horizontal scaling (HPA), and production best practices for resilient cloud-native applications.

## Core Capabilities

### 1. Readiness & Liveness Probes Mastery

**Objective**: Implement robust health checks for zero-downtime deployments and automatic recovery.

**Probe Types**:

| Probe Type | Purpose | When to Use | Failure Action |
|------------|---------|-------------|----------------|
| **Liveness** | Is the container alive? | Detect deadlocks, infinite loops | Restart container |
| **Readiness** | Is the container ready to serve traffic? | Detect startup delays, dependencies | Remove from service endpoints |
| **Startup** | Has the container started? | Slow-starting containers | Delay liveness checks |

**Probe Mechanisms**:

```yaml
# 1. HTTP GET Probe (Most Common)
livenessProbe:
  httpGet:
    path: /health
    port: 8000
    httpHeaders:
    - name: Custom-Header
      value: Awesome
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  successThreshold: 1
  failureThreshold: 3

# 2. TCP Socket Probe
livenessProbe:
  tcpSocket:
    port: 8000
  initialDelaySeconds: 15
  periodSeconds: 10

# 3. Exec Command Probe
livenessProbe:
  exec:
    command:
    - cat
    - /tmp/healthy
  initialDelaySeconds: 5
  periodSeconds: 5

# 4. gRPC Probe (Kubernetes 1.24+)
livenessProbe:
  grpc:
    port: 9000
    service: liveness
  initialDelaySeconds: 10
  periodSeconds: 10
```

**Production-Grade Health Check Implementation**:

```python
# FastAPI Health Check Endpoints
from fastapi import FastAPI, Response, status
from typing import Dict
import asyncio
import logging

app = FastAPI()
logger = logging.getLogger(__name__)

# Global health state
health_state = {
    "database": False,
    "redis": False,
    "kafka": False,
    "ready": False
}

@app.get("/health", status_code=200)
async def liveness_check():
    """
    Liveness probe: Is the application alive?

    Returns 200 if the application is running.
    Should NOT check external dependencies.
    """
    return {
        "status": "alive",
        "service": "habit-service",
        "version": "1.0.0"
    }

@app.get("/ready", status_code=200)
async def readiness_check(response: Response):
    """
    Readiness probe: Is the application ready to serve traffic?

    Returns 200 if all dependencies are healthy.
    Returns 503 if any dependency is unhealthy.
    """
    checks = {
        "database": await check_database(),
        "redis": await check_redis(),
        "kafka": await check_kafka()
    }

    all_healthy = all(checks.values())

    if not all_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "not_ready",
            "checks": checks
        }

    return {
        "status": "ready",
        "checks": checks
    }

@app.get("/startup", status_code=200)
async def startup_check(response: Response):
    """
    Startup probe: Has the application finished starting?

    Returns 200 once startup is complete.
    Returns 503 during startup.
    """
    if not health_state["ready"]:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "starting",
            "message": "Application is still starting up"
        }

    return {
        "status": "started",
        "message": "Application startup complete"
    }

async def check_database() -> bool:
    """Check database connectivity"""
    try:
        # Simple query to verify connection
        result = await db.execute("SELECT 1")
        return result is not None
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return False

async def check_redis() -> bool:
    """Check Redis connectivity"""
    try:
        await redis_client.ping()
        return True
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return False

async def check_kafka() -> bool:
    """Check Kafka connectivity"""
    try:
        # Check if Dapr sidecar is healthy (Kafka accessed via Dapr)
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:3500/v1.0/healthz")
            return response.status_code == 200
    except Exception as e:
        logger.error(f"Kafka health check failed: {e}")
        return False

@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    logger.info("Starting application...")

    # Wait for dependencies
    max_retries = 30
    for i in range(max_retries):
        if await check_database() and await check_redis() and await check_kafka():
            health_state["ready"] = True
            logger.info("All dependencies healthy, application ready")
            break

        logger.warning(f"Waiting for dependencies... ({i+1}/{max_retries})")
        await asyncio.sleep(2)

    if not health_state["ready"]:
        logger.error("Failed to connect to dependencies after startup")
```

**Kubernetes Deployment with All Probe Types**:

```yaml
# k8s/habit-service-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: habit-service
  namespace: production
spec:
  replicas: 3
  selector:
    matchLabels:
      app: habit-service
  template:
    metadata:
      labels:
        app: habit-service
    spec:
      containers:
      - name: habit-service
        image: habit-service:1.0.0
        ports:
        - containerPort: 8000
          name: http

        # Startup Probe (runs first, delays liveness/readiness)
        startupProbe:
          httpGet:
            path: /startup
            port: 8000
          initialDelaySeconds: 0
          periodSeconds: 5
          timeoutSeconds: 3
          successThreshold: 1
          failureThreshold: 30  # 30 * 5s = 150s max startup time

        # Liveness Probe (restarts container if fails)
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          successThreshold: 1
          failureThreshold: 3  # Restart after 3 consecutive failures

        # Readiness Probe (removes from service if fails)
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
          timeoutSeconds: 3
          successThreshold: 1
          failureThreshold: 3  # Remove from service after 3 failures

        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 512Mi
```

**Probe Configuration Guidelines**:

```yaml
# Probe Timing Guidelines

# Fast-starting applications (< 10s)
startupProbe:
  initialDelaySeconds: 0
  periodSeconds: 2
  failureThreshold: 5  # 10s max startup

livenessProbe:
  initialDelaySeconds: 10
  periodSeconds: 10
  failureThreshold: 3

readinessProbe:
  initialDelaySeconds: 5
  periodSeconds: 5
  failureThreshold: 3

# Slow-starting applications (30-60s)
startupProbe:
  initialDelaySeconds: 0
  periodSeconds: 5
  failureThreshold: 30  # 150s max startup

livenessProbe:
  initialDelaySeconds: 60
  periodSeconds: 10
  failureThreshold: 3

readinessProbe:
  initialDelaySeconds: 30
  periodSeconds: 5
  failureThreshold: 3

# Very slow-starting applications (> 60s)
startupProbe:
  initialDelaySeconds: 0
  periodSeconds: 10
  failureThreshold: 60  # 600s (10 min) max startup

livenessProbe:
  initialDelaySeconds: 120
  periodSeconds: 15
  failureThreshold: 3

readinessProbe:
  initialDelaySeconds: 60
  periodSeconds: 10
  failureThreshold: 3
```

### 2. Resource Limits & Requests Mastery

**Objective**: Optimize resource allocation for performance, cost, and stability.

**Resource Types**:

| Resource | Unit | Description | Impact if Exceeded |
|----------|------|-------------|-------------------|
| **CPU** | millicores (m) | CPU time | Throttled (not killed) |
| **Memory** | bytes (Mi/Gi) | RAM | OOMKilled (pod terminated) |
| **Ephemeral Storage** | bytes (Mi/Gi) | Temporary disk | Evicted |

**Requests vs Limits**:

```yaml
resources:
  requests:
    cpu: 100m      # Guaranteed CPU (scheduling decision)
    memory: 128Mi  # Guaranteed memory (scheduling decision)
  limits:
    cpu: 500m      # Maximum CPU (throttled if exceeded)
    memory: 512Mi  # Maximum memory (OOMKilled if exceeded)
```

**Resource Allocation Patterns**:

#### Pattern 1: Guaranteed QoS (requests = limits)

```yaml
# Best for: Critical services, databases, stateful workloads
resources:
  requests:
    cpu: 1000m
    memory: 2Gi
  limits:
    cpu: 1000m     # Same as request
    memory: 2Gi    # Same as request

# QoS Class: Guaranteed
# - Highest priority
# - Last to be evicted
# - Predictable performance
```

#### Pattern 2: Burstable QoS (requests < limits)

```yaml
# Best for: Most applications, variable workloads
resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    cpu: 500m      # 5x burst capacity
    memory: 512Mi  # 4x burst capacity

# QoS Class: Burstable
# - Medium priority
# - Can use extra resources when available
# - Throttled/killed if exceeding limits
```

#### Pattern 3: BestEffort QoS (no requests/limits)

```yaml
# Best for: Non-critical batch jobs, development
# No resources specified

# QoS Class: BestEffort
# - Lowest priority
# - First to be evicted
# - Use only leftover resources
```

**Resource Sizing Strategy**:

```python
# Step 1: Measure baseline resource usage
# Run load tests and monitor metrics

# Step 2: Calculate resource requirements
baseline_cpu = 50m  # Average CPU usage
peak_cpu = 200m     # Peak CPU usage
safety_margin = 1.2  # 20% safety margin

cpu_request = baseline_cpu * safety_margin  # 60m
cpu_limit = peak_cpu * safety_margin        # 240m

baseline_memory = 100Mi
peak_memory = 300Mi

memory_request = baseline_memory * safety_margin  # 120Mi
memory_limit = peak_memory * safety_margin        # 360Mi

# Step 3: Apply to deployment
resources:
  requests:
    cpu: 60m
    memory: 120Mi
  limits:
    cpu: 240m
    memory: 360Mi
```

**Production Resource Configuration**:

```yaml
# k8s/habit-service-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: habit-service
  namespace: production
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: habit-service
        image: habit-service:1.0.0

        # Resource configuration
        resources:
          requests:
            cpu: 100m        # Guaranteed: 0.1 CPU core
            memory: 128Mi    # Guaranteed: 128 MiB RAM
            ephemeral-storage: 1Gi
          limits:
            cpu: 500m        # Max: 0.5 CPU core (5x burst)
            memory: 512Mi    # Max: 512 MiB RAM (4x burst)
            ephemeral-storage: 2Gi

      # Dapr sidecar resources
      - name: daprd
        image: daprio/daprd:1.12.0
        resources:
          requests:
            cpu: 50m
            memory: 64Mi
          limits:
            cpu: 200m
            memory: 256Mi
```

**Resource Monitoring & Tuning**:

```yaml
# Prometheus queries for resource tuning

# CPU usage vs request
rate(container_cpu_usage_seconds_total[5m]) /
  (container_spec_cpu_quota / container_spec_cpu_period)

# Memory usage vs request
container_memory_working_set_bytes /
  container_spec_memory_limit_bytes

# CPU throttling (indicates CPU limit too low)
rate(container_cpu_cfs_throttled_seconds_total[5m])

# OOMKills (indicates memory limit too low)
kube_pod_container_status_restarts_total{reason="OOMKilled"}
```

**Vertical Pod Autoscaler (VPA)**:

```yaml
# k8s/habit-service-vpa.yaml
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: habit-service-vpa
  namespace: production
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: habit-service

  updatePolicy:
    updateMode: "Auto"  # Auto, Recreate, Initial, Off

  resourcePolicy:
    containerPolicies:
    - containerName: habit-service
      minAllowed:
        cpu: 50m
        memory: 64Mi
      maxAllowed:
        cpu: 1000m
        memory: 1Gi
      controlledResources:
      - cpu
      - memory
```

### 3. Horizontal Pod Autoscaler (HPA) Mastery

**Objective**: Automatically scale applications based on metrics.

**HPA Metrics Types**:

| Metric Type | Description | Use Case |
|-------------|-------------|----------|
| **Resource** | CPU/Memory utilization | General scaling |
| **Pods** | Custom metrics per pod | Application-specific |
| **Object** | Metrics from Kubernetes objects | Queue depth, etc. |
| **External** | Metrics from external systems | Cloud metrics |

**Basic CPU-Based HPA**:

```yaml
# k8s/habit-service-hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: habit-service-hpa
  namespace: production
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: habit-service

  minReplicas: 2
  maxReplicas: 10

  metrics:
  # Scale based on CPU utilization
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70  # Target 70% CPU

  # Scale based on memory utilization
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80  # Target 80% memory

  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300  # Wait 5 min before scaling down
      policies:
      - type: Percent
        value: 50  # Scale down max 50% of pods at once
        periodSeconds: 60
      - type: Pods
        value: 2   # Scale down max 2 pods at once
        periodSeconds: 60
      selectPolicy: Min  # Use most conservative policy

    scaleUp:
      stabilizationWindowSeconds: 0  # Scale up immediately
      policies:
      - type: Percent
        value: 100  # Scale up max 100% (double) at once
        periodSeconds: 30
      - type: Pods
        value: 4    # Scale up max 4 pods at once
        periodSeconds: 30
      selectPolicy: Max  # Use most aggressive policy
```

**Custom Metrics HPA** (Prometheus Adapter):

```yaml
# k8s/habit-service-hpa-custom.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: habit-service-hpa-custom
  namespace: production
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: habit-service

  minReplicas: 2
  maxReplicas: 20

  metrics:
  # Scale based on HTTP request rate
  - type: Pods
    pods:
      metric:
        name: http_requests_per_second
      target:
        type: AverageValue
        averageValue: "1000"  # 1000 req/s per pod

  # Scale based on Kafka consumer lag
  - type: External
    external:
      metric:
        name: kafka_consumer_lag
        selector:
          matchLabels:
            topic: habit-events
            group: analytics-service
      target:
        type: AverageValue
        averageValue: "1000"  # Max 1000 messages lag
```

**KEDA (Kubernetes Event-Driven Autoscaling)**:

```yaml
# k8s/habit-service-keda.yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: habit-service-scaler
  namespace: production
spec:
  scaleTargetRef:
    name: habit-service

  minReplicaCount: 2
  maxReplicaCount: 20

  pollingInterval: 30
  cooldownPeriod: 300

  triggers:
  # Scale based on Kafka lag
  - type: kafka
    metadata:
      bootstrapServers: kafka:9092
      consumerGroup: analytics-service
      topic: habit-events
      lagThreshold: "1000"

  # Scale based on Redis queue length
  - type: redis
    metadata:
      address: redis:6379
      listName: job-queue
      listLength: "100"

  # Scale based on Prometheus metric
  - type: prometheus
    metadata:
      serverAddress: http://prometheus:9090
      metricName: http_requests_per_second
      threshold: "1000"
      query: |
        sum(rate(http_requests_total{app="habit-service"}[1m]))
```

**HPA Best Practices**:

```yaml
# Production HPA Configuration Best Practices

1. Set Appropriate Min/Max Replicas:
   minReplicas: 2   # Always have redundancy
   maxReplicas: 20  # Prevent runaway scaling

2. Use Multiple Metrics:
   - CPU + Memory (resource metrics)
   - Request rate (custom metrics)
   - Queue depth (external metrics)

3. Configure Scale Behavior:
   scaleDown:
     stabilizationWindowSeconds: 300  # Prevent flapping
   scaleUp:
     stabilizationWindowSeconds: 0    # React quickly to load

4. Set Resource Requests:
   # HPA needs resource requests to calculate utilization
   resources:
     requests:
       cpu: 100m
       memory: 128Mi

5. Monitor HPA Events:
   kubectl describe hpa habit-service-hpa
   kubectl get hpa --watch

6. Test Scaling:
   # Load test to verify scaling behavior
   kubectl run -i --tty load-generator --rm --image=busybox --restart=Never -- /bin/sh
   while true; do wget -q -O- http://habit-service; done
```

**Scaling Decision Matrix**:

```yaml
# When to use which scaling strategy

Vertical Scaling (VPA):
  - Single-threaded applications
  - Memory-intensive workloads
  - Stateful applications
  - Development/testing environments

Horizontal Scaling (HPA):
  - Stateless applications
  - CPU-bound workloads
  - High-traffic services
  - Production environments

Cluster Autoscaler:
  - Node capacity exhausted
  - Pending pods due to insufficient resources
  - Cost optimization (scale down unused nodes)

Combination (VPA + HPA):
  - VPA for right-sizing
  - HPA for handling traffic spikes
  - Best of both worlds
```

### 4. Pod Disruption Budgets (PDB)

**Objective**: Ensure high availability during voluntary disruptions.

```yaml
# k8s/habit-service-pdb.yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: habit-service-pdb
  namespace: production
spec:
  minAvailable: 2  # Always keep at least 2 pods running
  # OR
  # maxUnavailable: 1  # Allow max 1 pod to be unavailable

  selector:
    matchLabels:
      app: habit-service
```

### 5. Production Deployment Strategy

**Objective**: Deploy with zero downtime and automatic rollback.

```yaml
# k8s/habit-service-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: habit-service
  namespace: production
spec:
  replicas: 3

  # Rolling update strategy
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1        # Max 1 extra pod during update
      maxUnavailable: 0  # Never have fewer than desired replicas

  # Revision history
  revisionHistoryLimit: 10

  # Progress deadline
  progressDeadlineSeconds: 600  # Fail deployment after 10 min

  selector:
    matchLabels:
      app: habit-service

  template:
    metadata:
      labels:
        app: habit-service
        version: v1.0.0
    spec:
      # Graceful shutdown
      terminationGracePeriodSeconds: 30

      containers:
      - name: habit-service
        image: habit-service:1.0.0

        # Lifecycle hooks
        lifecycle:
          preStop:
            exec:
              command:
              - /bin/sh
              - -c
              - sleep 15  # Wait for load balancer to deregister

        ports:
        - containerPort: 8000

        startupProbe:
          httpGet:
            path: /startup
            port: 8000
          periodSeconds: 5
          failureThreshold: 30

        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
          failureThreshold: 3

        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
          failureThreshold: 3

        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 512Mi
```

## Validation Criteria

### Health Checks
- [ ] Liveness probe configured on all containers
- [ ] Readiness probe configured on all containers
- [ ] Startup probe configured for slow-starting apps
- [ ] Probe endpoints return correct status codes
- [ ] Probe timing appropriate for application
- [ ] Health checks don't check external dependencies in liveness

### Resource Management
- [ ] Resource requests defined for all containers
- [ ] Resource limits defined for all containers
- [ ] Requests ≤ Limits
- [ ] QoS class appropriate for workload
- [ ] Resource usage monitored
- [ ] VPA configured for right-sizing (optional)

### Horizontal Scaling
- [ ] HPA configured with appropriate metrics
- [ ] Min replicas ≥ 2 for high availability
- [ ] Max replicas set to prevent runaway scaling
- [ ] Scale behavior configured (stabilization windows)
- [ ] Resource requests required for HPA
- [ ] Scaling tested under load

### High Availability
- [ ] Multiple replicas (≥ 2) for production
- [ ] Pod Disruption Budget configured
- [ ] Anti-affinity rules for pod distribution
- [ ] Rolling update strategy configured
- [ ] Graceful shutdown implemented
- [ ] Zero-downtime deployments verified

### Monitoring
- [ ] Resource metrics exposed
- [ ] HPA events monitored
- [ ] Pod restart count tracked
- [ ] OOMKill events alerted
- [ ] CPU throttling monitored
- [ ] Scaling events logged

## Anti-Patterns to Avoid

### ❌ No Health Checks
```yaml
# BAD: No probes
containers:
- name: app
  image: app:1.0.0

# GOOD: All probes configured
containers:
- name: app
  image: app:1.0.0
  livenessProbe:
    httpGet:
      path: /health
      port: 8000
  readinessProbe:
    httpGet:
      path: /ready
      port: 8000
```

### ❌ No Resource Limits
```yaml
# BAD: No resources
containers:
- name: app
  image: app:1.0.0

# GOOD: Resources defined
containers:
- name: app
  image: app:1.0.0
  resources:
    requests:
      cpu: 100m
      memory: 128Mi
    limits:
      cpu: 500m
      memory: 512Mi
```

### ❌ Single Replica in Production
```yaml
# BAD: Single replica
spec:
  replicas: 1

# GOOD: Multiple replicas
spec:
  replicas: 3
```

### ❌ Liveness Checks External Dependencies
```python
# BAD: Liveness checks database
@app.get("/health")
async def health():
    db.execute("SELECT 1")  # Don't do this!
    return {"status": "ok"}

# GOOD: Liveness checks only app health
@app.get("/health")
async def health():
    return {"status": "ok"}

# Readiness checks dependencies
@app.get("/ready")
async def ready():
    if not db.is_connected():
        raise HTTPException(503)
    return {"status": "ready"}
```

## References

- [Kubernetes Probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)
- [Resource Management](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)
- [Horizontal Pod Autoscaler](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)
- [Pod Disruption Budgets](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)
- [KEDA Documentation](https://keda.sh/docs/)

## Related Skills

- **CloudDeployment**: Deploying to production Kubernetes
- **HelmChartDesign**: Packaging with resource configurations
- **ObservabilitySetup**: Monitoring resource usage and scaling
- **SecurityHardening**: Securing production deployments

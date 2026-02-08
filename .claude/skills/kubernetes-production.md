# Kubernetes Production Readiness

## Capabilities
- Readiness & liveness probe configuration
- Resource limits & requests optimization
- Horizontal Pod Autoscaling (HPA)
- Production-grade deployment patterns
- Health check endpoint design
- Resource quota management
- Pod disruption budgets
- Rolling update strategies

## Analysis
This skill ensures Kubernetes workloads meet production-grade reliability and scalability standards. Readiness probes prevent traffic routing to pods that aren't ready to serve requests, while liveness probes enable automatic recovery from deadlock or hung states. Resource limits prevent resource exhaustion and ensure fair scheduling, while requests guarantee minimum resource availability. Horizontal Pod Autoscaling enables dynamic capacity management based on CPU, memory, or custom metrics, ensuring cost efficiency and performance under variable load. Production patterns include proper graceful shutdown handling, zero-downtime deployments, and resilience against node failures.

## Implementation Guidelines

### Readiness Probes
- HTTP endpoint: `/health/ready` or `/readyz`
- Initial delay: 10-30s (application startup time)
- Period: 5-10s
- Failure threshold: 3
- Success threshold: 1
- Timeout: 3-5s

### Liveness Probes
- HTTP endpoint: `/health/live` or `/livez`
- Initial delay: 60-120s (allow startup time)
- Period: 10-30s
- Failure threshold: 3
- Timeout: 5s
- **Critical**: More lenient than readiness to avoid restart loops

### Resource Configuration
- **Requests**: Minimum guaranteed resources (scheduling basis)
  - CPU: 100m-500m for typical microservices
  - Memory: 128Mi-512Mi for typical microservices
- **Limits**: Maximum allowed resources (throttling/OOM boundary)
  - CPU: 2-4x requests (burstable)
  - Memory: 1.5-2x requests (avoid OOM kills)
- **Pattern**: Set limits higher than requests for burstable workloads

### Horizontal Pod Autoscaling
- Minimum replicas: 2-3 (high availability)
- Maximum replicas: 10-50 (based on capacity planning)
- Target CPU utilization: 70-80%
- Target memory utilization: 80-85%
- Scale-up stabilization: 0-60s
- Scale-down stabilization: 300-600s (prevent flapping)

## Production Checklist
- [ ] Readiness probe configured and tested
- [ ] Liveness probe configured with appropriate thresholds
- [ ] Resource requests set based on profiling
- [ ] Resource limits prevent runaway consumption
- [ ] HPA configured with appropriate metrics
- [ ] Multiple replicas for high availability
- [ ] Pod disruption budget defined
- [ ] Rolling update strategy configured
- [ ] Graceful shutdown handling implemented
- [ ] Health endpoints return meaningful status

## Anti-Patterns to Avoid
- ❌ No probes configured (blind deployments)
- ❌ Liveness probe too aggressive (restart loops)
- ❌ No resource limits (noisy neighbor problems)
- ❌ Resource limits too low (OOMKilled pods)
- ❌ Single replica in production (no HA)
- ❌ HPA min replicas = 1 (availability risk)
- ❌ Identical readiness/liveness probes (defeats purpose)
- ❌ Probes hitting expensive operations (performance impact)

## Integration with Project Architecture
- **Dapr sidecars**: Account for sidecar resource overhead
- **Kafka consumers**: Use custom metrics for queue depth
- **Event-driven services**: Readiness based on subscription status
- **Stateful services**: Consider PVC and StatefulSet patterns
- **Microservices mesh**: Coordinate with service mesh health checks

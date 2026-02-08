# Cost Optimization & Resource Management

## Capabilities
- Resource request and limit optimization
- Horizontal and vertical pod autoscaling
- Cluster autoscaling strategies
- Spot/preemptible instance usage
- Resource quota management
- Cost monitoring and alerting
- Idle resource identification

## Analysis
Cloud costs can spiral without proper resource management and optimization strategies. This skill ensures efficient resource utilization while maintaining performance and reliability. Proper resource requests enable accurate scheduling and prevent resource contention. Limits prevent runaway consumption and noisy neighbor problems. Autoscaling dynamically adjusts capacity to match demand, reducing waste during low-traffic periods. Spot instances provide 60-90% cost savings for fault-tolerant workloads. Resource quotas prevent cost overruns and enable multi-tenant cost control. Monitoring identifies optimization opportunities through idle resource detection and right-sizing analysis.

## Implementation Guidelines

### Resource Optimization

#### Right-Sized Resource Requests
```yaml
# Development/Staging (smaller footprint)
resources:
  requests:
    cpu: 50m
    memory: 64Mi
  limits:
    cpu: 200m
    memory: 128Mi

# Production (based on profiling)
resources:
  requests:
    cpu: 100m      # P95 CPU usage
    memory: 256Mi  # P95 memory usage
  limits:
    cpu: 500m      # 5x burst capacity
    memory: 512Mi  # 2x for safety margin
```

### Horizontal Pod Autoscaling

#### CPU-Based Autoscaling
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: order-service-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: order-service
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 50
        periodSeconds: 60
    scaleUp:
      stabilizationWindowSeconds: 0
      policies:
      - type: Percent
        value: 100
        periodSeconds: 15
```

### Spot Instance Usage

#### Node Pool Configuration
```yaml
# Spot instance node pool for fault-tolerant workloads
apiVersion: v1
kind: Node
metadata:
  labels:
    workload-type: spot
    node.kubernetes.io/instance-type: c5.xlarge
spec:
  taints:
  - key: spot-instance
    value: "true"
    effect: NoSchedule

---
# Pod affinity for spot instances
apiVersion: apps/v1
kind: Deployment
metadata:
  name: batch-processor
spec:
  template:
    spec:
      affinity:
        nodeAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
          - weight: 100
            preference:
              matchExpressions:
              - key: workload-type
                operator: In
                values:
                - spot
      tolerations:
      - key: spot-instance
        operator: Equal
        value: "true"
        effect: NoSchedule
```

### Resource Quotas

#### Namespace Resource Limits
```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: production-quota
  namespace: production
spec:
  hard:
    requests.cpu: "50"
    requests.memory: 100Gi
    limits.cpu: "100"
    limits.memory: 200Gi
    persistentvolumeclaims: "10"
    services.loadbalancers: "2"
    pods: "100"
```

### Cost Monitoring

#### Key Metrics to Track
```yaml
# Prometheus queries for cost monitoring
- Total CPU requests: sum(kube_pod_container_resource_requests{resource="cpu"})
- Total memory requests: sum(kube_pod_container_resource_requests{resource="memory"})
- Pod count by namespace: count(kube_pod_info) by (namespace)
- Unused PVCs: kube_persistentvolumeclaim_info unless on(persistentvolumeclaim) kube_pod_spec_volumes_persistentvolumeclaims_info
```

## Production Checklist
- [ ] Resource requests set based on actual usage profiling
- [ ] Resource limits prevent runaway consumption
- [ ] HPA configured for variable workloads
- [ ] Cluster autoscaler configured
- [ ] Spot instances used for fault-tolerant workloads
- [ ] Resource quotas enforce budget limits
- [ ] Cost monitoring dashboard deployed
- [ ] Regular cost optimization reviews scheduled
- [ ] Idle resource cleanup automation

## Anti-Patterns to Avoid
- ❌ No resource requests (unpredictable scheduling)
- ❌ Over-provisioning "just in case" (wasted money)
- ❌ No autoscaling (manual capacity management)
- ❌ Ignoring spot instances (missing 60-90% savings)
- ❌ No cost monitoring (surprise bills)
- ❌ Keeping idle resources (waste)
- ❌ Not right-sizing after profiling

## Integration with Project Architecture

### Estimated Monthly Costs
```
Development:
- 2 nodes (t3.medium): $60
- Total: ~$100/month

Staging:
- 3 nodes (t3.large): $180
- Total: ~$250/month

Production:
- 5 nodes (c5.xlarge): $750
- 3 spot nodes (c5.xlarge): $225
- Load balancer: $20
- Storage: $50
- Total: ~$1,100/month
```

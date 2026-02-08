# Service Mesh Architecture

## Capabilities
- Traffic management and routing
- Service-to-service security (mTLS)
- Observability and telemetry
- Resilience patterns (retries, timeouts, circuit breakers)
- Traffic splitting for canary deployments
- Rate limiting and quota management
- Service discovery and load balancing

## Analysis
Service mesh provides a dedicated infrastructure layer for managing service-to-service communication in microservices architectures. This skill establishes service mesh patterns using Istio or Linkerd that handle cross-cutting concerns without modifying application code. Traffic management enables sophisticated routing rules, A/B testing, and canary deployments. Automatic mTLS encryption secures all service communication with zero application changes. Built-in observability provides detailed metrics, distributed tracing, and access logs. Resilience patterns like retries, timeouts, and circuit breakers improve reliability. Rate limiting prevents resource exhaustion. Service mesh eliminates the need for client-side libraries, centralizing policy enforcement at the infrastructure layer.

## Implementation Guidelines

### Istio Installation

#### Install Istio
```bash
# Download Istio
curl -L https://istio.io/downloadIstio | sh -
cd istio-1.20.0

# Install Istio with demo profile
istioctl install --set profile=demo -y

# Enable sidecar injection for namespace
kubectl label namespace production istio-injection=enabled
```

#### Istio Configuration
```yaml
apiVersion: install.istio.io/v1alpha1
kind: IstioOperator
metadata:
  name: istio-control-plane
spec:
  profile: production
  meshConfig:
    accessLogFile: /dev/stdout
    enableTracing: true
    defaultConfig:
      tracing:
        zipkin:
          address: jaeger-collector.observability:9411
  components:
    pilot:
      k8s:
        resources:
          requests:
            cpu: 500m
            memory: 2Gi
    ingressGateways:
    - name: istio-ingressgateway
      enabled: true
      k8s:
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
        hpaSpec:
          minReplicas: 2
          maxReplicas: 5
```

### Traffic Management

#### Virtual Service (Routing Rules)
```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: order-service
  namespace: production
spec:
  hosts:
  - order-service
  http:
  # Route based on headers
  - match:
    - headers:
        x-user-type:
          exact: premium
    route:
    - destination:
        host: order-service
        subset: v2
      weight: 100
  # Default route
  - route:
    - destination:
        host: order-service
        subset: v1
      weight: 90
    - destination:
        host: order-service
        subset: v2
      weight: 10  # 10% canary traffic
```

#### Destination Rule (Load Balancing)
```yaml
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: order-service
  namespace: production
spec:
  host: order-service
  trafficPolicy:
    loadBalancer:
      consistentHash:
        httpHeaderName: x-user-id  # Session affinity
    connectionPool:
      tcp:
        maxConnections: 100
      http:
        http1MaxPendingRequests: 50
        http2MaxRequests: 100
        maxRequestsPerConnection: 2
    outlierDetection:
      consecutiveErrors: 5
      interval: 30s
      baseEjectionTime: 30s
      maxEjectionPercent: 50
  subsets:
  - name: v1
    labels:
      version: v1
  - name: v2
    labels:
      version: v2
```

### Security (mTLS)

#### PeerAuthentication (Enforce mTLS)
```yaml
apiVersion: security.istio.io/v1beta1
kind: PeerAuthentication
metadata:
  name: default
  namespace: production
spec:
  mtls:
    mode: STRICT  # Enforce mTLS for all services
```

#### AuthorizationPolicy (Access Control)
```yaml
apiVersion: security.istio.io/v1beta1
kind: AuthorizationPolicy
metadata:
  name: order-service-authz
  namespace: production
spec:
  selector:
    matchLabels:
      app: order-service
  action: ALLOW
  rules:
  # Allow from API gateway
  - from:
    - source:
        principals: ["cluster.local/ns/production/sa/api-gateway"]
    to:
    - operation:
        methods: ["GET", "POST"]
        paths: ["/orders/*"]
  # Allow from payment service
  - from:
    - source:
        principals: ["cluster.local/ns/production/sa/payment-service"]
    to:
    - operation:
        methods: ["POST"]
        paths: ["/orders/*/payment"]
```

### Resilience Patterns

#### Retry Policy
```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: payment-service
spec:
  hosts:
  - payment-service
  http:
  - route:
    - destination:
        host: payment-service
    retries:
      attempts: 3
      perTryTimeout: 2s
      retryOn: 5xx,reset,connect-failure,refused-stream
```

#### Timeout Configuration
```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: order-service
spec:
  hosts:
  - order-service
  http:
  - route:
    - destination:
        host: order-service
    timeout: 10s  # Request timeout
```

#### Circuit Breaker
```yaml
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: payment-service
spec:
  host: payment-service
  trafficPolicy:
    outlierDetection:
      consecutiveErrors: 5
      interval: 30s
      baseEjectionTime: 30s
      maxEjectionPercent: 50
      minHealthPercent: 50
```

### Canary Deployment

#### Progressive Traffic Shift
```yaml
# Initial: 95% v1, 5% v2
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: order-service-canary
spec:
  hosts:
  - order-service
  http:
  - route:
    - destination:
        host: order-service
        subset: v1
      weight: 95
    - destination:
        host: order-service
        subset: v2
      weight: 5

# After validation: 50% v1, 50% v2
# Update weights gradually: 70/30, 50/50, 30/70, 0/100
```

### Rate Limiting

#### Global Rate Limit
```yaml
apiVersion: networking.istio.io/v1beta1
kind: EnvoyFilter
metadata:
  name: rate-limit-filter
  namespace: istio-system
spec:
  workloadSelector:
    labels:
      app: istio-ingressgateway
  configPatches:
  - applyTo: HTTP_FILTER
    match:
      context: GATEWAY
    patch:
      operation: INSERT_BEFORE
      value:
        name: envoy.filters.http.ratelimit
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.filters.http.ratelimit.v3.RateLimit
          domain: production-ratelimit
          rate_limit_service:
            grpc_service:
              envoy_grpc:
                cluster_name: rate_limit_cluster
```

### Observability

#### Metrics Collection
```yaml
# Istio automatically exports metrics to Prometheus
# Key metrics:
- istio_requests_total
- istio_request_duration_milliseconds
- istio_request_bytes
- istio_response_bytes
- istio_tcp_connections_opened_total
```

#### Distributed Tracing
```yaml
# Istio automatically injects trace headers
# Configure sampling rate
apiVersion: install.istio.io/v1alpha1
kind: IstioOperator
spec:
  meshConfig:
    enableTracing: true
    defaultConfig:
      tracing:
        sampling: 10.0  # 10% sampling
        zipkin:
          address: jaeger-collector:9411
```

#### Access Logs
```yaml
# Enable access logs
apiVersion: telemetry.istio.io/v1alpha1
kind: Telemetry
metadata:
  name: access-logging
  namespace: production
spec:
  accessLogging:
  - providers:
    - name: envoy
    filter:
      expression: response.code >= 400
```

### Gateway Configuration

#### Istio Gateway (Ingress)
```yaml
apiVersion: networking.istio.io/v1beta1
kind: Gateway
metadata:
  name: production-gateway
  namespace: production
spec:
  selector:
    istio: ingressgateway
  servers:
  - port:
      number: 443
      name: https
      protocol: HTTPS
    tls:
      mode: SIMPLE
      credentialName: tls-cert
    hosts:
    - "api.example.com"
  - port:
      number: 80
      name: http
      protocol: HTTP
    hosts:
    - "api.example.com"
    tls:
      httpsRedirect: true

---
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: api-routes
spec:
  hosts:
  - "api.example.com"
  gateways:
  - production-gateway
  http:
  - match:
    - uri:
        prefix: /orders
    route:
    - destination:
        host: order-service
        port:
          number: 8080
  - match:
    - uri:
        prefix: /users
    route:
    - destination:
        host: user-service
        port:
          number: 8080
```

## Production Checklist
- [ ] Service mesh installed (Istio or Linkerd)
- [ ] Sidecar injection enabled for production namespace
- [ ] mTLS enforced for all service-to-service communication
- [ ] Authorization policies defined for critical services
- [ ] Traffic management rules configured
- [ ] Retry and timeout policies set
- [ ] Circuit breakers configured
- [ ] Rate limiting enabled at gateway
- [ ] Distributed tracing configured
- [ ] Metrics exported to Prometheus
- [ ] Access logs enabled
- [ ] Gateway configured with TLS
- [ ] Canary deployment strategy defined

## Anti-Patterns to Avoid
- ❌ No mTLS (insecure service communication)
- ❌ Overly permissive authorization policies
- ❌ No retry limits (retry storms)
- ❌ Missing circuit breakers (cascading failures)
- ❌ No rate limiting (resource exhaustion)
- ❌ 100% traffic sampling (performance impact)
- ❌ Complex routing rules (hard to debug)
- ❌ No monitoring of mesh control plane
- ❌ Sidecar injection on all namespaces (unnecessary overhead)
- ❌ Ignoring mesh version upgrades

## Integration with Project Architecture

### Service Mesh vs Dapr
```yaml
# Use both for complementary capabilities

Service Mesh (Istio):
- Traffic management (routing, load balancing)
- Security (mTLS, authorization)
- Observability (metrics, tracing, logs)
- Network-level concerns

Dapr:
- State management
- Pub/Sub messaging
- Service invocation (with service discovery)
- Bindings and actors
- Application-level concerns

# Recommended: Use Dapr for application logic, Istio for network policies
```

### Deployment Pattern
```yaml
# Pod with both Istio sidecar and Dapr sidecar
apiVersion: apps/v1
kind: Deployment
metadata:
  name: order-service
spec:
  template:
    metadata:
      annotations:
        # Dapr sidecar
        dapr.io/enabled: "true"
        dapr.io/app-id: "order-service"
        dapr.io/app-port: "8080"
        # Istio sidecar (automatic via namespace label)
    spec:
      containers:
      - name: order-service
        image: order-service:1.0.0
        ports:
        - containerPort: 8080
```

### Performance Considerations
- **Latency overhead**: 1-3ms per request (sidecar proxy)
- **Memory overhead**: 50-100MB per sidecar
- **CPU overhead**: Minimal (<5% typically)
- **Optimization**: Use HTTP/2, connection pooling, keep-alive

# Dapr Building Blocks Integration

## Capabilities
- Service-to-service invocation
- State management abstraction
- Pub/Sub messaging patterns
- Input/Output bindings
- Actors pattern implementation
- Secrets management
- Configuration management
- Observability integration
- Resiliency policies

## Analysis
Dapr (Distributed Application Runtime) provides portable, event-driven runtime capabilities that abstract infrastructure complexity from application code. This skill ensures microservices leverage Dapr's building blocks to achieve cloud-agnostic, production-grade distributed system patterns without vendor lock-in. Service invocation provides automatic service discovery, load balancing, and retries. State management abstracts databases, enabling seamless migration between Redis, PostgreSQL, CosmosDB, or DynamoDB. Pub/Sub decouples services through message brokers while maintaining portability across Kafka, Redis, RabbitMQ, or cloud-native solutions. Bindings enable event-driven triggers from external systems without custom integration code. This abstraction layer dramatically reduces operational complexity while maintaining flexibility.

## Implementation Guidelines

### Service Invocation
```yaml
# Dapr sidecar handles service discovery and retries
# Application code remains simple
GET http://localhost:3500/v1.0/invoke/order-service/method/orders/123

# Benefits:
# - Automatic service discovery (no hardcoded URLs)
# - Built-in retries and circuit breaking
# - mTLS encryption (zero-trust)
# - Distributed tracing integration
```

### State Management
```yaml
# Component definition (portable across backends)
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
spec:
  type: state.redis  # or postgresql, cosmosdb, dynamodb
  version: v1
  metadata:
  - name: redisHost
    value: redis-master:6379
  - name: redisPassword
    secretKeyRef:
      name: redis-secret
      key: password

# Application code (backend-agnostic)
POST http://localhost:3500/v1.0/state/statestore
[
  {
    "key": "user:123:preferences",
    "value": {"theme": "dark", "language": "en"}
  }
]
```

### Pub/Sub Messaging
```yaml
# Component definition
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: pubsub
spec:
  type: pubsub.kafka  # or redis, rabbitmq, servicebus
  version: v1
  metadata:
  - name: brokers
    value: kafka-broker:9092
  - name: consumerGroup
    value: order-service-group

# Subscription definition
apiVersion: dapr.io/v2alpha1
kind: Subscription
metadata:
  name: order-created-subscription
spec:
  pubsubname: pubsub
  topic: orders.created
  routes:
    default: /events/order-created
  scopes:
  - notification-service

# Application publishes (backend-agnostic)
POST http://localhost:3500/v1.0/publish/pubsub/orders.created
{
  "orderId": "123",
  "userId": "456",
  "total": 99.99
}
```

### Input Bindings (Event Triggers)
```yaml
# Trigger from external system (S3, Kafka, Cron, etc.)
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: order-queue
spec:
  type: bindings.kafka
  version: v1
  metadata:
  - name: brokers
    value: kafka-broker:9092
  - name: topics
    value: orders
  - name: consumerGroup
    value: order-processor

# Application receives events at endpoint
POST /bindings/order-queue
{
  "data": {"orderId": "123"},
  "metadata": {
    "topic": "orders",
    "partition": "0"
  }
}
```

### Output Bindings (External System Integration)
```yaml
# Send to external system (S3, SendGrid, Twilio, etc.)
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: email-sender
spec:
  type: bindings.smtp
  version: v1
  metadata:
  - name: host
    value: smtp.sendgrid.net
  - name: port
    value: "587"

# Application sends (no SMTP library needed)
POST http://localhost:3500/v1.0/bindings/email-sender
{
  "operation": "create",
  "data": {
    "to": "user@example.com",
    "subject": "Order Confirmation",
    "body": "Your order #123 is confirmed"
  }
}
```

### Secrets Management
```yaml
# Component definition (Kubernetes, Vault, AWS Secrets Manager)
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
spec:
  type: secretstores.kubernetes
  version: v1

# Application retrieves secrets
GET http://localhost:3500/v1.0/secrets/kubernetes-secrets/db-password

# Reference in other components
metadata:
- name: connectionString
  secretKeyRef:
    name: kubernetes-secrets
    key: postgres-connection
```

### Resiliency Policies
```yaml
# Automatic retries, timeouts, circuit breakers
apiVersion: dapr.io/v1alpha1
kind: Resiliency
metadata:
  name: app-resiliency
spec:
  policies:
    retries:
      default:
        policy: constant
        duration: 1s
        maxRetries: 3
    timeouts:
      default: 5s
    circuitBreakers:
      default:
        maxRequests: 5
        timeout: 10s
        trip: consecutiveFailures > 3
  targets:
    apps:
      order-service:
        retry: default
        timeout: default
        circuitBreaker: default
```

## Production Checklist
- [ ] Dapr sidecar injected in all service deployments
- [ ] State store component configured with appropriate backend
- [ ] Pub/Sub component configured for event streaming
- [ ] Subscriptions defined for all event consumers
- [ ] Service invocation used instead of direct HTTP calls
- [ ] Secrets retrieved via Dapr secrets API
- [ ] Resiliency policies defined for critical paths
- [ ] Observability enabled (tracing, metrics, logs)
- [ ] mTLS enabled for service-to-service communication
- [ ] Component scoping configured (namespace isolation)
- [ ] Health checks include Dapr sidecar readiness
- [ ] Resource limits set for Dapr sidecars
- [ ] Dapr dashboard deployed for debugging (non-prod)

## Anti-Patterns to Avoid
- ❌ Direct database connections (bypasses state abstraction)
- ❌ Hardcoded service URLs (defeats service invocation)
- ❌ Custom retry logic (Dapr provides this)
- ❌ Direct message broker clients (use Pub/Sub API)
- ❌ Secrets in environment variables (use secrets API)
- ❌ Synchronous request chains (use async pub/sub)
- ❌ Ignoring Dapr health endpoints (causes traffic routing issues)
- ❌ Not setting component scopes (security risk)
- ❌ Disabling mTLS in production (security vulnerability)
- ❌ Using Dapr for everything (use for distributed concerns only)

## Integration with Project Architecture

### Microservices Communication Pattern
```
User Service → Dapr Sidecar → Service Invocation → Dapr Sidecar → Order Service
                    ↓                                      ↓
              State Store (Redis)                   State Store (Redis)
                    ↓                                      ↓
              Pub/Sub (Kafka) ← Event: user.updated → Pub/Sub (Kafka)
```

### Event-Driven Flow
```
1. Order Service publishes "order.created" event via Dapr Pub/Sub
2. Dapr routes event to Kafka topic
3. Notification Service subscribes to "order.created" via Dapr
4. Dapr delivers event to /events/order-created endpoint
5. Notification Service sends email via Dapr output binding
```

### State Management Strategy
- **User preferences**: Dapr state store (Redis for speed)
- **Order history**: Dapr state store (PostgreSQL for durability)
- **Session data**: Dapr state store (Redis with TTL)
- **Analytics aggregates**: Direct database (bulk operations)

### Deployment Configuration
```yaml
# Deployment with Dapr sidecar
apiVersion: apps/v1
kind: Deployment
metadata:
  name: order-service
spec:
  template:
    metadata:
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "order-service"
        dapr.io/app-port: "8080"
        dapr.io/enable-api-logging: "true"
        dapr.io/log-level: "info"
        dapr.io/sidecar-cpu-limit: "500m"
        dapr.io/sidecar-memory-limit: "512Mi"
        dapr.io/sidecar-cpu-request: "100m"
        dapr.io/sidecar-memory-request: "128Mi"
```

## Performance Considerations
- **Sidecar overhead**: ~50-100ms latency, 50-100MB memory per pod
- **State operations**: Single-digit millisecond overhead
- **Pub/Sub**: Minimal overhead (async, non-blocking)
- **Service invocation**: 2-5ms overhead vs direct HTTP
- **Optimization**: Use bulk state operations, batch pub/sub messages

## Migration Path
1. **Phase 1**: Add Dapr sidecars (no code changes)
2. **Phase 2**: Migrate service-to-service calls to Dapr invocation
3. **Phase 3**: Migrate state management to Dapr state store
4. **Phase 4**: Migrate messaging to Dapr pub/sub
5. **Phase 5**: Add bindings for external integrations
6. **Phase 6**: Enable mTLS and resiliency policies

## Troubleshooting
- **Sidecar not injecting**: Check annotations, Dapr operator logs
- **Component not loading**: Verify YAML syntax, check Dapr logs
- **State operations failing**: Check backend connectivity, credentials
- **Pub/Sub not delivering**: Verify subscription scopes, topic names
- **High latency**: Profile with Dapr tracing, check resiliency policies

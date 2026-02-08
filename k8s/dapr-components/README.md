# Dapr Components Configuration
# Phase V Cloud-Native Todo Chatbot

This directory contains Dapr component configurations for the cloud-native todo chatbot system.

## Components Overview

### 1. Pub/Sub Components

#### Local Development (`pubsub-redpanda-local.yaml`)
- **Type**: `pubsub.kafka`
- **Broker**: Local Redpanda (Docker Compose)
- **Connection**: `redpanda:9092` (no authentication)
- **Topics**: Auto-created with 3 partitions, replication factor 1
- **Use Case**: Minikube and local development

#### Cloud Production (`pubsub-redpanda-cloud.yaml`)
- **Type**: `pubsub.kafka`
- **Broker**: Redpanda Cloud
- **Connection**: TLS + SASL/SCRAM authentication
- **Topics**: Pre-created with 6 partitions, replication factor 3
- **Use Case**: Production deployments (Oracle Cloud, AKS, GKE)

**Topics**:
- `task-events`: Task lifecycle events (created, updated, completed, deleted)
- `reminder-events`: Reminder scheduling and delivery events
- `recurring-task-events`: Recurring task instance creation events

**Subscriptions**:
- `task-events-subscription`: Consumed by Notification Service, Audit Log Service
- `reminder-events-subscription`: Consumed by Audit Log Service
- `recurring-task-events-subscription`: Consumed by Notification Service, Audit Log Service

### 2. State Store Component (`statestore-redis.yaml`)

- **Type**: `state.redis`
- **Connection**: Redis 7+ (local or cloud)
- **Use Cases**:
  - Idempotency keys (7-day TTL)
  - Session management (1-hour TTL)
  - Caching (5-minute TTL)
  - Distributed locking

**Key Patterns**:
- `processed_events:{service}:{event_id}`: Event deduplication
- `session:{session_id}`: User session state
- `cache:{resource_type}:{resource_id}`: Query result caching

### 3. Secrets Component (`secrets.yaml`)

- **Type**: `secretstores.kubernetes`
- **Storage**: Kubernetes Secrets
- **Secrets**:
  - `app-secrets`: Shared application secrets
  - `chat-api-secrets`: Chat API specific secrets
  - `notification-service-secrets`: Notification service secrets
  - `database-secrets`: Database credentials
  - `redis-credentials`: Redis password
  - `redpanda-credentials`: Redpanda Cloud credentials

## Deployment

### Local Development (Minikube)

```bash
# Apply local Dapr components
kubectl apply -f pubsub-redpanda-local.yaml
kubectl apply -f statestore-redis.yaml
kubectl apply -f secrets.yaml

# Verify components
kubectl get components
kubectl get subscriptions
```

### Cloud Production

```bash
# Create secrets first
kubectl create secret generic redpanda-credentials \
  --from-literal=username=<your-username> \
  --from-literal=password=<your-password>

kubectl create secret generic redis-credentials \
  --from-literal=password=<your-redis-password>

# Apply cloud Dapr components
kubectl apply -f pubsub-redpanda-cloud.yaml
kubectl apply -f statestore-redis.yaml
kubectl apply -f secrets.yaml

# Verify components
kubectl get components
kubectl get subscriptions
```

## Configuration

### Environment-Specific Configuration

Use Helm values to switch between local and cloud configurations:

**Local (Minikube)**:
```yaml
# values.yaml
dapr:
  pubsub:
    component: pubsub-redpanda-local.yaml
  statestore:
    redisHost: redis:6379
```

**Cloud (Production)**:
```yaml
# values-cloud.yaml
dapr:
  pubsub:
    component: pubsub-redpanda-cloud.yaml
  statestore:
    redisHost: <cloud-redis-endpoint>:6380
    enableTLS: true
```

### Secrets Management

**Development**:
```bash
# Create secrets from literals
kubectl create secret generic app-secrets \
  --from-literal=jwt-secret-key=dev-secret \
  --from-literal=anthropic-api-key=sk-ant-...
```

**Production**:
```bash
# Use cloud provider secret management
# Azure Key Vault
az keyvault secret set --vault-name <vault> --name jwt-secret-key --value <value>

# AWS Secrets Manager
aws secretsmanager create-secret --name jwt-secret-key --secret-string <value>

# GCP Secret Manager
gcloud secrets create jwt-secret-key --data-file=<file>
```

## Testing Components

### Test Pub/Sub

```bash
# Publish test event
dapr publish --publish-app-id chat-api \
  --pubsub redpanda-pubsub \
  --topic task-events \
  --data '{"eventId":"test-123","eventType":"task.created","data":{}}'

# Subscribe to topic
dapr subscribe --app-id test-consumer \
  --pubsub redpanda-pubsub \
  --topic task-events
```

### Test State Store

```bash
# Save state
dapr invoke --app-id chat-api \
  --method /v1.0/state/statestore \
  --data '{"key":"test-key","value":"test-value"}'

# Get state
dapr invoke --app-id chat-api \
  --method /v1.0/state/statestore/test-key
```

### Test Secrets

```bash
# Get secret
dapr invoke --app-id chat-api \
  --method /v1.0/secrets/kubernetes-secrets/jwt-secret-key
```

## Troubleshooting

### Component not loading

```bash
# Check component status
kubectl get component <component-name> -o yaml

# Check Dapr sidecar logs
kubectl logs <pod-name> -c daprd

# Verify component configuration
dapr components -k
```

### Pub/Sub not working

```bash
# Check Kafka connection
kubectl exec -it <pod-name> -- curl http://localhost:3500/v1.0/metadata

# Verify topics exist
docker exec -it redpanda-local rpk topic list

# Check subscription configuration
kubectl get subscription -o yaml
```

### State Store connection issues

```bash
# Test Redis connection
kubectl exec -it <redis-pod> -- redis-cli PING

# Check Dapr state store
kubectl logs <pod-name> -c daprd | grep state
```

### Secrets not accessible

```bash
# Verify secret exists
kubectl get secret app-secrets -o yaml

# Check secret permissions
kubectl auth can-i get secrets --as=system:serviceaccount:default:default

# Test secret access
kubectl exec -it <pod-name> -- env | grep SECRET
```

## Best Practices

1. **Use separate components for local and cloud**: Avoid hardcoding environment-specific values
2. **Enable TLS in production**: Always use TLS for cloud Redis and Kafka
3. **Rotate secrets regularly**: Use automated secret rotation in production
4. **Monitor component health**: Set up alerts for component failures
5. **Use scopes to limit access**: Apply component scopes to restrict service access
6. **Enable idempotency**: Use state store for event deduplication
7. **Set appropriate TTLs**: Configure TTLs based on data retention requirements
8. **Test components in isolation**: Verify each component before deploying services

## Component Versions

- Dapr: 1.12+
- Kafka (Redpanda): v23.3.5+
- Redis: 7.2+
- Kubernetes: 1.28+

## References

- [Dapr Pub/Sub Documentation](https://docs.dapr.io/developing-applications/building-blocks/pubsub/)
- [Dapr State Store Documentation](https://docs.dapr.io/developing-applications/building-blocks/state-management/)
- [Dapr Secrets Documentation](https://docs.dapr.io/developing-applications/building-blocks/secrets/)
- [Redpanda Documentation](https://docs.redpanda.com/)
- [Redis Documentation](https://redis.io/docs/)

# Dapr Mastery

## Capabilities
- Pub/Sub abstraction for event-driven messaging
- State management with pluggable backends
- Jobs API for scheduled task execution
- Secrets API for secure credential management

## Analysis
Dapr (Distributed Application Runtime) provides portable, event-driven runtime capabilities that abstract infrastructure complexity from application code. This skill focuses on the four essential Dapr building blocks that enable production-grade microservices without vendor lock-in. Pub/Sub abstraction decouples services through message brokers while maintaining portability across Kafka, Redis, RabbitMQ, or cloud-native solutions. State management abstracts databases, enabling seamless migration between Redis, PostgreSQL, CosmosDB, or DynamoDB without code changes. Jobs API provides reliable scheduled task execution with automatic retries and failure handling. Secrets API centralizes credential management, integrating with Kubernetes Secrets, HashiCorp Vault, or cloud secret managers. These capabilities dramatically reduce operational complexity while maintaining flexibility and portability.

## Implementation Guidelines

### Pub/Sub Abstraction

#### Component Configuration
```yaml
# Kafka Pub/Sub Component
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: pubsub
  namespace: production
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  - name: brokers
    value: "kafka-broker-0:9092,kafka-broker-1:9092,kafka-broker-2:9092"
  - name: consumerGroup
    value: "order-service-group"
  - name: clientId
    value: "order-service"
  - name: authType
    value: "none"
  - name: maxMessageBytes
    value: "1048576"
  - name: consumeRetryInterval
    value: "200ms"
scopes:
- order-service
- payment-service
- notification-service
```

#### Publishing Events
```python
from dapr.clients import DaprClient
import json

# Publish event via Dapr
def publish_order_created(order_id: str, user_id: str, total: float):
    with DaprClient() as client:
        event_data = {
            "eventId": str(uuid.uuid4()),
            "eventType": "orders.order.created.v1",
            "eventTime": datetime.utcnow().isoformat(),
            "source": "order-service",
            "data": {
                "orderId": order_id,
                "userId": user_id,
                "total": total
            },
            "metadata": {
                "correlationId": get_correlation_id()
            }
        }

        # Publish to topic
        client.publish_event(
            pubsub_name="pubsub",
            topic_name="orders.order.created",
            data=json.dumps(event_data),
            data_content_type="application/json"
        )

        logger.info("order_event_published", order_id=order_id)
```

#### Subscribing to Events
```yaml
# Subscription Configuration
apiVersion: dapr.io/v2alpha1
kind: Subscription
metadata:
  name: order-created-subscription
  namespace: production
spec:
  pubsubname: pubsub
  topic: orders.order.created
  routes:
    default: /events/order-created
  scopes:
  - payment-service
  - notification-service
  deadLetterTopic: orders.order.created.dlq
  bulkSubscribe:
    enabled: true
    maxMessagesCount: 100
    maxAwaitDurationMs: 1000
```

#### Event Handler
```python
from fastapi import FastAPI, Request
from dapr.ext.fastapi import DaprApp

app = FastAPI()
dapr_app = DaprApp(app)

@dapr_app.subscribe(pubsub="pubsub", topic="orders.order.created")
async def handle_order_created(event: dict):
    """Handle order created event"""
    try:
        data = event.get("data", {})
        order_id = data.get("orderId")
        user_id = data.get("userId")

        logger.info(
            "processing_order_event",
            order_id=order_id,
            user_id=user_id
        )

        # Process payment
        await process_payment(order_id, user_id)

        # Publish success event
        await publish_payment_completed(order_id)

        return {"success": True}

    except Exception as e:
        logger.error(
            "order_event_processing_failed",
            order_id=order_id,
            error=str(e)
        )
        # Event will be retried or sent to DLQ
        raise
```

### State Management

#### State Store Component
```yaml
# Redis State Store
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: production
spec:
  type: state.redis
  version: v1
  metadata:
  - name: redisHost
    value: redis-master:6379
  - name: redisPassword
    secretKeyRef:
      name: redis-secret
      key: password
  - name: enableTLS
    value: "true"
  - name: maxRetries
    value: "3"
  - name: maxRetryBackoff
    value: "2s"
scopes:
- order-service
- user-service
```

#### Saving State
```python
from dapr.clients import DaprClient

# Save state with TTL
def save_user_session(user_id: str, session_data: dict):
    with DaprClient() as client:
        client.save_state(
            store_name="statestore",
            key=f"session:{user_id}",
            value=json.dumps(session_data),
            state_metadata={
                "ttlInSeconds": "3600"  # 1 hour TTL
            }
        )

# Save multiple states (transactional)
def save_order_state(order_id: str, order_data: dict, items: list):
    with DaprClient() as client:
        states = [
            {
                "key": f"order:{order_id}",
                "value": json.dumps(order_data)
            },
            {
                "key": f"order:{order_id}:items",
                "value": json.dumps(items)
            }
        ]

        client.save_bulk_state(
            store_name="statestore",
            states=states
        )
```

#### Retrieving State
```python
# Get state
def get_user_session(user_id: str) -> dict:
    with DaprClient() as client:
        state = client.get_state(
            store_name="statestore",
            key=f"session:{user_id}"
        )

        if state.data:
            return json.loads(state.data)
        return None

# Get multiple states
def get_order_details(order_id: str) -> dict:
    with DaprClient() as client:
        keys = [
            f"order:{order_id}",
            f"order:{order_id}:items"
        ]

        states = client.get_bulk_state(
            store_name="statestore",
            keys=keys
        )

        result = {}
        for item in states.items:
            if item.data:
                result[item.key] = json.loads(item.data)

        return result
```

#### State Transactions
```python
# Transactional state operations
def transfer_inventory(from_warehouse: str, to_warehouse: str, item_id: str, quantity: int):
    with DaprClient() as client:
        operations = [
            {
                "operation": "upsert",
                "request": {
                    "key": f"inventory:{from_warehouse}:{item_id}",
                    "value": json.dumps({"quantity": -quantity})
                }
            },
            {
                "operation": "upsert",
                "request": {
                    "key": f"inventory:{to_warehouse}:{item_id}",
                    "value": json.dumps({"quantity": quantity})
                }
            }
        ]

        # Execute as transaction (all or nothing)
        client.execute_state_transaction(
            store_name="statestore",
            operations=operations
        )
```

### Jobs API Scheduling

#### Jobs Component
```yaml
# Jobs API Component (using Dapr Jobs)
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: jobs
  namespace: production
spec:
  type: jobs.postgresql
  version: v1
  metadata:
  - name: connectionString
    secretKeyRef:
      name: postgres-credentials
      key: connection_string
```

#### Scheduling Jobs
```python
from dapr.clients import DaprClient

# Schedule a one-time job
def schedule_order_reminder(order_id: str, user_id: str, delay_minutes: int):
    with DaprClient() as client:
        schedule_time = datetime.utcnow() + timedelta(minutes=delay_minutes)

        job = {
            "name": f"order-reminder-{order_id}",
            "schedule": schedule_time.isoformat(),
            "data": {
                "orderId": order_id,
                "userId": user_id,
                "type": "reminder"
            },
            "repeats": 0,  # One-time job
            "dueTime": schedule_time.isoformat()
        }

        client.schedule_job(
            job_name=job["name"],
            schedule=job["schedule"],
            data=json.dumps(job["data"])
        )

# Schedule recurring job (cron-style)
def schedule_daily_report():
    with DaprClient() as client:
        job = {
            "name": "daily-sales-report",
            "schedule": "@daily",  # Cron expression
            "data": {
                "reportType": "sales",
                "recipients": ["team@example.com"]
            },
            "repeats": -1  # Infinite repeats
        }

        client.schedule_job(
            job_name=job["name"],
            schedule=job["schedule"],
            data=json.dumps(job["data"])
        )
```

#### Job Handler
```python
from fastapi import FastAPI, Request

app = FastAPI()

@app.post("/jobs/order-reminder")
async def handle_order_reminder(request: Request):
    """Handle scheduled order reminder job"""
    job_data = await request.json()

    order_id = job_data.get("orderId")
    user_id = job_data.get("userId")

    logger.info("processing_scheduled_job", order_id=order_id)

    # Send reminder notification
    await send_order_reminder(user_id, order_id)

    return {"success": True}

@app.post("/jobs/daily-report")
async def handle_daily_report(request: Request):
    """Handle daily report generation job"""
    job_data = await request.json()

    report_type = job_data.get("reportType")
    recipients = job_data.get("recipients", [])

    logger.info("generating_daily_report", report_type=report_type)

    # Generate and send report
    report = await generate_sales_report()
    await send_report_email(recipients, report)

    return {"success": True}
```

### Secrets API Usage

#### Secrets Component
```yaml
# Kubernetes Secrets Store
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
  namespace: production
spec:
  type: secretstores.kubernetes
  version: v1
  metadata: []

---
# HashiCorp Vault Secrets Store
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: vault-secrets
  namespace: production
spec:
  type: secretstores.hashicorp.vault
  version: v1
  metadata:
  - name: vaultAddr
    value: "https://vault.example.com:8200"
  - name: vaultToken
    secretKeyRef:
      name: vault-token
      key: token
  - name: vaultKVPrefix
    value: "secret"
  - name: vaultKVUsePrefix
    value: "true"
```

#### Retrieving Secrets
```python
from dapr.clients import DaprClient

# Get single secret
def get_database_password() -> str:
    with DaprClient() as client:
        secret = client.get_secret(
            store_name="kubernetes-secrets",
            key="postgres-credentials",
            metadata={"namespace": "production"}
        )

        return secret.secrets.get("password")

# Get multiple secrets
def get_api_credentials() -> dict:
    with DaprClient() as client:
        secrets = client.get_bulk_secret(
            store_name="vault-secrets"
        )

        return {
            "api_key": secrets.secrets.get("api-key"),
            "api_secret": secrets.secrets.get("api-secret")
        }
```

#### Using Secrets in Components
```yaml
# Reference secrets in other Dapr components
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
spec:
  type: state.postgresql
  version: v1
  metadata:
  - name: connectionString
    secretKeyRef:
      name: postgres-credentials
      key: connection_string
  auth:
    secretStore: kubernetes-secrets
```

#### Application Configuration
```python
# Initialize app with secrets from Dapr
from dapr.clients import DaprClient

def initialize_app():
    with DaprClient() as client:
        # Get database credentials
        db_secret = client.get_secret(
            store_name="kubernetes-secrets",
            key="postgres-credentials"
        )

        # Get API keys
        api_secret = client.get_secret(
            store_name="vault-secrets",
            key="external-api-keys"
        )

        # Configure application
        app.config.update({
            "DATABASE_URL": db_secret.secrets.get("connection_string"),
            "API_KEY": api_secret.secrets.get("api_key"),
            "API_SECRET": api_secret.secrets.get("api_secret")
        })

        logger.info("app_initialized_with_secrets")
```

## Production Checklist
- [ ] Dapr sidecar injected in all service deployments
- [ ] Pub/Sub component configured with appropriate broker
- [ ] Subscriptions defined for all event consumers
- [ ] Dead letter topics configured for failed events
- [ ] State store component configured with appropriate backend
- [ ] State TTL configured for temporary data
- [ ] Jobs component configured for scheduled tasks
- [ ] Job handlers implemented and tested
- [ ] Secrets store component configured
- [ ] Secrets referenced in components (not hardcoded)
- [ ] Component scoping configured (namespace isolation)
- [ ] Resiliency policies defined for critical paths
- [ ] Observability enabled (tracing, metrics, logs)
- [ ] Health checks include Dapr sidecar readiness

## Anti-Patterns to Avoid
- ❌ Direct message broker clients (bypasses Dapr abstraction)
- ❌ Direct database connections for state (defeats portability)
- ❌ Hardcoded secrets in code or environment variables
- ❌ No dead letter topics (lost failed events)
- ❌ No state TTL (unbounded storage growth)
- ❌ Synchronous pub/sub (defeats async benefits)
- ❌ Not using component scoping (security risk)
- ❌ Ignoring Dapr health endpoints (traffic routing issues)
- ❌ No retry policies (transient failures cause data loss)
- ❌ Using Dapr for everything (use for distributed concerns only)

## Integration with Project Architecture

### Event-Driven Flow with Dapr
```
Order Service → Dapr Pub/Sub → Kafka Topic: orders.order.created
                                        ↓
                    ┌───────────────────┼───────────────────┐
                    ↓                   ↓                   ↓
            Payment Service     Inventory Service   Notification Service
                    ↓                   ↓                   ↓
            Dapr State Store    Dapr State Store    Dapr Secrets API
                    ↓                   ↓                   ↓
            Redis (cache)       PostgreSQL          Vault (API keys)
```

### Microservices Communication Pattern
```yaml
# Service-to-service via Dapr
# Instead of: http://payment-service:8080/process
# Use: http://localhost:3500/v1.0/invoke/payment-service/method/process

# Benefits:
# - Automatic service discovery
# - Built-in retries and circuit breaking
# - mTLS encryption
# - Distributed tracing
```

### State Management Strategy
```yaml
# Use appropriate state store per use case
User Sessions: Redis (fast, TTL support)
Order Data: PostgreSQL (durability, transactions)
Cache: Redis (fast, TTL support)
Analytics: Direct database (bulk operations)
```

### Jobs Scheduling Patterns
```yaml
# One-time jobs
- Order reminders (15 minutes after creation)
- Payment retry (after initial failure)
- Session cleanup (after expiration)

# Recurring jobs
- Daily sales reports (@daily)
- Hourly metrics aggregation (@hourly)
- Weekly backup verification (@weekly)
```

## Performance Considerations
- **Sidecar overhead**: ~50-100ms latency, 50-100MB memory per pod
- **State operations**: Single-digit millisecond overhead
- **Pub/Sub**: Minimal overhead (async, non-blocking)
- **Secrets**: Cached after first retrieval (no repeated calls)
- **Optimization**: Use bulk operations, batch pub/sub messages

## Migration Path
1. **Phase 1**: Add Dapr sidecars (no code changes)
2. **Phase 2**: Migrate pub/sub to Dapr
3. **Phase 3**: Migrate state management to Dapr
4. **Phase 4**: Migrate secrets to Dapr Secrets API
5. **Phase 5**: Add Jobs API for scheduled tasks
6. **Phase 6**: Enable mTLS and resiliency policies

## Troubleshooting
- **Sidecar not injecting**: Check annotations, Dapr operator logs
- **Component not loading**: Verify YAML syntax, check Dapr logs
- **State operations failing**: Check backend connectivity, credentials
- **Pub/Sub not delivering**: Verify subscription scopes, topic names
- **Jobs not executing**: Check Jobs component configuration, handler endpoints
- **Secrets not accessible**: Verify secret store configuration, permissions

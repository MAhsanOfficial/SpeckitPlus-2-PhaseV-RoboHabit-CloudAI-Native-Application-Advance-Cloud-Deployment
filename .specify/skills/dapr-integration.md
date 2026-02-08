# Skill: Dapr Integration

**Domain**: Distributed Application Runtime
**Complexity**: Advanced
**Prerequisites**: Kubernetes fundamentals, Microservices architecture
**Related Skills**: EventModeling, KafkaEventStreaming, ObservabilitySetup

## Description

Dapr Integration is the discipline of leveraging Dapr (Distributed Application Runtime) building blocks to abstract infrastructure concerns from application code. This skill encompasses Pub/Sub messaging, state management, service invocation, secrets management, and configuration management through Dapr APIs.

## Core Capabilities

### 1. Dapr Pub/Sub Integration

**Objective**: Publish and subscribe to events using Dapr Pub/Sub API with complete infrastructure abstraction.

**Architecture**:
```
Application Code → Dapr Sidecar → Pub/Sub Component → Kafka/Redpanda
```

**Component Configuration** (Kafka/Redpanda):
```yaml
# dapr/components/pubsub-kafka.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
  namespace: default
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  - name: brokers
    value: "redpanda:9092"  # Local: redpanda:9092, Cloud: redpanda.cloud:9092
  - name: authType
    value: "none"  # Local: none, Cloud: sasl
  - name: saslUsername
    secretKeyRef:
      name: kafka-secrets
      key: username
  - name: saslPassword
    secretKeyRef:
      name: kafka-secrets
      key: password
  - name: consumerGroup
    value: "habit-tracker-group"
  - name: clientId
    value: "habit-tracker-service"
  - name: maxMessageBytes
    value: "1048576"  # 1MB
  - name: version
    value: "2.8.0"
```

**Publishing Events** (Python/FastAPI):
```python
from dapr.clients import DaprClient
from dapr.ext.fastapi import DaprApp
import json
from datetime import datetime, timezone
import uuid

class EventPublisher:
    def __init__(self, pubsub_name: str = "kafka-pubsub"):
        self.pubsub_name = pubsub_name
        self.dapr_client = DaprClient()

    async def publish_event(
        self,
        topic: str,
        event_type: str,
        aggregate_id: str,
        payload: dict,
        user_id: str,
        correlation_id: str = None
    ):
        """Publish event via Dapr Pub/Sub"""
        event = {
            "eventId": str(uuid.uuid4()),
            "eventType": event_type,
            "eventVersion": "1.0.0",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlationId": correlation_id or str(uuid.uuid4()),
            "aggregateId": aggregate_id,
            "userId": user_id,
            "payload": payload,
            "metadata": {
                "source": "habit-service",
                "environment": "production"
            }
        }

        # Publish via Dapr (infrastructure-agnostic)
        await self.dapr_client.publish_event(
            pubsub_name=self.pubsub_name,
            topic_name=topic,
            data=json.dumps(event),
            data_content_type="application/json",
            metadata={
                "partitionKey": aggregate_id  # Ensure ordering per aggregate
            }
        )

        return event["eventId"]

# Usage
publisher = EventPublisher()
await publisher.publish_event(
    topic="habit-events",
    event_type="habit.completed.v1",
    aggregate_id="habit-123",
    payload={"completedAt": "2026-02-01T12:00:00Z"},
    user_id="user-456"
)
```

**Subscribing to Events** (Declarative):
```yaml
# dapr/subscriptions/habit-subscriptions.yaml
apiVersion: dapr.io/v2alpha1
kind: Subscription
metadata:
  name: habit-completed-subscription
  namespace: default
spec:
  pubsubname: kafka-pubsub
  topic: habit-events
  routes:
    rules:
    - match: event.type == "habit.completed.v1"
      path: /events/habit-completed
    - match: event.type == "habit.updated.v1"
      path: /events/habit-updated
    default: /events/default
  deadLetterTopic: habit-events-dlq
  bulkSubscribe:
    enabled: true
    maxMessagesCount: 100
    maxAwaitDurationMs: 1000
```

**Event Handler** (FastAPI):
```python
from fastapi import FastAPI, Request
from dapr.ext.fastapi import DaprApp
import logging

app = FastAPI()
dapr_app = DaprApp(app)

logger = logging.getLogger(__name__)

@dapr_app.subscribe(pubsub="kafka-pubsub", topic="habit-events")
async def handle_habit_event(event: dict):
    """Handle habit events via Dapr subscription"""
    event_type = event.get("eventType")

    logger.info(f"Received event: {event_type}", extra={
        "eventId": event.get("eventId"),
        "correlationId": event.get("correlationId")
    })

    try:
        if event_type == "habit.completed.v1":
            await handle_habit_completed(event)
        elif event_type == "habit.updated.v1":
            await handle_habit_updated(event)
        else:
            logger.warning(f"Unknown event type: {event_type}")
            return {"status": "ignored"}

        return {"status": "success"}
    except Exception as e:
        logger.error(f"Error processing event: {e}", exc_info=True)
        # Return error to trigger retry or DLQ
        return {"status": "retry"}

async def handle_habit_completed(event: dict):
    """Process habit completion event"""
    habit_id = event["aggregateId"]
    user_id = event["userId"]
    completed_at = event["payload"]["completedAt"]

    # Update analytics, send notifications, etc.
    await update_streak_analytics(habit_id, user_id, completed_at)
    await send_completion_notification(user_id, habit_id)
```

### 2. Dapr State Management

**Objective**: Store and retrieve state using Dapr State API with pluggable backends.

**Component Configuration** (Redis):
```yaml
# dapr/components/statestore-redis.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: default
spec:
  type: state.redis
  version: v1
  metadata:
  - name: redisHost
    value: "redis:6379"  # Local: redis:6379, Cloud: managed-redis.cloud:6379
  - name: redisPassword
    secretKeyRef:
      name: redis-secrets
      key: password
  - name: enableTLS
    value: "false"  # Local: false, Cloud: true
  - name: actorStateStore
    value: "true"
  - name: ttlInSeconds
    value: "3600"  # Default TTL: 1 hour
```

**State Operations** (Python):
```python
from dapr.clients import DaprClient
from typing import Optional, List
import json

class StateManager:
    def __init__(self, store_name: str = "statestore"):
        self.store_name = store_name
        self.dapr_client = DaprClient()

    async def save_state(self, key: str, value: dict, ttl: int = None):
        """Save state with optional TTL"""
        metadata = {}
        if ttl:
            metadata["ttlInSeconds"] = str(ttl)

        await self.dapr_client.save_state(
            store_name=self.store_name,
            key=key,
            value=json.dumps(value),
            state_metadata=metadata
        )

    async def get_state(self, key: str) -> Optional[dict]:
        """Retrieve state by key"""
        response = await self.dapr_client.get_state(
            store_name=self.store_name,
            key=key
        )

        if response.data:
            return json.loads(response.data)
        return None

    async def delete_state(self, key: str):
        """Delete state by key"""
        await self.dapr_client.delete_state(
            store_name=self.store_name,
            key=key
        )

    async def save_bulk_state(self, states: List[tuple]):
        """Save multiple states atomically"""
        state_items = [
            (key, json.dumps(value))
            for key, value in states
        ]
        await self.dapr_client.save_bulk_state(
            store_name=self.store_name,
            states=state_items
        )

    async def get_bulk_state(self, keys: List[str]) -> dict:
        """Retrieve multiple states"""
        response = await self.dapr_client.get_bulk_state(
            store_name=self.store_name,
            keys=keys
        )

        return {
            item.key: json.loads(item.data) if item.data else None
            for item in response.items
        }

# Usage: Cache user session
state_manager = StateManager()

# Save session with 1-hour TTL
await state_manager.save_state(
    key=f"session:{user_id}",
    value={
        "userId": user_id,
        "lastActivity": datetime.now(timezone.utc).isoformat(),
        "preferences": {"theme": "dark"}
    },
    ttl=3600
)

# Retrieve session
session = await state_manager.get_state(f"session:{user_id}")
```

### 3. Dapr Service Invocation

**Objective**: Invoke services using Dapr Service Invocation API for resilient communication.

**Service Invocation** (Python):
```python
from dapr.clients import DaprClient
from dapr.clients.grpc._response import InvokeMethodResponse
import json

class ServiceInvoker:
    def __init__(self):
        self.dapr_client = DaprClient()

    async def invoke_service(
        self,
        app_id: str,
        method: str,
        data: dict = None,
        http_verb: str = "POST"
    ) -> dict:
        """Invoke another service via Dapr"""
        response: InvokeMethodResponse = await self.dapr_client.invoke_method(
            app_id=app_id,
            method_name=method,
            data=json.dumps(data) if data else None,
            http_verb=http_verb,
            content_type="application/json"
        )

        if response.data:
            return json.loads(response.data)
        return None

# Usage: Call analytics service from habit service
invoker = ServiceInvoker()

# Calculate streak (service-to-service call)
streak_data = await invoker.invoke_service(
    app_id="analytics-service",
    method="calculate-streak",
    data={
        "userId": user_id,
        "habitId": habit_id,
        "date": "2026-02-01"
    },
    http_verb="POST"
)
```

**Service Configuration** (Kubernetes):
```yaml
# k8s/habit-service-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: habit-service
spec:
  replicas: 3
  template:
    metadata:
      labels:
        app: habit-service
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "habit-service"
        dapr.io/app-port: "8000"
        dapr.io/enable-api-logging: "true"
    spec:
      containers:
      - name: habit-service
        image: habit-service:1.0.0
        ports:
        - containerPort: 8000
```

### 4. Dapr Secrets Management

**Objective**: Access secrets securely using Dapr Secrets API.

**Component Configuration** (Kubernetes Secrets):
```yaml
# dapr/components/secretstore-kubernetes.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
  namespace: default
spec:
  type: secretstores.kubernetes
  version: v1
  metadata: []
```

**Accessing Secrets** (Python):
```python
from dapr.clients import DaprClient

class SecretsManager:
    def __init__(self, store_name: str = "kubernetes-secrets"):
        self.store_name = store_name
        self.dapr_client = DaprClient()

    async def get_secret(self, key: str) -> str:
        """Retrieve secret by key"""
        response = await self.dapr_client.get_secret(
            store_name=self.store_name,
            key=key
        )
        return response.secret.get(key)

    async def get_bulk_secrets(self, keys: List[str]) -> dict:
        """Retrieve multiple secrets"""
        secrets = {}
        for key in keys:
            secrets[key] = await self.get_secret(key)
        return secrets

# Usage: Get database credentials
secrets_manager = SecretsManager()

db_password = await secrets_manager.get_secret("database-password")
api_key = await secrets_manager.get_secret("gemini-api-key")
```

### 5. Dapr Configuration Management

**Objective**: Manage application configuration using Dapr Configuration API.

**Component Configuration** (Redis):
```yaml
# dapr/components/configuration-redis.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: appconfig
  namespace: default
spec:
  type: configuration.redis
  version: v1
  metadata:
  - name: redisHost
    value: "redis:6379"
  - name: redisPassword
    secretKeyRef:
      name: redis-secrets
      key: password
```

**Configuration Access** (Python):
```python
from dapr.clients import DaprClient

class ConfigManager:
    def __init__(self, store_name: str = "appconfig"):
        self.store_name = store_name
        self.dapr_client = DaprClient()

    async def get_configuration(self, keys: List[str]) -> dict:
        """Retrieve configuration values"""
        response = await self.dapr_client.get_configuration(
            store_name=self.store_name,
            keys=keys
        )

        return {
            item.key: item.value
            for item in response.items
        }

    async def subscribe_configuration(self, keys: List[str], callback):
        """Subscribe to configuration changes"""
        subscription_id = await self.dapr_client.subscribe_configuration(
            store_name=self.store_name,
            keys=keys,
            handler=callback
        )
        return subscription_id

# Usage: Get feature flags
config_manager = ConfigManager()

config = await config_manager.get_configuration([
    "feature.analytics.enabled",
    "feature.notifications.enabled",
    "limits.max-habits-per-user"
])

analytics_enabled = config.get("feature.analytics.enabled") == "true"
max_habits = int(config.get("limits.max-habits-per-user", "50"))
```

## Validation Criteria

### Dapr Component Configuration
- [ ] All components use secretKeyRef for sensitive data
- [ ] Component names are consistent across environments
- [ ] Metadata includes all required fields
- [ ] Version specified for all components
- [ ] Namespace matches deployment namespace

### Pub/Sub Implementation
- [ ] Events published via Dapr Pub/Sub API (no direct Kafka SDK)
- [ ] Partition keys used for ordering guarantees
- [ ] Dead letter queue configured for failed events
- [ ] Bulk subscribe enabled for high throughput
- [ ] Subscription routes defined declaratively

### State Management
- [ ] State operations use Dapr State API (no direct Redis SDK)
- [ ] TTL configured for temporary state
- [ ] Bulk operations used for multiple keys
- [ ] State keys follow naming convention (e.g., `entity:id`)
- [ ] Concurrency control implemented where needed

### Service Invocation
- [ ] Service calls use Dapr Service Invocation API
- [ ] App IDs match Dapr annotations in deployments
- [ ] HTTP verbs specified correctly
- [ ] Timeouts configured for resilience
- [ ] Retries handled by Dapr policies

### Secrets Management
- [ ] Secrets accessed via Dapr Secrets API
- [ ] No secrets hardcoded in application code
- [ ] Secret store component configured per environment
- [ ] Secrets rotation supported
- [ ] Access logs enabled for audit

## Anti-Patterns to Avoid

### ❌ Direct Infrastructure SDK Usage
```python
# BAD: Using Kafka SDK directly
from kafka import KafkaProducer
producer = KafkaProducer(bootstrap_servers=['kafka:9092'])
producer.send('topic', value=b'message')

# GOOD: Using Dapr Pub/Sub
await dapr_client.publish_event(
    pubsub_name="kafka-pubsub",
    topic_name="topic",
    data="message"
)
```

### ❌ Environment-Specific Code
```python
# BAD: Environment conditionals in code
if os.getenv("ENV") == "production":
    kafka_broker = "prod-kafka:9092"
else:
    kafka_broker = "localhost:9092"

# GOOD: Dapr component handles environment differences
# Application code remains unchanged
await dapr_client.publish_event(
    pubsub_name="kafka-pubsub",  # Same in all environments
    topic_name="topic",
    data="message"
)
```

### ❌ Missing Error Handling
```python
# BAD: No error handling
await dapr_client.publish_event(pubsub_name="kafka-pubsub", topic_name="topic", data="message")

# GOOD: Proper error handling
try:
    await dapr_client.publish_event(
        pubsub_name="kafka-pubsub",
        topic_name="topic",
        data="message"
    )
except Exception as e:
    logger.error(f"Failed to publish event: {e}")
    # Implement retry or fallback logic
```

## References

- [Dapr Documentation](https://docs.dapr.io/)
- [Dapr Python SDK](https://github.com/dapr/python-sdk)
- [Dapr Building Blocks](https://docs.dapr.io/concepts/building-blocks-concept/)
- [Dapr Components](https://docs.dapr.io/reference/components-reference/)

## Related Skills

- **EventModeling**: Designing events published via Dapr Pub/Sub
- **KafkaEventStreaming**: Understanding Kafka concepts abstracted by Dapr
- **ObservabilitySetup**: Tracing Dapr service invocations
- **HelmChartDesign**: Deploying Dapr components via Helm

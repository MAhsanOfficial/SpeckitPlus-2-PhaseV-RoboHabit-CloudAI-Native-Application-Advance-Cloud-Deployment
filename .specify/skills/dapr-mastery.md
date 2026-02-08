# Skill: Dapr Mastery

**Domain**: Distributed Application Runtime
**Complexity**: Expert
**Prerequisites**: Microservices architecture, Kubernetes, Event-driven patterns
**Related Skills**: KafkaAbstraction, EventModeling, AsyncPatterns, CloudDeployment

## Description

Dapr Mastery is the discipline of leveraging Dapr (Distributed Application Runtime) building blocks to build portable, resilient, and observable cloud-native applications. This skill encompasses advanced Pub/Sub patterns, state management strategies, Jobs API scheduling, secrets management, and production-grade Dapr deployments.

## Core Capabilities

### 1. Pub/Sub Abstraction Mastery

**Objective**: Master broker-agnostic event-driven communication patterns.

**Advanced Pub/Sub Patterns**:

#### Pattern 1: Topic Routing with Content-Based Filtering

```yaml
# dapr/subscriptions/habit-subscription.yaml
apiVersion: dapr.io/v2alpha1
kind: Subscription
metadata:
  name: habit-events-subscription
  namespace: production
spec:
  pubsubname: event-bus
  topic: habit-events

  # Route based on event type
  routes:
    rules:
    - match: event.type == "habit.completed.v1"
      path: /events/habit-completed
    - match: event.type == "habit.updated.v1"
      path: /events/habit-updated
    - match: event.type == "habit.deleted.v1"
      path: /events/habit-deleted
    default: /events/default

  # Dead letter queue for failed events
  deadLetterTopic: habit-events-dlq

  # Bulk subscribe for high throughput
  bulkSubscribe:
    enabled: true
    maxMessagesCount: 100
    maxAwaitDurationMs: 1000
```

**Application Handler**:

```python
from fastapi import FastAPI, Request
from dapr.ext.fastapi import DaprApp
import logging

app = FastAPI()
dapr_app = DaprApp(app)
logger = logging.getLogger(__name__)

@dapr_app.subscribe(pubsub="event-bus", topic="habit-events")
async def handle_habit_event(event: dict):
    """Handle habit events with automatic routing"""
    event_type = event.get("type")

    logger.info(f"Received event: {event_type}", extra={
        "event_id": event.get("id"),
        "correlation_id": event.get("correlationId")
    })

    try:
        # Event already routed by Dapr subscription rules
        if event_type == "habit.completed.v1":
            await process_habit_completed(event)
        elif event_type == "habit.updated.v1":
            await process_habit_updated(event)
        elif event_type == "habit.deleted.v1":
            await process_habit_deleted(event)
        else:
            logger.warning(f"Unknown event type: {event_type}")
            return {"status": "ignored"}

        return {"status": "success"}

    except Exception as e:
        logger.error(f"Error processing event: {e}", exc_info=True)
        # Return retry to trigger DLQ after max retries
        return {"status": "retry"}
```

#### Pattern 2: Cloud Events Standard

```python
from dapr.clients import DaprClient
from cloudevents.http import CloudEvent
from cloudevents.conversion import to_structured
import uuid
from datetime import datetime, timezone

async def publish_cloud_event(
    event_type: str,
    source: str,
    data: dict,
    subject: str = None
):
    """Publish CloudEvents-compliant event"""

    # Create CloudEvent
    attributes = {
        "type": event_type,
        "source": source,
        "subject": subject,
        "id": str(uuid.uuid4()),
        "time": datetime.now(timezone.utc).isoformat(),
        "datacontenttype": "application/json"
    }

    event = CloudEvent(attributes, data)

    # Publish via Dapr
    async with DaprClient() as client:
        await client.publish_event(
            pubsub_name="event-bus",
            topic_name="habit-events",
            data=to_structured(event),
            data_content_type="application/cloudevents+json"
        )

# Usage
await publish_cloud_event(
    event_type="com.habittracker.habit.completed.v1",
    source="habit-service",
    subject="habit/123",
    data={
        "habitId": "123",
        "userId": "user-456",
        "completedAt": "2026-02-01T12:00:00Z"
    }
)
```

#### Pattern 3: Message TTL and Expiration

```python
from dapr.clients import DaprClient
import json

async def publish_with_ttl(
    topic: str,
    data: dict,
    ttl_seconds: int = 3600
):
    """Publish event with time-to-live"""

    async with DaprClient() as client:
        await client.publish_event(
            pubsub_name="event-bus",
            topic_name=topic,
            data=json.dumps(data),
            metadata={
                "ttlInSeconds": str(ttl_seconds),  # Message expires after TTL
                "priority": "high"  # Optional priority
            }
        )

# Usage: Publish notification that expires in 1 hour
await publish_with_ttl(
    topic="notifications",
    data={"userId": "user-123", "message": "Reminder!"},
    ttl_seconds=3600
)
```

#### Pattern 4: Ordered Message Processing

```python
async def publish_ordered_event(
    topic: str,
    partition_key: str,
    data: dict
):
    """Publish event with partition key for ordering"""

    async with DaprClient() as client:
        await client.publish_event(
            pubsub_name="event-bus",
            topic_name=topic,
            data=json.dumps(data),
            metadata={
                # All events with same partition key go to same partition
                "partitionKey": partition_key
            }
        )

# Usage: Ensure all events for same habit are processed in order
await publish_ordered_event(
    topic="habit-events",
    partition_key=f"habit-{habit_id}",  # Same habit = same partition
    data={"eventType": "habit.completed", "habitId": habit_id}
)
```

### 2. State Management Mastery

**Objective**: Master distributed state management patterns with Dapr State Store.

**Advanced State Patterns**:

#### Pattern 1: Transactional State Operations

```python
from dapr.clients import DaprClient
from dapr.clients.grpc._request import TransactionalStateOperation, TransactionOperationType
import json

async def update_streak_transactionally(
    user_id: str,
    habit_id: str,
    increment: int
):
    """Update multiple state keys atomically"""

    async with DaprClient() as client:
        # Define transactional operations
        operations = [
            # Increment habit streak
            TransactionalStateOperation(
                key=f"streak:{habit_id}",
                value=json.dumps({"count": increment}),
                operation_type=TransactionOperationType.upsert
            ),
            # Update user total completions
            TransactionalStateOperation(
                key=f"user:{user_id}:completions",
                value=json.dumps({"total": increment}),
                operation_type=TransactionOperationType.upsert
            ),
            # Update last activity timestamp
            TransactionalStateOperation(
                key=f"user:{user_id}:last_activity",
                value=json.dumps({"timestamp": datetime.now(timezone.utc).isoformat()}),
                operation_type=TransactionOperationType.upsert
            )
        ]

        # Execute transaction (all or nothing)
        await client.execute_state_transaction(
            store_name="statestore",
            operations=operations
        )
```

#### Pattern 2: Optimistic Concurrency Control

```python
async def update_with_etag(
    key: str,
    update_func: callable
):
    """Update state with optimistic locking"""

    async with DaprClient() as client:
        max_retries = 3

        for attempt in range(max_retries):
            try:
                # Get current state with ETag
                response = await client.get_state(
                    store_name="statestore",
                    key=key,
                    state_metadata={"concurrency": "first-write"}
                )

                current_value = json.loads(response.data) if response.data else {}
                current_etag = response.etag

                # Apply update
                new_value = update_func(current_value)

                # Save with ETag (fails if state changed)
                await client.save_state(
                    store_name="statestore",
                    key=key,
                    value=json.dumps(new_value),
                    etag=current_etag,
                    state_metadata={"concurrency": "first-write"}
                )

                return new_value

            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                # Retry on conflict
                await asyncio.sleep(0.1 * (2 ** attempt))

# Usage: Increment counter with concurrency control
await update_with_etag(
    key="habit:123:completions",
    update_func=lambda state: {
        **state,
        "count": state.get("count", 0) + 1
    }
)
```

#### Pattern 3: State TTL and Expiration

```python
async def save_with_ttl(
    key: str,
    value: dict,
    ttl_seconds: int
):
    """Save state with automatic expiration"""

    async with DaprClient() as client:
        await client.save_state(
            store_name="statestore",
            key=key,
            value=json.dumps(value),
            state_metadata={
                "ttlInSeconds": str(ttl_seconds)
            }
        )

# Usage: Cache session data for 1 hour
await save_with_ttl(
    key=f"session:{session_id}",
    value={"userId": user_id, "createdAt": datetime.now().isoformat()},
    ttl_seconds=3600
)
```

#### Pattern 4: Bulk State Operations

```python
async def save_bulk_state(states: list[tuple[str, dict]]):
    """Save multiple state keys efficiently"""

    async with DaprClient() as client:
        # Prepare bulk state items
        state_items = [
            (key, json.dumps(value))
            for key, value in states
        ]

        # Save all at once
        await client.save_bulk_state(
            store_name="statestore",
            states=state_items
        )

async def get_bulk_state(keys: list[str]) -> dict:
    """Retrieve multiple state keys efficiently"""

    async with DaprClient() as client:
        response = await client.get_bulk_state(
            store_name="statestore",
            keys=keys
        )

        return {
            item.key: json.loads(item.data) if item.data else None
            for item in response.items
        }

# Usage: Batch operations
await save_bulk_state([
    (f"habit:{habit_id}:streak", {"count": 5}),
    (f"habit:{habit_id}:last_completed", {"date": "2026-02-01"}),
    (f"user:{user_id}:total_habits", {"count": 10})
])

states = await get_bulk_state([
    f"habit:{habit_id}:streak",
    f"habit:{habit_id}:last_completed"
])
```

#### Pattern 5: Query State (Alpha Feature)

```python
async def query_user_habits(user_id: str):
    """Query state store with filters"""

    async with DaprClient() as client:
        query = {
            "filter": {
                "EQ": {"userId": user_id}
            },
            "sort": [
                {"key": "createdAt", "order": "DESC"}
            ],
            "page": {
                "limit": 10
            }
        }

        response = await client.query_state(
            store_name="statestore",
            query=json.dumps(query)
        )

        return [
            json.loads(item.data)
            for item in response.results
        ]
```

### 3. Jobs API Scheduling Mastery

**Objective**: Master scheduled and recurring job patterns with Dapr Jobs API.

**Jobs API Patterns**:

#### Pattern 1: One-Time Scheduled Job

```python
from dapr.clients import DaprClient
from datetime import datetime, timedelta, timezone

async def schedule_report_generation(
    user_id: str,
    report_type: str,
    schedule_time: datetime
):
    """Schedule one-time job"""

    async with DaprClient() as client:
        job_name = f"report-{user_id}-{report_type}-{datetime.now().timestamp()}"

        await client.schedule_job(
            name=job_name,
            schedule=schedule_time.isoformat(),  # ISO 8601 timestamp
            data={
                "userId": user_id,
                "reportType": report_type
            },
            metadata={
                "callback": "/jobs/generate-report"
            }
        )

        return job_name

# Usage: Schedule report for tomorrow at 9 AM
tomorrow_9am = datetime.now(timezone.utc).replace(
    hour=9, minute=0, second=0, microsecond=0
) + timedelta(days=1)

job_id = await schedule_report_generation(
    user_id="user-123",
    report_type="weekly",
    schedule_time=tomorrow_9am
)
```

#### Pattern 2: Recurring Cron Job

```python
async def schedule_daily_reminder(user_id: str, reminder_time: str):
    """Schedule recurring daily reminder"""

    async with DaprClient() as client:
        job_name = f"daily-reminder-{user_id}"

        # Cron expression: "0 9 * * *" = Every day at 9 AM
        await client.schedule_job(
            name=job_name,
            schedule=f"@daily",  # Or cron: "0 9 * * *"
            repeats=0,  # 0 = infinite repeats
            data={
                "userId": user_id,
                "reminderType": "daily_habits"
            },
            metadata={
                "callback": "/jobs/send-reminder"
            }
        )

# Usage: Schedule daily reminder at 9 AM
await schedule_daily_reminder(
    user_id="user-123",
    reminder_time="09:00"
)
```

#### Pattern 3: Job with Retry Policy

```python
async def schedule_with_retry(
    job_name: str,
    schedule: str,
    data: dict,
    max_retries: int = 3
):
    """Schedule job with retry policy"""

    async with DaprClient() as client:
        await client.schedule_job(
            name=job_name,
            schedule=schedule,
            data=data,
            metadata={
                "callback": "/jobs/process",
                "maxRetries": str(max_retries),
                "retryBackoff": "exponential",  # exponential or linear
                "retryInterval": "5s"  # Initial retry interval
            }
        )
```

#### Pattern 4: Job Callback Handler

```python
from fastapi import FastAPI, Request, BackgroundTasks

app = FastAPI()

@app.post("/jobs/generate-report")
async def handle_report_generation(
    request: Request,
    background_tasks: BackgroundTasks
):
    """Handle scheduled report generation job"""

    # Parse job data
    job_data = await request.json()
    user_id = job_data.get("userId")
    report_type = job_data.get("reportType")

    logger.info(f"Generating {report_type} report for user {user_id}")

    # Process in background
    background_tasks.add_task(
        generate_report,
        user_id=user_id,
        report_type=report_type
    )

    return {"status": "accepted"}

@app.post("/jobs/send-reminder")
async def handle_reminder(request: Request):
    """Handle recurring reminder job"""

    job_data = await request.json()
    user_id = job_data.get("userId")

    # Send reminder
    await send_habit_reminder(user_id)

    return {"status": "success"}
```

#### Pattern 5: Job Management

```python
async def get_job_status(job_name: str):
    """Get job status"""

    async with DaprClient() as client:
        job = await client.get_job(name=job_name)
        return {
            "name": job.name,
            "schedule": job.schedule,
            "repeats": job.repeats,
            "data": job.data
        }

async def cancel_job(job_name: str):
    """Cancel scheduled job"""

    async with DaprClient() as client:
        await client.delete_job(name=job_name)
        logger.info(f"Cancelled job: {job_name}")

# Usage
status = await get_job_status("daily-reminder-user-123")
await cancel_job("report-user-123-weekly-1234567890")
```

### 4. Secrets API Usage Mastery

**Objective**: Master secure secrets management with Dapr Secrets API.

**Secrets Management Patterns**:

#### Pattern 1: Kubernetes Secrets Integration

```yaml
# dapr/components/secretstore-kubernetes.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
  namespace: production
spec:
  type: secretstores.kubernetes
  version: v1
  metadata: []
```

**Application Usage**:

```python
from dapr.clients import DaprClient

async def get_database_credentials():
    """Retrieve database credentials from Kubernetes Secrets"""

    async with DaprClient() as client:
        # Get secret
        secret = await client.get_secret(
            store_name="kubernetes-secrets",
            key="database-credentials"
        )

        return {
            "username": secret.secret.get("username"),
            "password": secret.secret.get("password"),
            "host": secret.secret.get("host"),
            "port": secret.secret.get("port")
        }

# Usage
db_creds = await get_database_credentials()
connection_string = f"postgresql://{db_creds['username']}:{db_creds['password']}@{db_creds['host']}:{db_creds['port']}/habittracker"
```

#### Pattern 2: AWS Secrets Manager Integration

```yaml
# dapr/components/secretstore-aws.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: aws-secrets
  namespace: production
spec:
  type: secretstores.aws.secretmanager
  version: v1
  metadata:
  - name: region
    value: "us-west-2"
  - name: accessKey
    value: ""  # Use IAM role instead
  - name: secretKey
    value: ""  # Use IAM role instead
```

**Application Usage**:

```python
async def get_api_key(service_name: str):
    """Retrieve API key from AWS Secrets Manager"""

    async with DaprClient() as client:
        secret = await client.get_secret(
            store_name="aws-secrets",
            key=f"production/{service_name}/api-key"
        )

        return secret.secret.get("api-key")

# Usage
gemini_api_key = await get_api_key("gemini")
```

#### Pattern 3: Azure Key Vault Integration

```yaml
# dapr/components/secretstore-azure.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: azure-keyvault
  namespace: production
spec:
  type: secretstores.azure.keyvault
  version: v1
  metadata:
  - name: vaultName
    value: "habit-tracker-vault"
  - name: azureTenantId
    value: "your-tenant-id"
  - name: azureClientId
    value: "your-client-id"
  - name: azureClientSecret
    secretKeyRef:
      name: azure-credentials
      key: client-secret
```

#### Pattern 4: Bulk Secret Retrieval

```python
async def get_all_secrets(store_name: str):
    """Retrieve all secrets from store"""

    async with DaprClient() as client:
        secrets = await client.get_bulk_secret(
            store_name=store_name
        )

        return {
            key: value.secret
            for key, value in secrets.secrets.items()
        }

# Usage
all_secrets = await get_all_secrets("kubernetes-secrets")
```

#### Pattern 5: Secret Rotation Handling

```python
import asyncio
from datetime import datetime, timedelta

class SecretManager:
    """Manage secrets with automatic refresh"""

    def __init__(self, store_name: str, refresh_interval: int = 3600):
        self.store_name = store_name
        self.refresh_interval = refresh_interval
        self.secrets_cache = {}
        self.last_refresh = None

    async def get_secret(self, key: str) -> str:
        """Get secret with caching and auto-refresh"""

        # Check if refresh needed
        if (self.last_refresh is None or
            datetime.now() - self.last_refresh > timedelta(seconds=self.refresh_interval)):
            await self.refresh_secrets()

        return self.secrets_cache.get(key)

    async def refresh_secrets(self):
        """Refresh all secrets from store"""

        async with DaprClient() as client:
            secrets = await client.get_bulk_secret(
                store_name=self.store_name
            )

            self.secrets_cache = {
                key: value.secret
                for key, value in secrets.secrets.items()
            }

            self.last_refresh = datetime.now()
            logger.info("Secrets refreshed")

# Usage
secret_manager = SecretManager("kubernetes-secrets", refresh_interval=3600)

# Automatically refreshes every hour
db_password = await secret_manager.get_secret("database-password")
```

### 5. Service Invocation Mastery

**Objective**: Master resilient service-to-service communication.

**Service Invocation Patterns**:

#### Pattern 1: Synchronous Service Call with Retry

```python
from dapr.clients import DaprClient
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
async def call_analytics_service(user_id: str):
    """Call analytics service with automatic retry"""

    async with DaprClient() as client:
        response = await client.invoke_method(
            app_id="analytics-service",
            method_name=f"users/{user_id}/stats",
            http_verb="GET",
            timeout=5  # 5 second timeout
        )

        return response.json()

# Usage
stats = await call_analytics_service("user-123")
```

#### Pattern 2: Service Call with Circuit Breaker

```python
from circuitbreaker import circuit

@circuit(failure_threshold=5, recovery_timeout=60)
async def call_notification_service(user_id: str, message: str):
    """Call notification service with circuit breaker"""

    async with DaprClient() as client:
        response = await client.invoke_method(
            app_id="notification-service",
            method_name="notifications/send",
            http_verb="POST",
            data=json.dumps({
                "userId": user_id,
                "message": message
            })
        )

        return response.json()

# Usage with fallback
try:
    await call_notification_service("user-123", "Reminder!")
except Exception as e:
    logger.warning(f"Notification service unavailable: {e}")
    # Fallback: Queue notification for later
    await queue_notification(user_id, message)
```

### 6. Production Deployment Best Practices

**Objective**: Deploy Dapr in production with high availability and observability.

**Production Dapr Configuration**:

```yaml
# dapr/config/production-config.yaml
apiVersion: dapr.io/v1alpha1
kind: Configuration
metadata:
  name: dapr-config
  namespace: production
spec:
  # mTLS for secure service-to-service communication
  mtls:
    enabled: true
    workloadCertTTL: "24h"
    allowedClockSkew: "15m"

  # Distributed tracing
  tracing:
    samplingRate: "0.1"  # 10% sampling in production
    otel:
      endpointAddress: "otel-collector:4317"
      isSecure: false
      protocol: grpc

  # Metrics
  metric:
    enabled: true

  # Access control
  accessControl:
    defaultAction: deny
    trustDomain: "production"
    policies:
    - appId: habit-service
      defaultAction: allow
      trustDomain: "production"
      operations:
      - name: /events/*
        httpVerb: ["POST"]
        action: allow

  # API logging
  features:
  - name: "APILogging"
    enabled: true
```

**High Availability Setup**:

```yaml
# k8s/dapr/dapr-operator-ha.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: dapr-operator
  namespace: dapr-system
spec:
  replicas: 3  # High availability
  selector:
    matchLabels:
      app: dapr-operator
  template:
    metadata:
      labels:
        app: dapr-operator
    spec:
      affinity:
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - labelSelector:
              matchExpressions:
              - key: app
                operator: In
                values:
                - dapr-operator
            topologyKey: kubernetes.io/hostname
      containers:
      - name: dapr-operator
        image: daprio/dapr:1.12.0
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 512Mi
```

## Validation Criteria

### Pub/Sub Mastery
- [ ] All event publishing via Dapr Pub/Sub API
- [ ] Declarative subscriptions with routing rules
- [ ] Dead letter queue configured
- [ ] Bulk subscribe enabled for high throughput
- [ ] CloudEvents standard adopted

### State Management
- [ ] Transactional operations for consistency
- [ ] Optimistic concurrency control implemented
- [ ] TTL configured for temporary state
- [ ] Bulk operations used for efficiency
- [ ] State queries implemented where needed

### Jobs API
- [ ] One-time jobs scheduled correctly
- [ ] Recurring jobs use cron expressions
- [ ] Retry policies configured
- [ ] Job callbacks implemented
- [ ] Job management (get, cancel) working

### Secrets Management
- [ ] All secrets accessed via Dapr Secrets API
- [ ] No secrets hardcoded in code
- [ ] Secret store configured per environment
- [ ] Bulk secret retrieval optimized
- [ ] Secret rotation handled

### Service Invocation
- [ ] Service calls via Dapr Service Invocation
- [ ] Retry policies implemented
- [ ] Circuit breakers configured
- [ ] Timeouts set appropriately
- [ ] Fallback strategies defined

### Production Readiness
- [ ] mTLS enabled
- [ ] Distributed tracing configured
- [ ] Metrics exposed
- [ ] Access control policies defined
- [ ] High availability configured

## Anti-Patterns to Avoid

### ❌ Direct Infrastructure Access
```python
# BAD: Direct Kafka client
from kafka import KafkaProducer
producer = KafkaProducer(bootstrap_servers=['kafka:9092'])

# GOOD: Dapr Pub/Sub
await dapr_client.publish_event(pubsub_name="event-bus", topic_name="topic", data="message")
```

### ❌ No Error Handling
```python
# BAD: No error handling
await dapr_client.publish_event(...)

# GOOD: Proper error handling
try:
    await dapr_client.publish_event(...)
except Exception as e:
    logger.error(f"Failed to publish: {e}")
    # Implement retry or fallback
```

### ❌ Blocking Operations
```python
# BAD: Blocking in async function
time.sleep(5)

# GOOD: Non-blocking
await asyncio.sleep(5)
```

## References

- [Dapr Documentation](https://docs.dapr.io/)
- [Dapr Python SDK](https://github.com/dapr/python-sdk)
- [Dapr Building Blocks](https://docs.dapr.io/concepts/building-blocks-concept/)
- [Dapr Best Practices](https://docs.dapr.io/operations/best-practices/)

## Related Skills

- **KafkaAbstraction**: Broker-agnostic event streaming
- **EventModeling**: Designing events for Dapr Pub/Sub
- **AsyncPatterns**: Asynchronous processing patterns
- **CloudDeployment**: Deploying Dapr to production
- **ObservabilitySetup**: Monitoring Dapr applications

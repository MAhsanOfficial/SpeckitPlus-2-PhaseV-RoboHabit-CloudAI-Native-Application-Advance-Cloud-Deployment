# Event Contracts

**Version**: 1.0
**Purpose**: Define all event contracts for Phase V event-driven architecture
**Message Broker**: Kafka (Redpanda)
**Serialization**: JSON

---

## Event Publishing Contract

### Publisher Responsibilities

All services that publish events MUST:

1. **Include all required base fields**:
   - eventId (UUID v4, unique per event)
   - eventType (following naming convention)
   - eventVersion (semantic version)
   - timestamp (ISO 8601 UTC)
   - source (service name)
   - userId (for authorization)
   - data (event-specific payload)
   - metadata.correlationId (workflow trace ID)
   - metadata.causationId (parent event ID)

2. **Use correct Kafka topic**: Topic name MUST match event type pattern
3. **Use correct partition key**: Use userId for user-scoped events
4. **Validate schema**: Validate event against schema before publishing
5. **Handle publish failures**: Implement retry logic with exponential backoff
6. **Log publish events**: Log eventId, eventType, and correlationId

### Publisher Example (Python with Dapr)

```python
from dapr.clients import DaprClient
import uuid
from datetime import datetime

async def publish_habit_created_event(habit_id: str, user_id: str, name: str, description: str):
    event = {
        "eventId": str(uuid.uuid4()),
        "eventType": "habits.habit.created",
        "eventVersion": "1.0",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "source": "habit-service",
        "userId": user_id,
        "data": {
            "habitId": habit_id,
            "name": name,
            "description": description,
            "frequency": "daily",
            "createdAt": datetime.utcnow().isoformat() + "Z"
        },
        "metadata": {
            "correlationId": str(uuid.uuid4()),
            "causationId": str(uuid.uuid4())
        }
    }

    with DaprClient() as client:
        client.publish_event(
            pubsub_name="redpanda-pubsub",
            topic_name="habits.habit.created",
            data=json.dumps(event),
            data_content_type="application/json"
        )
```

---

## Event Consumption Contract

### Consumer Responsibilities

All services that consume events MUST:

1. **Validate event schema**: Verify all required fields are present
2. **Check eventVersion**: Handle multiple versions gracefully
3. **Implement idempotency**: Use eventId to prevent duplicate processing
4. **Validate authorization**: Verify userId matches expected user
5. **Handle processing failures**: Implement retry logic with dead letter queue
6. **Commit offsets**: Only commit after successful processing
7. **Log consumption**: Log eventId, eventType, and processing status
8. **Propagate correlation**: Include correlationId in downstream events

### Consumer Example (Python with Dapr)

```python
from dapr.ext.fastapi import DaprApp
from fastapi import FastAPI

app = FastAPI()
dapr_app = DaprApp(app)

@dapr_app.subscribe(pubsub="redpanda-pubsub", topic="habits.completion.recorded")
async def handle_completion_recorded(event: dict):
    # 1. Validate schema
    if not validate_event_schema(event, "habits.completion.recorded", "1.0"):
        logger.error(f"Invalid event schema: {event}")
        return {"status": "DROP"}  # Drop invalid events

    # 2. Check idempotency
    idempotency_key = f"processed_events:analytics-service:{event['eventId']}"
    if await dapr_state.get(idempotency_key):
        logger.info(f"Event {event['eventId']} already processed")
        return {"status": "SUCCESS"}  # Already processed

    # 3. Process event
    try:
        await calculate_streak(event['data']['habitId'], event['userId'])

        # 4. Mark as processed
        await dapr_state.set(idempotency_key, {"processedAt": datetime.utcnow()}, ttl=604800)

        return {"status": "SUCCESS"}
    except Exception as e:
        logger.error(f"Failed to process event {event['eventId']}: {e}")
        return {"status": "RETRY"}  # Retry on failure
```

---

## Event Catalog

### Habit Domain Events

#### habits.habit.created (v1.0)

**Topic**: `habits.habit.created`
**Partition Key**: `userId`
**Publisher**: Habit Service
**Consumers**: None (future: recommendation service)

**Schema**: See data-model.md

**Consumer Contract**:
- MUST validate habitId is a valid UUID
- MUST validate name is 1-100 characters
- MUST validate userId matches authenticated user

---

#### habits.habit.updated (v1.0)

**Topic**: `habits.habit.updated`
**Partition Key**: `userId`
**Publisher**: Habit Service
**Consumers**: None

**Schema**: See data-model.md

**Consumer Contract**:
- MUST validate habitId exists
- MUST validate changes contain at least one field
- MUST handle partial updates (only changed fields)

---

#### habits.habit.deleted (v1.0)

**Topic**: `habits.habit.deleted`
**Partition Key**: `userId`
**Publisher**: Habit Service
**Consumers**: Completion Service, Analytics Service

**Schema**: See data-model.md

**Consumer Contract**:
- Completion Service MUST delete all completions for the habit
- Analytics Service MUST delete all streak data for the habit
- Consumers MUST handle idempotency (habit may be deleted multiple times)

---

### Completion Domain Events

#### habits.completion.recorded (v1.0)

**Topic**: `habits.completion.recorded`
**Partition Key**: `userId`
**Publisher**: Completion Service
**Consumers**: Analytics Service

**Schema**: See data-model.md

**Consumer Contract**:
- Analytics Service MUST recalculate streak for the habit
- MUST handle out-of-order events (completion for past dates)
- MUST publish analytics.streak.updated event after calculation
- MUST detect milestones and publish analytics.streak.milestone event

---

#### habits.completion.updated (v1.0)

**Topic**: `habits.completion.updated`
**Partition Key**: `userId`
**Publisher**: Completion Service
**Consumers**: Analytics Service

**Schema**: See data-model.md

**Consumer Contract**:
- Analytics Service MUST recalculate streak for the habit
- MUST handle status changes (completed → incomplete, incomplete → completed)
- MUST update streak accordingly (may decrease streak)

---

### Analytics Domain Events

#### analytics.streak.updated (v1.0)

**Topic**: `analytics.streak.updated`
**Partition Key**: `userId`
**Publisher**: Analytics Service
**Consumers**: None (future: frontend for real-time updates)

**Schema**: See data-model.md

**Consumer Contract**:
- MUST validate currentStreak >= 0
- MUST validate longestStreak >= currentStreak
- Future consumers MUST handle real-time updates without blocking

---

#### analytics.streak.milestone (v1.0)

**Topic**: `analytics.streak.milestone`
**Partition Key**: `userId`
**Publisher**: Analytics Service
**Consumers**: Notification Service

**Schema**: See data-model.md

**Consumer Contract**:
- Notification Service MUST create a notification for the user
- MUST validate milestone is one of: 7, 30, 100, 365
- MUST handle duplicate milestone events (idempotency)
- MUST NOT send duplicate notifications for the same milestone

---

## Event Ordering Guarantees

### Per-Partition Ordering

Kafka guarantees ordering within a partition. Events with the same partition key (userId) are processed in order.

**Example**: All events for user A are processed in order:
1. habits.habit.created (habitId: X)
2. habits.completion.recorded (habitId: X, date: 2026-02-01)
3. habits.completion.recorded (habitId: X, date: 2026-02-02)

**Consumer Responsibility**: Consumers MUST NOT assume ordering across partitions.

---

### Cross-Partition Ordering

Events across different partitions (different users) have NO ordering guarantees.

**Example**: Events for user A and user B may be processed in any order:
- User A: habits.completion.recorded (timestamp: 12:00:00)
- User B: habits.completion.recorded (timestamp: 12:00:01)
- Processing order: User B may be processed before User A

**Consumer Responsibility**: Consumers MUST handle eventual consistency.

---

## Event Delivery Guarantees

### At-Least-Once Delivery

Kafka provides at-least-once delivery. Events may be delivered multiple times.

**Consumer Responsibility**: Consumers MUST implement idempotency using eventId.

**Example**:
```python
# Check if event already processed
idempotency_key = f"processed:{event['eventId']}"
if await state_store.exists(idempotency_key):
    return  # Already processed, skip

# Process event
await process_event(event)

# Mark as processed
await state_store.set(idempotency_key, True, ttl=604800)
```

---

### Exactly-Once Semantics (Future)

Phase V uses at-least-once delivery with idempotency. Future phases may implement exactly-once semantics using Kafka transactions.

---

## Event Retry and Dead Letter Queue

### Retry Policy

Consumers MUST implement exponential backoff for transient failures:

1. **Initial Retry**: Immediate (0s delay)
2. **Retry 1**: 1s delay
3. **Retry 2**: 2s delay
4. **Retry 3**: 4s delay
5. **Retry 4**: 8s delay
6. **Retry 5**: 16s delay
7. **Max Retries**: 5

**Transient Failures**: Network errors, service unavailable, rate limiting
**Permanent Failures**: Invalid schema, authorization failure, business logic error

---

### Dead Letter Queue

After max retries, events MUST be sent to a dead letter queue (DLQ) topic:

**DLQ Topic**: `{original-topic}.dlq`

**Example**: `habits.completion.recorded.dlq`

**DLQ Event Schema**:
```json
{
  "originalEvent": { /* original event */ },
  "error": {
    "message": "Failed to process event",
    "stackTrace": "...",
    "retryCount": 5,
    "lastRetryAt": "2026-02-01T15:00:00.000Z"
  },
  "dlqTimestamp": "2026-02-01T15:00:00.000Z"
}
```

**DLQ Monitoring**: Alerts MUST be triggered when DLQ receives events.

---

## Event Schema Validation

### JSON Schema Validation

All events MUST be validated against JSON schemas before publishing and after consuming.

**Example Schema** (habits.habit.created):
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["eventId", "eventType", "eventVersion", "timestamp", "source", "userId", "data", "metadata"],
  "properties": {
    "eventId": {
      "type": "string",
      "format": "uuid"
    },
    "eventType": {
      "type": "string",
      "const": "habits.habit.created"
    },
    "eventVersion": {
      "type": "string",
      "pattern": "^\\d+\\.\\d+$"
    },
    "timestamp": {
      "type": "string",
      "format": "date-time"
    },
    "source": {
      "type": "string",
      "const": "habit-service"
    },
    "userId": {
      "type": "string",
      "format": "uuid"
    },
    "data": {
      "type": "object",
      "required": ["habitId", "name", "frequency", "createdAt"],
      "properties": {
        "habitId": {
          "type": "string",
          "format": "uuid"
        },
        "name": {
          "type": "string",
          "minLength": 1,
          "maxLength": 100
        },
        "description": {
          "type": "string",
          "maxLength": 500
        },
        "frequency": {
          "type": "string",
          "enum": ["daily"]
        },
        "createdAt": {
          "type": "string",
          "format": "date-time"
        }
      }
    },
    "metadata": {
      "type": "object",
      "required": ["correlationId", "causationId"],
      "properties": {
        "correlationId": {
          "type": "string",
          "format": "uuid"
        },
        "causationId": {
          "type": "string",
          "format": "uuid"
        }
      }
    }
  }
}
```

---

## Event Versioning Strategy

### Backward-Compatible Changes (Minor Version)

**Allowed**:
- Adding optional fields to data
- Adding new event types
- Extending enum values

**Version Increment**: 1.0 → 1.1

**Consumer Handling**: Ignore unknown fields, use defaults for missing optional fields.

---

### Breaking Changes (Major Version)

**Requires**:
- Renaming fields
- Removing fields
- Changing field types
- Changing field semantics

**Version Increment**: 1.0 → 2.0

**Migration Strategy**:
1. Deploy consumers that handle both v1.0 and v2.0
2. Deploy producers that publish v2.0
3. Wait for all v1.0 events to be processed (retention period)
4. Remove v1.0 handling code

**Consumer Example** (handling multiple versions):
```python
@dapr_app.subscribe(pubsub="redpanda-pubsub", topic="habits.habit.created")
async def handle_habit_created(event: dict):
    version = event.get("eventVersion", "1.0")

    if version == "1.0":
        await handle_habit_created_v1(event)
    elif version == "2.0":
        await handle_habit_created_v2(event)
    else:
        logger.error(f"Unsupported event version: {version}")
        return {"status": "DROP"}
```

---

## Event Monitoring and Observability

### Metrics

All services MUST expose the following metrics:

**Publisher Metrics**:
- `events_published_total{event_type, status}`: Total events published (success/failure)
- `event_publish_duration_seconds{event_type}`: Time to publish event
- `event_publish_errors_total{event_type, error_type}`: Publish errors

**Consumer Metrics**:
- `events_consumed_total{event_type, status}`: Total events consumed (success/failure/retry)
- `event_processing_duration_seconds{event_type}`: Time to process event
- `event_processing_errors_total{event_type, error_type}`: Processing errors
- `event_lag_seconds{topic, partition}`: Time between event timestamp and processing time
- `dlq_events_total{topic}`: Total events sent to DLQ

---

### Logging

All event operations MUST be logged with structured JSON:

**Publish Log**:
```json
{
  "level": "info",
  "message": "Event published",
  "eventId": "550e8400-e29b-41d4-a716-446655440000",
  "eventType": "habits.habit.created",
  "eventVersion": "1.0",
  "correlationId": "550e8400-e29b-41d4-a716-446655440000",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "timestamp": "2026-02-01T12:00:00.000Z"
}
```

**Consume Log**:
```json
{
  "level": "info",
  "message": "Event processed",
  "eventId": "550e8400-e29b-41d4-a716-446655440000",
  "eventType": "habits.completion.recorded",
  "eventVersion": "1.0",
  "correlationId": "550e8400-e29b-41d4-a716-446655440003",
  "causationId": "550e8400-e29b-41d4-a716-446655440003",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "processingDuration": 0.123,
  "timestamp": "2026-02-01T15:00:00.000Z"
}
```

---

### Tracing

All events MUST participate in distributed tracing:

1. **Propagate Trace Context**: Include correlationId in all events
2. **Create Spans**: Create spans for publish and consume operations
3. **Link Spans**: Link consumer span to publisher span via correlationId
4. **Add Attributes**: Add eventId, eventType, userId as span attributes

**Example** (OpenTelemetry):
```python
from opentelemetry import trace

tracer = trace.get_tracer(__name__)

async def publish_event(event: dict):
    with tracer.start_as_current_span("publish_event") as span:
        span.set_attribute("event.id", event["eventId"])
        span.set_attribute("event.type", event["eventType"])
        span.set_attribute("user.id", event["userId"])

        # Publish event
        await dapr_client.publish_event(...)
```

---

## Testing Contracts

### Contract Tests

All services MUST implement contract tests to verify:

1. **Publisher Tests**: Verify published events match schema
2. **Consumer Tests**: Verify consumers handle all event versions
3. **Idempotency Tests**: Verify duplicate events are handled correctly
4. **Error Handling Tests**: Verify retry and DLQ behavior

**Example** (pytest):
```python
def test_publish_habit_created_event():
    event = create_habit_created_event(...)

    # Validate schema
    validate(instance=event, schema=HABIT_CREATED_SCHEMA)

    # Verify required fields
    assert "eventId" in event
    assert "eventType" in event
    assert event["eventType"] == "habits.habit.created"
    assert "eventVersion" in event
    assert event["eventVersion"] == "1.0"

def test_consume_habit_created_event_idempotency():
    event = create_habit_created_event(...)

    # Process event first time
    result1 = await handle_habit_created(event)
    assert result1["status"] == "SUCCESS"

    # Process event second time (duplicate)
    result2 = await handle_habit_created(event)
    assert result2["status"] == "SUCCESS"

    # Verify event was only processed once
    assert get_processing_count(event["eventId"]) == 1
```

---

## Security Considerations

### Event Authorization

All events MUST include userId for authorization:

1. **Publisher**: Include userId from authenticated user
2. **Consumer**: Verify userId matches expected user (if applicable)
3. **API Gateway**: Validate JWT token before accepting events

### Event Encryption

**In-Transit**: All Kafka communication MUST use TLS
**At-Rest**: Kafka topics MAY be encrypted (optional for Phase V)

### PII Handling

Events MUST minimize PII:
- Use userId (UUID) instead of email
- Do NOT include passwords or tokens
- Sanitize user input before publishing

---

**This event contract is the authoritative source for event-driven communication. All services MUST implement these contracts exactly as specified.**

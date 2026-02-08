# Skill: Event Modeling

**Domain**: Event-Driven Architecture
**Complexity**: Advanced
**Prerequisites**: Domain-Driven Design, Event Sourcing fundamentals
**Related Skills**: DaprIntegration, KafkaEventStreaming, AsyncPatterns

## Description

Event Modeling is the discipline of designing, versioning, and managing domain events in event-driven architectures. This skill encompasses event schema design, backward compatibility strategies, idempotency guarantees, and event evolution patterns.

## Core Capabilities

### 1. Event Schema Design

**Objective**: Design clear, self-contained, and evolvable event schemas.

**Principles**:
- **Self-Describing**: Events MUST include all context needed to process them independently
- **Immutable**: Event schemas MUST NOT change once published (use versioning instead)
- **Domain-Aligned**: Events MUST represent meaningful domain state changes
- **Minimal**: Events MUST contain only essential data (no derived fields)
- **Timestamped**: Events MUST include ISO 8601 timestamps with timezone

**Schema Structure**:
```json
{
  "eventId": "uuid-v4",
  "eventType": "domain.entity.action.v1",
  "eventVersion": "1.0.0",
  "timestamp": "2026-02-01T12:00:00Z",
  "correlationId": "uuid-v4",
  "causationId": "uuid-v4",
  "aggregateId": "entity-id",
  "aggregateType": "EntityName",
  "userId": "user-id",
  "payload": {
    // Domain-specific data
  },
  "metadata": {
    "source": "service-name",
    "environment": "production"
  }
}
```

**Best Practices**:
- Use past tense for event names (e.g., `TaskCreated`, not `CreateTask`)
- Include correlation IDs for distributed tracing
- Include causation IDs to track event chains
- Use semantic versioning for event types
- Document all fields with JSON Schema or Avro

### 2. Event Versioning

**Objective**: Evolve event schemas safely without breaking consumers.

**Versioning Strategies**:

#### Strategy 1: Additive Changes (Backward Compatible)
- **Allowed**: Adding optional fields
- **Allowed**: Adding new event types
- **Version Bump**: MINOR (e.g., 1.0.0 → 1.1.0)
- **Consumer Impact**: None (consumers ignore unknown fields)

```json
// v1.0.0
{
  "eventType": "habit.completed.v1",
  "habitId": "123",
  "completedAt": "2026-02-01T12:00:00Z"
}

// v1.1.0 (backward compatible)
{
  "eventType": "habit.completed.v1",
  "habitId": "123",
  "completedAt": "2026-02-01T12:00:00Z",
  "streakCount": 5  // NEW optional field
}
```

#### Strategy 2: Breaking Changes (New Version)
- **Required**: Removing fields
- **Required**: Changing field types
- **Required**: Renaming fields
- **Version Bump**: MAJOR (e.g., 1.0.0 → 2.0.0)
- **Implementation**: Publish new event type, deprecate old

```json
// v1 (deprecated)
{
  "eventType": "habit.completed.v1",
  "habitId": "123"
}

// v2 (new event type)
{
  "eventType": "habit.completed.v2",
  "habitId": "123",
  "userId": "user-456"  // NEW required field
}
```

**Migration Pattern**:
1. Publish both v1 and v2 events during transition period
2. Update all consumers to handle v2
3. Stop publishing v1 events
4. Remove v1 event handlers after grace period

### 3. Idempotency Guarantees

**Objective**: Ensure events can be processed multiple times safely.

**Idempotency Patterns**:

#### Pattern 1: Event ID Deduplication
```python
# Store processed event IDs
processed_events = set()  # Or database table

async def handle_event(event):
    if event["eventId"] in processed_events:
        logger.info(f"Duplicate event {event['eventId']}, skipping")
        return

    # Process event
    await process_event(event)

    # Mark as processed
    processed_events.add(event["eventId"])
```

#### Pattern 2: Natural Idempotency
```python
# Design operations to be naturally idempotent
async def handle_task_completed(event):
    task_id = event["payload"]["taskId"]

    # Idempotent: Setting status to "completed" multiple times is safe
    await db.execute(
        "UPDATE tasks SET status = 'completed', completed_at = $1 WHERE id = $2",
        event["timestamp"], task_id
    )
```

#### Pattern 3: Optimistic Locking
```python
async def handle_habit_updated(event):
    habit_id = event["aggregateId"]
    expected_version = event["payload"]["version"]

    # Only apply if version matches (prevents out-of-order processing)
    result = await db.execute(
        "UPDATE habits SET name = $1, version = version + 1 "
        "WHERE id = $2 AND version = $3",
        event["payload"]["name"], habit_id, expected_version
    )

    if result.rowcount == 0:
        logger.warning(f"Version mismatch for habit {habit_id}, skipping")
```

**Best Practices**:
- Store event IDs in persistent storage (database, Redis)
- Use TTL for event ID storage (e.g., 7 days)
- Design state changes to be idempotent when possible
- Use optimistic locking for version-sensitive operations
- Log duplicate events for monitoring

### 4. Event Ordering

**Objective**: Handle events in correct order or design for out-of-order tolerance.

**Ordering Strategies**:

#### Strategy 1: Kafka Partition Keys
```python
# Publish events with partition key to guarantee ordering
await dapr_client.publish_event(
    pubsub_name="kafka-pubsub",
    topic_name="habit-events",
    data=event,
    metadata={
        "partitionKey": event["aggregateId"]  # Same entity = same partition
    }
)
```

#### Strategy 2: Sequence Numbers
```json
{
  "eventType": "habit.updated.v1",
  "habitId": "123",
  "sequenceNumber": 5,  // Monotonically increasing
  "payload": {
    "name": "Exercise"
  }
}
```

#### Strategy 3: Out-of-Order Tolerance
```python
# Design handlers to tolerate out-of-order events
async def handle_task_status_changed(event):
    task_id = event["aggregateId"]
    new_status = event["payload"]["status"]
    event_timestamp = event["timestamp"]

    # Only apply if event is newer than current state
    await db.execute(
        "UPDATE tasks SET status = $1, updated_at = $2 "
        "WHERE id = $3 AND updated_at < $2",
        new_status, event_timestamp, task_id
    )
```

### 5. Event Validation

**Objective**: Validate events at publish and consume time.

**Validation Layers**:

#### Layer 1: Schema Validation (JSON Schema)
```python
from jsonschema import validate, ValidationError

HABIT_COMPLETED_SCHEMA = {
    "type": "object",
    "required": ["eventId", "eventType", "habitId", "completedAt"],
    "properties": {
        "eventId": {"type": "string", "format": "uuid"},
        "eventType": {"type": "string", "pattern": "^habit\\.completed\\.v[0-9]+$"},
        "habitId": {"type": "string"},
        "completedAt": {"type": "string", "format": "date-time"}
    }
}

def validate_event(event):
    try:
        validate(instance=event, schema=HABIT_COMPLETED_SCHEMA)
    except ValidationError as e:
        raise ValueError(f"Invalid event: {e.message}")
```

#### Layer 2: Business Rule Validation
```python
async def validate_habit_completed(event):
    habit_id = event["habitId"]
    completed_at = event["completedAt"]

    # Validate habit exists
    habit = await db.fetch_one("SELECT * FROM habits WHERE id = $1", habit_id)
    if not habit:
        raise ValueError(f"Habit {habit_id} not found")

    # Validate timestamp is not in future
    if datetime.fromisoformat(completed_at) > datetime.now(timezone.utc):
        raise ValueError("Cannot complete habit in the future")
```

## Validation Criteria

### Event Schema Quality
- [ ] All events follow standard structure (eventId, eventType, timestamp, etc.)
- [ ] Event types use semantic versioning (e.g., `domain.entity.action.v1`)
- [ ] All fields documented with JSON Schema or Avro
- [ ] Correlation and causation IDs included for tracing
- [ ] Timestamps use ISO 8601 format with timezone

### Versioning Compliance
- [ ] Backward-compatible changes use MINOR version bump
- [ ] Breaking changes create new event type with MAJOR version
- [ ] Migration plan documented for breaking changes
- [ ] Dual publishing strategy for transition periods
- [ ] Deprecation timeline communicated to consumers

### Idempotency Implementation
- [ ] Event ID deduplication implemented
- [ ] Processed event IDs stored persistently
- [ ] Natural idempotency used where possible
- [ ] Optimistic locking for version-sensitive operations
- [ ] Duplicate events logged for monitoring

### Ordering Guarantees
- [ ] Partition keys used for related events
- [ ] Sequence numbers included where ordering critical
- [ ] Out-of-order tolerance designed into handlers
- [ ] Ordering requirements documented per event type

### Validation Coverage
- [ ] JSON Schema validation at publish time
- [ ] Business rule validation at consume time
- [ ] Invalid events sent to dead letter queue
- [ ] Validation errors logged with context
- [ ] Schema registry used for version management

## Anti-Patterns to Avoid

### ❌ Mutable Events
```json
// BAD: Changing event schema breaks consumers
{
  "eventType": "habit.completed.v1",
  "habitId": "123",
  "userId": "456"  // Added later, breaks v1 consumers
}
```

### ❌ Derived Data in Events
```json
// BAD: Including calculated fields
{
  "eventType": "habit.completed.v1",
  "habitId": "123",
  "streakCount": 5,  // Derived from history
  "totalCompletions": 42  // Derived from history
}
```

### ❌ Missing Context
```json
// BAD: Insufficient context for processing
{
  "eventType": "task.updated.v1",
  "taskId": "123"
  // Missing: What changed? Who changed it? When?
}
```

### ❌ Synchronous Event Processing
```python
# BAD: Blocking on event processing
async def handle_event(event):
    result = await external_api.call()  # Blocks consumer
    await process_result(result)
```

## Examples

### Example 1: Task Lifecycle Events
```json
// TaskCreated
{
  "eventId": "550e8400-e29b-41d4-a716-446655440000",
  "eventType": "task.created.v1",
  "eventVersion": "1.0.0",
  "timestamp": "2026-02-01T12:00:00Z",
  "correlationId": "req-123",
  "causationId": null,
  "aggregateId": "task-456",
  "aggregateType": "Task",
  "userId": "user-789",
  "payload": {
    "title": "Complete project",
    "description": "Finish Phase V implementation",
    "dueDate": "2026-02-15T23:59:59Z",
    "priority": "high"
  },
  "metadata": {
    "source": "task-service",
    "environment": "production"
  }
}

// TaskCompleted
{
  "eventId": "660e8400-e29b-41d4-a716-446655440001",
  "eventType": "task.completed.v1",
  "eventVersion": "1.0.0",
  "timestamp": "2026-02-10T15:30:00Z",
  "correlationId": "req-124",
  "causationId": "550e8400-e29b-41d4-a716-446655440000",
  "aggregateId": "task-456",
  "aggregateType": "Task",
  "userId": "user-789",
  "payload": {
    "completedAt": "2026-02-10T15:30:00Z",
    "completionNote": "Deployed successfully"
  },
  "metadata": {
    "source": "task-service",
    "environment": "production"
  }
}
```

### Example 2: Event Versioning Migration
```python
# Publisher: Dual publishing during migration
async def publish_habit_completed(habit_id: str, user_id: str):
    base_event = {
        "eventId": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "correlationId": get_correlation_id(),
        "aggregateId": habit_id,
        "aggregateType": "Habit",
        "userId": user_id
    }

    # Publish v1 (deprecated, for old consumers)
    v1_event = {
        **base_event,
        "eventType": "habit.completed.v1",
        "eventVersion": "1.0.0",
        "payload": {
            "habitId": habit_id,
            "completedAt": base_event["timestamp"]
        }
    }
    await publish_event("habit-events", v1_event)

    # Publish v2 (new version)
    v2_event = {
        **base_event,
        "eventType": "habit.completed.v2",
        "eventVersion": "2.0.0",
        "payload": {
            "habitId": habit_id,
            "userId": user_id,  # NEW required field
            "completedAt": base_event["timestamp"],
            "streakCount": await get_streak_count(habit_id)  # NEW optional field
        }
    }
    await publish_event("habit-events-v2", v2_event)

# Consumer: Handle both versions
async def handle_habit_completed(event):
    event_type = event["eventType"]

    if event_type == "habit.completed.v1":
        await handle_v1(event)
    elif event_type == "habit.completed.v2":
        await handle_v2(event)
    else:
        logger.error(f"Unknown event type: {event_type}")
```

## References

- [Event Sourcing Pattern](https://martinfowler.com/eaaDev/EventSourcing.html)
- [Versioning in an Event Sourced System](https://leanpub.com/esversioning)
- [Kafka Partition Keys](https://kafka.apache.org/documentation/#producerconfigs_partitioner.class)
- [JSON Schema Specification](https://json-schema.org/)
- [CloudEvents Specification](https://cloudevents.io/)

## Related Skills

- **DaprIntegration**: Publishing events via Dapr Pub/Sub API
- **KafkaEventStreaming**: Kafka-specific event streaming patterns
- **AsyncPatterns**: Asynchronous event processing patterns
- **ObservabilitySetup**: Tracing event flows with correlation IDs

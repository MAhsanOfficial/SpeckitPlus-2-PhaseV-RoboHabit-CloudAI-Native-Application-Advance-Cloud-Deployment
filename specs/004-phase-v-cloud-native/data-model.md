# Phase V Cloud-Native Data Model

**Date**: 2026-02-01
**Feature**: Phase V Cloud-Native Event-Driven Architecture
**Purpose**: Define all event schemas, state structures, and data contracts for microservices

---

## Event Schemas

### Base Event Structure

All events MUST conform to this base structure:

```json
{
  "eventId": "string (UUID v4)",
  "eventType": "string (domain.entity.action)",
  "eventVersion": "string (semantic version)",
  "timestamp": "string (ISO 8601 UTC)",
  "source": "string (service name)",
  "userId": "string (UUID v4)",
  "data": {
    // Event-specific payload
  },
  "metadata": {
    "correlationId": "string (UUID v4)",
    "causationId": "string (UUID v4)",
    "traceId": "string (optional)"
  }
}
```

**Field Descriptions**:
- **eventId**: Unique identifier for this event instance (idempotency key)
- **eventType**: Event type following naming convention `{domain}.{entity}.{action}`
- **eventVersion**: Schema version (e.g., "1.0", "1.1", "2.0")
- **timestamp**: When the event occurred (ISO 8601 format with timezone)
- **source**: Service that published the event
- **userId**: User who triggered the event (for authorization)
- **data**: Event-specific payload (varies by event type)
- **metadata.correlationId**: Trace ID for the entire workflow
- **metadata.causationId**: ID of the event that caused this event
- **metadata.traceId**: OpenTelemetry trace ID (optional)

---

## Habit Domain Events

### Event: habits.habit.created (v1.0)

**Published by**: Habit Service
**Consumed by**: None (future: recommendation service)
**Trigger**: User creates a new habit
**Kafka Topic**: `habits.habit.created`
**Partition Key**: `userId`

**Schema**:
```json
{
  "eventId": "550e8400-e29b-41d4-a716-446655440000",
  "eventType": "habits.habit.created",
  "eventVersion": "1.0",
  "timestamp": "2026-02-01T12:00:00.000Z",
  "source": "habit-service",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "data": {
    "habitId": "789e0123-e89b-12d3-a456-426614174000",
    "name": "Morning Exercise",
    "description": "30 minutes of cardio",
    "frequency": "daily",
    "createdAt": "2026-02-01T12:00:00.000Z"
  },
  "metadata": {
    "correlationId": "550e8400-e29b-41d4-a716-446655440000",
    "causationId": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

**Validation Rules**:
- `habitId` MUST be a valid UUID v4
- `name` MUST be 1-100 characters
- `description` MUST be 0-500 characters
- `frequency` MUST be "daily" (future: "weekly", "custom")
- `createdAt` MUST match `timestamp`

---

### Event: habits.habit.updated (v1.0)

**Published by**: Habit Service
**Consumed by**: None
**Trigger**: User updates habit name or description
**Kafka Topic**: `habits.habit.updated`
**Partition Key**: `userId`

**Schema**:
```json
{
  "eventId": "550e8400-e29b-41d4-a716-446655440001",
  "eventType": "habits.habit.updated",
  "eventVersion": "1.0",
  "timestamp": "2026-02-01T13:00:00.000Z",
  "source": "habit-service",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "data": {
    "habitId": "789e0123-e89b-12d3-a456-426614174000",
    "changes": {
      "name": {
        "old": "Morning Exercise",
        "new": "Morning Workout"
      },
      "description": {
        "old": "30 minutes of cardio",
        "new": "45 minutes of cardio and strength training"
      }
    },
    "updatedAt": "2026-02-01T13:00:00.000Z"
  },
  "metadata": {
    "correlationId": "550e8400-e29b-41d4-a716-446655440001",
    "causationId": "550e8400-e29b-41d4-a716-446655440001"
  }
}
```

**Validation Rules**:
- `habitId` MUST be a valid UUID v4
- `changes` MUST contain at least one field (name or description)
- Each change MUST include both `old` and `new` values

---

### Event: habits.habit.deleted (v1.0)

**Published by**: Habit Service
**Consumed by**: Completion Service (cleanup), Analytics Service (cleanup)
**Trigger**: User deletes a habit
**Kafka Topic**: `habits.habit.deleted`
**Partition Key**: `userId`

**Schema**:
```json
{
  "eventId": "550e8400-e29b-41d4-a716-446655440002",
  "eventType": "habits.habit.deleted",
  "eventVersion": "1.0",
  "timestamp": "2026-02-01T14:00:00.000Z",
  "source": "habit-service",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "data": {
    "habitId": "789e0123-e89b-12d3-a456-426614174000",
    "deletedAt": "2026-02-01T14:00:00.000Z",
    "reason": "user_requested"
  },
  "metadata": {
    "correlationId": "550e8400-e29b-41d4-a716-446655440002",
    "causationId": "550e8400-e29b-41d4-a716-446655440002"
  }
}
```

**Validation Rules**:
- `habitId` MUST be a valid UUID v4
- `reason` MUST be one of: "user_requested", "admin_action", "data_cleanup"

---

## Completion Domain Events

### Event: habits.completion.recorded (v1.0)

**Published by**: Completion Service
**Consumed by**: Analytics Service (streak calculation)
**Trigger**: User marks a habit as complete
**Kafka Topic**: `habits.completion.recorded`
**Partition Key**: `userId`

**Schema**:
```json
{
  "eventId": "550e8400-e29b-41d4-a716-446655440003",
  "eventType": "habits.completion.recorded",
  "eventVersion": "1.0",
  "timestamp": "2026-02-01T15:00:00.000Z",
  "source": "completion-service",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "data": {
    "completionId": "890e1234-e89b-12d3-a456-426614174000",
    "habitId": "789e0123-e89b-12d3-a456-426614174000",
    "date": "2026-02-01",
    "status": "completed",
    "completedAt": "2026-02-01T15:00:00.000Z"
  },
  "metadata": {
    "correlationId": "550e8400-e29b-41d4-a716-446655440003",
    "causationId": "550e8400-e29b-41d4-a716-446655440003"
  }
}
```

**Validation Rules**:
- `completionId` MUST be a valid UUID v4
- `habitId` MUST be a valid UUID v4
- `date` MUST be in YYYY-MM-DD format
- `status` MUST be "completed" or "incomplete"
- `completedAt` MUST be on the same date as `date`

---

### Event: habits.completion.updated (v1.0)

**Published by**: Completion Service
**Consumed by**: Analytics Service (streak recalculation)
**Trigger**: User changes completion status (e.g., unchecks a habit)
**Kafka Topic**: `habits.completion.updated`
**Partition Key**: `userId`

**Schema**:
```json
{
  "eventId": "550e8400-e29b-41d4-a716-446655440004",
  "eventType": "habits.completion.updated",
  "eventVersion": "1.0",
  "timestamp": "2026-02-01T16:00:00.000Z",
  "source": "completion-service",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "data": {
    "completionId": "890e1234-e89b-12d3-a456-426614174000",
    "habitId": "789e0123-e89b-12d3-a456-426614174000",
    "date": "2026-02-01",
    "oldStatus": "completed",
    "newStatus": "incomplete",
    "updatedAt": "2026-02-01T16:00:00.000Z"
  },
  "metadata": {
    "correlationId": "550e8400-e29b-41d4-a716-446655440004",
    "causationId": "550e8400-e29b-41d4-a716-446655440004"
  }
}
```

**Validation Rules**:
- `completionId` MUST be a valid UUID v4
- `habitId` MUST be a valid UUID v4
- `oldStatus` and `newStatus` MUST be different
- `oldStatus` and `newStatus` MUST be "completed" or "incomplete"

---

## Analytics Domain Events

### Event: analytics.streak.updated (v1.0)

**Published by**: Analytics Service
**Consumed by**: None (future: frontend for real-time updates)
**Trigger**: Completion event processed, streak recalculated
**Kafka Topic**: `analytics.streak.updated`
**Partition Key**: `userId`

**Schema**:
```json
{
  "eventId": "550e8400-e29b-41d4-a716-446655440005",
  "eventType": "analytics.streak.updated",
  "eventVersion": "1.0",
  "timestamp": "2026-02-01T15:00:30.000Z",
  "source": "analytics-service",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "data": {
    "habitId": "789e0123-e89b-12d3-a456-426614174000",
    "currentStreak": 7,
    "longestStreak": 15,
    "previousStreak": 6,
    "calculatedAt": "2026-02-01T15:00:30.000Z"
  },
  "metadata": {
    "correlationId": "550e8400-e29b-41d4-a716-446655440003",
    "causationId": "550e8400-e29b-41d4-a716-446655440003"
  }
}
```

**Validation Rules**:
- `habitId` MUST be a valid UUID v4
- `currentStreak` MUST be >= 0
- `longestStreak` MUST be >= `currentStreak`
- `previousStreak` MUST be >= 0

---

### Event: analytics.streak.milestone (v1.0)

**Published by**: Analytics Service
**Consumed by**: Notification Service (send congratulations)
**Trigger**: Streak reaches milestone (7, 30, 100, 365 days)
**Kafka Topic**: `analytics.streak.milestone`
**Partition Key**: `userId`

**Schema**:
```json
{
  "eventId": "550e8400-e29b-41d4-a716-446655440006",
  "eventType": "analytics.streak.milestone",
  "eventVersion": "1.0",
  "timestamp": "2026-02-01T15:00:30.000Z",
  "source": "analytics-service",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "data": {
    "habitId": "789e0123-e89b-12d3-a456-426614174000",
    "habitName": "Morning Exercise",
    "milestone": 7,
    "currentStreak": 7,
    "achievedAt": "2026-02-01T15:00:30.000Z"
  },
  "metadata": {
    "correlationId": "550e8400-e29b-41d4-a716-446655440003",
    "causationId": "550e8400-e29b-41d4-a716-446655440005"
  }
}
```

**Validation Rules**:
- `habitId` MUST be a valid UUID v4
- `milestone` MUST be one of: 7, 30, 100, 365
- `currentStreak` MUST equal `milestone`

---

## State Structures

### Habit Service State

**State Store**: Redis (Dapr State API)
**Database**: db0
**Key Pattern**: `habit:{habitId}`

**State Schema**:
```json
{
  "habitId": "789e0123-e89b-12d3-a456-426614174000",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "name": "Morning Exercise",
  "description": "30 minutes of cardio",
  "frequency": "daily",
  "createdAt": "2026-02-01T12:00:00.000Z",
  "updatedAt": "2026-02-01T12:00:00.000Z",
  "deletedAt": null,
  "version": 1
}
```

**Indexes**:
- `user:{userId}:habits` → Set of habitIds for a user

**Operations**:
- **Create**: Save habit state, publish `habits.habit.created` event
- **Update**: Update habit state, publish `habits.habit.updated` event
- **Delete**: Soft delete (set `deletedAt`), publish `habits.habit.deleted` event
- **List**: Query `user:{userId}:habits` index

---

### Completion Service State

**State Store**: Redis (Dapr State API)
**Database**: db1
**Key Pattern**: `completion:{habitId}:{date}`

**State Schema**:
```json
{
  "completionId": "890e1234-e89b-12d3-a456-426614174000",
  "habitId": "789e0123-e89b-12d3-a456-426614174000",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "date": "2026-02-01",
  "status": "completed",
  "completedAt": "2026-02-01T15:00:00.000Z",
  "updatedAt": "2026-02-01T15:00:00.000Z",
  "version": 1
}
```

**Indexes**:
- `user:{userId}:completions:{date}` → Set of completionIds for a user on a date
- `habit:{habitId}:completions` → Sorted set of dates (for streak calculation)

**Operations**:
- **Record**: Save completion state, publish `habits.completion.recorded` event
- **Update**: Update completion state, publish `habits.completion.updated` event
- **Query**: Get completions for a user on a date or date range

---

### Analytics Service State

**State Store**: Redis (Dapr State API)
**Database**: db2
**Key Pattern**: `streak:{habitId}`

**State Schema**:
```json
{
  "habitId": "789e0123-e89b-12d3-a456-426614174000",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "currentStreak": 7,
  "longestStreak": 15,
  "lastCompletionDate": "2026-02-01",
  "calculatedAt": "2026-02-01T15:00:30.000Z",
  "version": 1
}
```

**Aggregated Reports State**:
**Key Pattern**: `report:{userId}:{type}:{period}`

**Weekly Report Schema**:
```json
{
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "type": "weekly",
  "period": "2026-W05",
  "startDate": "2026-01-27",
  "endDate": "2026-02-02",
  "habits": [
    {
      "habitId": "789e0123-e89b-12d3-a456-426614174000",
      "habitName": "Morning Exercise",
      "completions": 5,
      "totalDays": 7,
      "completionRate": 0.71
    }
  ],
  "overallCompletionRate": 0.71,
  "generatedAt": "2026-02-02T00:00:00.000Z"
}
```

**Operations**:
- **Calculate Streak**: Consume completion events, update streak state
- **Detect Milestone**: Check if streak reaches milestone, publish event
- **Generate Report**: Aggregate completions for weekly/monthly reports

---

### Notification Service State

**State Store**: Redis (Dapr State API)
**Database**: db3
**Key Pattern**: `notification:{notificationId}`

**State Schema**:
```json
{
  "notificationId": "990e2345-e89b-12d3-a456-426614174000",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "type": "streak_milestone",
  "title": "7-Day Streak!",
  "message": "Congratulations! You've completed Morning Exercise for 7 days in a row!",
  "data": {
    "habitId": "789e0123-e89b-12d3-a456-426614174000",
    "milestone": 7
  },
  "status": "sent",
  "createdAt": "2026-02-01T15:00:35.000Z",
  "sentAt": "2026-02-01T15:00:36.000Z"
}
```

**Indexes**:
- `user:{userId}:notifications` → Sorted set of notificationIds (by createdAt)

**Operations**:
- **Create**: Consume milestone events, create notification
- **Send**: Send notification via channel (in-app, email, push)
- **Query**: Get notifications for a user

---

## Data Relationships

### Cross-Service Data Flow

```
Habit Service (habit definitions)
    │
    │ habits.habit.created
    │ habits.habit.updated
    │ habits.habit.deleted
    ▼
Completion Service (completion records)
    │
    │ habits.completion.recorded
    │ habits.completion.updated
    ▼
Analytics Service (streaks, reports)
    │
    │ analytics.streak.updated
    │ analytics.streak.milestone
    ▼
Notification Service (notifications)
```

### Event Causation Chain

```
User Action: Mark habit complete
    ↓
API Gateway: POST /completions
    ↓
Completion Service:
    - Save completion state
    - Publish habits.completion.recorded (eventId: A)
    ↓
Analytics Service:
    - Consume habits.completion.recorded (causationId: A)
    - Calculate streak
    - Publish analytics.streak.updated (eventId: B, causationId: A)
    - If milestone, publish analytics.streak.milestone (eventId: C, causationId: B)
    ↓
Notification Service:
    - Consume analytics.streak.milestone (causationId: C)
    - Send notification
```

---

## Event Retention Policies

| Topic | Retention Period | Reason |
|-------|------------------|--------|
| habits.habit.created | 30 days | Audit trail, not needed long-term |
| habits.habit.updated | 30 days | Audit trail, not needed long-term |
| habits.habit.deleted | 90 days | Compliance, recovery |
| habits.completion.recorded | 365 days | Historical analysis, streak recalculation |
| habits.completion.updated | 365 days | Historical analysis, streak recalculation |
| analytics.streak.updated | 7 days | Transient, state stored in Redis |
| analytics.streak.milestone | 365 days | Achievement history |

---

## Idempotency Strategy

### Event Deduplication

**Problem**: Kafka provides at-least-once delivery, events may be duplicated.

**Solution**: Use `eventId` as idempotency key.

**Implementation**:
1. Before processing event, check if `eventId` exists in `processed_events:{service}` set
2. If exists, skip processing (already handled)
3. If not exists, process event and add `eventId` to set
4. Set TTL on `eventId` key (e.g., 7 days) to prevent unbounded growth

**Example**:
```python
async def handle_event(event: Event):
    idempotency_key = f"processed_events:analytics-service:{event.eventId}"

    # Check if already processed
    if await dapr_state.get(idempotency_key):
        logger.info(f"Event {event.eventId} already processed, skipping")
        return

    # Process event
    await process_event(event)

    # Mark as processed
    await dapr_state.set(idempotency_key, {"processedAt": datetime.utcnow()}, ttl=604800)
```

---

## Schema Evolution Strategy

### Backward-Compatible Changes (Minor Version)

**Allowed**:
- Adding optional fields to `data`
- Adding new event types
- Extending enum values

**Example**: Adding `priority` field to habit.created (v1.0 → v1.1)
```json
{
  "eventVersion": "1.1",
  "data": {
    "habitId": "...",
    "name": "...",
    "priority": "high"  // New optional field
  }
}
```

**Consumer Handling**: Ignore unknown fields, use defaults for missing fields.

---

### Breaking Changes (Major Version)

**Requires**:
- Renaming fields
- Removing fields
- Changing field types
- Changing field semantics

**Example**: Changing `frequency` from string to object (v1.0 → v2.0)
```json
{
  "eventVersion": "2.0",
  "data": {
    "habitId": "...",
    "frequency": {
      "type": "daily",
      "customDays": []
    }  // Changed from string to object
  }
}
```

**Migration Strategy**:
1. Deploy consumers that handle both v1.0 and v2.0
2. Deploy producers that publish v2.0
3. Wait for all v1.0 events to be processed (retention period)
4. Remove v1.0 handling code

---

## Validation Checklist

Before implementation, verify:

- [ ] All events follow base event structure
- [ ] All events include eventId, eventType, eventVersion, timestamp, source, userId
- [ ] All events include correlationId and causationId in metadata
- [ ] Event types follow naming convention: `{domain}.{entity}.{action}`
- [ ] Event schemas are documented with validation rules
- [ ] State structures are defined for each service
- [ ] Idempotency strategy is implemented for all consumers
- [ ] Event retention policies are configured
- [ ] Schema evolution strategy is documented

---

**This data model is the authoritative source for event schemas and state structures. All services MUST implement these schemas exactly as specified.**

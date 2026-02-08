# Data Model: Advanced Cloud Todo Chatbot

**Feature**: 005-cloud-todo-chatbot
**Date**: 2026-02-02
**Status**: Design Phase

## Overview

This document defines the data models, event schemas, and state structures for the Phase V cloud-native todo chatbot system. All models follow event-driven architecture principles with clear service boundaries.

---

## Core Entities

### 1. Task (Reused from Phase II/III)

**Owner**: Task Service (Phase II/III)
**Storage**: PostgreSQL (Neon Serverless)

```python
class Task(SQLModel, table=True):
    """Task entity from Phase II/III - IMMUTABLE"""
    __tablename__ = "tasks"

    # Primary Key
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Core Attributes
    title: str = Field(max_length=200, nullable=False)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: str = Field(default="pending")  # pending, in-progress, completed, cancelled
    priority: str = Field(default="medium")  # low, medium, high

    # Temporal Attributes
    due_date: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = Field(default=None)

    # Categorization
    tags: Optional[str] = Field(default=None)  # Comma-separated tags

    # Ownership
    user_id: uuid.UUID = Field(foreign_key="users.id", nullable=False)

    # Recurrence (Phase V Extension)
    recurrence_pattern: Optional[str] = Field(default=None)  # daily, weekly, monthly, custom
    parent_recurring_task_id: Optional[uuid.UUID] = Field(default=None)  # Link to recurring template

    # Indexes
    __table_args__ = (
        Index("idx_tasks_user_id", "user_id"),
        Index("idx_tasks_status", "status"),
        Index("idx_tasks_due_date", "due_date"),
        Index("idx_tasks_priority", "priority"),
    )
```

**Validation Rules**:
- `title`: Required, 1-200 characters
- `status`: Must be one of: pending, in-progress, completed, cancelled
- `priority`: Must be one of: low, medium, high
- `due_date`: Must be in the future for new tasks (optional)
- `tags`: Comma-separated, max 10 tags per task
- `recurrence_pattern`: Valid patterns: daily, weekly, monthly, yearly, custom

**State Transitions**:
```
pending → in-progress → completed
pending → cancelled
in-progress → cancelled
```

---

### 2. RecurringTask (Phase V New Entity)

**Owner**: Recurring Task Service
**Storage**: PostgreSQL (via Dapr State Store or dedicated table)

```python
class RecurringTask(SQLModel, table=True):
    """Recurring task template for generating task instances"""
    __tablename__ = "recurring_tasks"

    # Primary Key
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Template Attributes
    title: str = Field(max_length=200, nullable=False)
    description: Optional[str] = Field(default=None, max_length=2000)
    priority: str = Field(default="medium")
    tags: Optional[str] = Field(default=None)

    # Recurrence Configuration
    recurrence_pattern: str = Field(nullable=False)  # daily, weekly, monthly, yearly, custom
    recurrence_config: str = Field(nullable=False)  # JSON: {"days": ["monday", "wednesday"], "time": "09:00"}

    # Scheduling
    next_execution_time: datetime = Field(nullable=False)
    last_execution_time: Optional[datetime] = Field(default=None)

    # Status
    is_active: bool = Field(default=True)

    # Ownership
    user_id: uuid.UUID = Field(nullable=False)

    # Temporal
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Indexes
    __table_args__ = (
        Index("idx_recurring_tasks_user_id", "user_id"),
        Index("idx_recurring_tasks_next_execution", "next_execution_time"),
        Index("idx_recurring_tasks_active", "is_active"),
    )
```

**Recurrence Patterns**:
- `daily`: Every day at specified time
- `weekly`: Specific days of week (e.g., Monday, Wednesday, Friday)
- `monthly`: Specific day of month (e.g., 1st, 15th)
- `yearly`: Specific date (e.g., January 1st)
- `custom`: Cron-like expression

**Recurrence Config Examples**:
```json
// Daily at 9 AM
{"pattern": "daily", "time": "09:00"}

// Weekly on Monday and Wednesday at 2 PM
{"pattern": "weekly", "days": ["monday", "wednesday"], "time": "14:00"}

// Monthly on 1st and 15th at 10 AM
{"pattern": "monthly", "days": [1, 15], "time": "10:00"}

// Custom cron expression
{"pattern": "custom", "cron": "0 9 * * 1-5"}  // Weekdays at 9 AM
```

---

### 3. Reminder (Phase V New Entity)

**Owner**: Notification Service
**Storage**: PostgreSQL (via Dapr State Store or dedicated table)

```python
class Reminder(SQLModel, table=True):
    """Scheduled reminder for task due dates"""
    __tablename__ = "reminders"

    # Primary Key
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Task Reference
    task_id: uuid.UUID = Field(nullable=False)

    # Reminder Configuration
    reminder_time: datetime = Field(nullable=False)
    reminder_type: str = Field(default="due_date")  # due_date, overdue, custom

    # Status
    status: str = Field(default="scheduled")  # scheduled, sent, cancelled
    sent_at: Optional[datetime] = Field(default=None)

    # Notification Details
    notification_channel: str = Field(default="push")  # push, email, sms
    notification_message: Optional[str] = Field(default=None)

    # Ownership
    user_id: uuid.UUID = Field(nullable=False)

    # Temporal
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Indexes
    __table_args__ = (
        Index("idx_reminders_task_id", "task_id"),
        Index("idx_reminders_user_id", "user_id"),
        Index("idx_reminders_reminder_time", "reminder_time"),
        Index("idx_reminders_status", "status"),
    )
```

**Reminder Types**:
- `due_date`: Reminder before task due date (default: 1 hour before)
- `overdue`: Reminder for overdue tasks (daily check)
- `custom`: User-specified reminder time

**State Transitions**:
```
scheduled → sent
scheduled → cancelled (if task completed or deleted)
```

---

### 4. AuditLog (Phase V New Entity)

**Owner**: Audit Log Service
**Storage**: PostgreSQL (append-only, immutable)

```python
class AuditLog(SQLModel, table=True):
    """Immutable audit log for task operations"""
    __tablename__ = "audit_logs"

    # Primary Key
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Event Reference
    event_id: uuid.UUID = Field(nullable=False)  # Original event ID
    event_type: str = Field(nullable=False)  # task.created, task.updated, etc.

    # Action Details
    action: str = Field(nullable=False)  # created, updated, deleted, completed
    entity_type: str = Field(default="task")  # task, recurring_task, reminder
    entity_id: uuid.UUID = Field(nullable=False)

    # Change Tracking
    changed_fields: Optional[str] = Field(default=None)  # JSON array of field names
    old_values: Optional[str] = Field(default=None)  # JSON object
    new_values: Optional[str] = Field(default=None)  # JSON object

    # Context
    user_id: uuid.UUID = Field(nullable=False)
    correlation_id: uuid.UUID = Field(nullable=False)

    # Temporal
    timestamp: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Indexes
    __table_args__ = (
        Index("idx_audit_logs_entity_id", "entity_id"),
        Index("idx_audit_logs_user_id", "user_id"),
        Index("idx_audit_logs_timestamp", "timestamp"),
        Index("idx_audit_logs_event_id", "event_id"),
    )
```

**Immutability**: Audit logs are append-only. No updates or deletes allowed.

**Change Tracking Example**:
```json
{
  "action": "updated",
  "changed_fields": ["priority", "due_date"],
  "old_values": {
    "priority": "medium",
    "due_date": "2026-02-05T17:00:00Z"
  },
  "new_values": {
    "priority": "high",
    "due_date": "2026-02-03T17:00:00Z"
  }
}
```

---

### 5. ChatConversation (Phase V New Entity)

**Owner**: Chat API Service
**Storage**: PostgreSQL (for conversation history)

```python
class ChatConversation(SQLModel, table=True):
    """Chat conversation session"""
    __tablename__ = "chat_conversations"

    # Primary Key
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Ownership
    user_id: uuid.UUID = Field(nullable=False)

    # Conversation Metadata
    title: Optional[str] = Field(default=None, max_length=200)  # Auto-generated from first message

    # Status
    is_active: bool = Field(default=True)

    # Temporal
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_message_at: datetime = Field(default_factory=datetime.utcnow)

    # Indexes
    __table_args__ = (
        Index("idx_chat_conversations_user_id", "user_id"),
        Index("idx_chat_conversations_last_message", "last_message_at"),
    )
```

---

### 6. ChatMessage (Phase V New Entity)

**Owner**: Chat API Service
**Storage**: PostgreSQL (for message history)

```python
class ChatMessage(SQLModel, table=True):
    """Individual chat message"""
    __tablename__ = "chat_messages"

    # Primary Key
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Conversation Reference
    conversation_id: uuid.UUID = Field(foreign_key="chat_conversations.id", nullable=False)

    # Message Content
    role: str = Field(nullable=False)  # user, assistant, system
    content: str = Field(nullable=False, max_length=10000)

    # Tool Invocation (if applicable)
    tool_invoked: Optional[str] = Field(default=None)  # MCP tool name
    tool_input: Optional[str] = Field(default=None)  # JSON
    tool_result: Optional[str] = Field(default=None)  # JSON

    # Temporal
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    # Indexes
    __table_args__ = (
        Index("idx_chat_messages_conversation_id", "conversation_id"),
        Index("idx_chat_messages_timestamp", "timestamp"),
    )
```

---

## Event Schemas

### Base Event Schema

All events follow this base structure:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["eventId", "eventType", "eventVersion", "timestamp", "source", "userId", "data", "metadata"],
  "properties": {
    "eventId": {
      "type": "string",
      "format": "uuid",
      "description": "Unique event identifier (idempotency key)"
    },
    "eventType": {
      "type": "string",
      "pattern": "^[a-z]+\\.[a-z]+\\.[a-z]+$",
      "description": "Event type: {domain}.{entity}.{action}"
    },
    "eventVersion": {
      "type": "string",
      "pattern": "^\\d+\\.\\d+$",
      "description": "Schema version (major.minor)"
    },
    "timestamp": {
      "type": "string",
      "format": "date-time",
      "description": "Event occurrence time (ISO 8601 UTC)"
    },
    "source": {
      "type": "string",
      "description": "Service that published the event"
    },
    "userId": {
      "type": "string",
      "format": "uuid",
      "description": "User who triggered the event"
    },
    "data": {
      "type": "object",
      "description": "Event-specific payload"
    },
    "metadata": {
      "type": "object",
      "required": ["correlationId", "causationId"],
      "properties": {
        "correlationId": {
          "type": "string",
          "format": "uuid",
          "description": "Trace ID for entire workflow"
        },
        "causationId": {
          "type": "string",
          "format": "uuid",
          "description": "ID of event that caused this event"
        }
      }
    }
  }
}
```

### Event Types

#### 1. task.created

**Topic**: `task-events`
**Publisher**: Chat API Service (via MCP tool invocation)
**Consumers**: Notification Service, Audit Log Service

```json
{
  "eventType": "task.created",
  "eventVersion": "1.0",
  "data": {
    "taskId": "uuid",
    "title": "string",
    "description": "string",
    "priority": "low|medium|high",
    "dueDate": "ISO 8601 datetime",
    "tags": ["string"],
    "recurrencePattern": "string"
  }
}
```

#### 2. task.updated

**Topic**: `task-events`
**Publisher**: Chat API Service
**Consumers**: Notification Service, Audit Log Service

```json
{
  "eventType": "task.updated",
  "eventVersion": "1.0",
  "data": {
    "taskId": "uuid",
    "changedFields": ["priority", "dueDate"],
    "oldValues": {"priority": "medium", "dueDate": "..."},
    "newValues": {"priority": "high", "dueDate": "..."}
  }
}
```

#### 3. task.completed

**Topic**: `task-events`
**Publisher**: Chat API Service
**Consumers**: Notification Service (cancel reminders), Audit Log Service

```json
{
  "eventType": "task.completed",
  "eventVersion": "1.0",
  "data": {
    "taskId": "uuid",
    "completedAt": "ISO 8601 datetime"
  }
}
```

#### 4. task.deleted

**Topic**: `task-events`
**Publisher**: Chat API Service
**Consumers**: Notification Service (cancel reminders), Audit Log Service

```json
{
  "eventType": "task.deleted",
  "eventVersion": "1.0",
  "data": {
    "taskId": "uuid"
  }
}
```

#### 5. reminder.scheduled

**Topic**: `reminder-events`
**Publisher**: Notification Service
**Consumers**: Audit Log Service

```json
{
  "eventType": "reminder.scheduled",
  "eventVersion": "1.0",
  "data": {
    "reminderId": "uuid",
    "taskId": "uuid",
    "reminderTime": "ISO 8601 datetime",
    "reminderType": "due_date|overdue|custom"
  }
}
```

#### 6. reminder.sent

**Topic**: `reminder-events`
**Publisher**: Notification Service
**Consumers**: Audit Log Service

```json
{
  "eventType": "reminder.sent",
  "eventVersion": "1.0",
  "data": {
    "reminderId": "uuid",
    "taskId": "uuid",
    "sentAt": "ISO 8601 datetime",
    "channel": "push|email|sms"
  }
}
```

#### 7. recurring.instance.created

**Topic**: `recurring-task-events`
**Publisher**: Recurring Task Service
**Consumers**: Notification Service, Audit Log Service

```json
{
  "eventType": "recurring.instance.created",
  "eventVersion": "1.0",
  "data": {
    "taskId": "uuid",
    "recurringTaskId": "uuid",
    "title": "string",
    "dueDate": "ISO 8601 datetime",
    "nextExecutionTime": "ISO 8601 datetime"
  }
}
```

---

## State Store Schemas

### Idempotency Keys

**Key Pattern**: `processed_events:{service_name}:{event_id}`
**TTL**: 7 days (604800 seconds)

```json
{
  "processedAt": "ISO 8601 datetime",
  "eventType": "string",
  "eventVersion": "string",
  "result": {
    "status": "success|error",
    "message": "string"
  }
}
```

### Session State

**Key Pattern**: `session:{session_id}`
**TTL**: 1 hour (3600 seconds)

```json
{
  "sessionId": "uuid",
  "userId": "uuid",
  "conversationId": "uuid",
  "createdAt": "ISO 8601 datetime",
  "lastAccessedAt": "ISO 8601 datetime",
  "context": {
    "pendingClarification": "object",
    "lastIntent": "string"
  }
}
```

### Cache Entries

**Key Pattern**: `cache:{resource_type}:{resource_id}`
**TTL**: 5 minutes (300 seconds)

```json
{
  "value": "any",
  "cachedAt": "ISO 8601 datetime"
}
```

---

## Service Boundaries

| Entity | Owner Service | Storage | Access Pattern |
|--------|--------------|---------|----------------|
| Task | Task Service (Phase II/III) | PostgreSQL | Direct DB access (owner only) |
| RecurringTask | Recurring Task Service | PostgreSQL | Direct DB access (owner only) |
| Reminder | Notification Service | PostgreSQL | Direct DB access (owner only) |
| AuditLog | Audit Log Service | PostgreSQL | Append-only (owner only) |
| ChatConversation | Chat API Service | PostgreSQL | Direct DB access (owner only) |
| ChatMessage | Chat API Service | PostgreSQL | Direct DB access (owner only) |

**Cross-Service Communication**: Events only (no direct database access)

---

## Validation Summary

| Entity | Key Validations |
|--------|----------------|
| Task | title (1-200 chars), status enum, priority enum, due_date future |
| RecurringTask | recurrence_pattern enum, next_execution_time future |
| Reminder | reminder_time future, reminder_type enum, status enum |
| AuditLog | immutable, all fields required |
| ChatConversation | user_id required |
| ChatMessage | role enum, content (1-10000 chars) |

---

**Data Model Status**: ✅ COMPLETE - Ready for implementation

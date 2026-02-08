# Research: Advanced Cloud Todo Chatbot

**Feature**: 005-cloud-todo-chatbot
**Date**: 2026-02-02
**Status**: Complete

## Overview

This document consolidates research findings for Phase V cloud-native todo chatbot implementation. Research focused on resolving technical unknowns identified in the planning phase.

---

## 1. Natural Language Processing for Intent Parsing

### Decision: Hybrid Approach (Rule-Based + LLM Fallback)

**Rationale**:
- Most task commands follow predictable patterns (create, update, delete, search)
- Rule-based parsing provides fast response times (<10ms) and zero cost for common cases
- LLM fallback (GPT-4o-mini or Gemini 2.5 Flash) handles ambiguous and complex commands
- Cost-effective: 80% of requests use free rule-based parsing, 20% use LLM
- Achieves 90%+ accuracy with graceful degradation

**Primary Library**: spaCy (en_core_web_sm) for rule-based parsing

**Fallback Library**: Anthropic Claude API or OpenAI GPT-4o-mini for LLM-based parsing

**Date/Time Parsing**: dateparser library for natural language date expressions

**Implementation Pattern**:
```python
# Rule-based parser for common patterns
class TaskParser:
    - Intent patterns: regex-based (create, update, delete, list)
    - Priority extraction: keyword matching (high, medium, low)
    - Date parsing: dateparser + spaCy NER
    - Tag extraction: hashtags + category keywords
    - Confidence scoring: based on extracted fields

# LLM fallback for ambiguous cases
class LLMTaskParser:
    - Model: GPT-4o-mini or Gemini 2.5 Flash
    - Structured output: JSON schema with Pydantic validation
    - Context-aware: multi-turn conversation support
    - Clarification handling: asks targeted questions

# Hybrid orchestrator
class HybridTaskParser:
    - Try rule-based first (confidence threshold: 0.7)
    - Fall back to LLM if confidence < 0.7
    - Request clarification if both fail
```

**Performance Expectations**:
- Rule-based latency: <10ms
- LLM latency: 100-300ms
- Average latency: ~70ms
- Cost per request: ~$0.0002

**Alternatives Considered**:
- **Rasa NLU**: Rejected due to complexity and training data requirements
- **Pure LLM**: Rejected due to higher latency (200-500ms) and cost
- **Pure Rule-Based**: Rejected due to poor handling of ambiguous commands

---

## 2. Integration Testing for Event-Driven Microservices

### Decision: Testcontainers + Real Dapr Sidecars + pytest-asyncio

**Rationale**:
- Testcontainers provides consistent, isolated test environments for Kafka and Redis
- Real Dapr sidecars in integration tests catch configuration issues early
- pytest-asyncio aligns with existing FastAPI testing patterns
- Enables end-to-end event flow testing with realistic infrastructure

**Testing Framework Stack**:
- **Testcontainers**: Docker containers for Kafka, Redis, PostgreSQL
- **pytest + pytest-asyncio**: Async test execution
- **Dapr CLI**: Real Dapr sidecars for integration tests
- **hypothesis**: Property-based testing for event handlers
- **pytest-timeout**: Prevent hanging tests in async scenarios

**Testing Patterns**:

1. **End-to-End Event Flow Testing**:
   - Publish event → Wait for consumption → Verify state changes
   - Validates complete workflows (e.g., task.created → reminder.scheduled)
   - Timeout: 2 seconds (allows for NFR-002: <500ms processing time)

2. **Idempotency Testing**:
   - Publish duplicate events (same eventId)
   - Verify exactly-once processing via state store checks
   - Validates FR-024 (idempotent services)

3. **Out-of-Order Event Testing**:
   - Publish events in non-chronological order
   - Verify correct state reconstruction
   - Validates eventual consistency handling

4. **Delivery Guarantee Testing**:
   - Simulate consumer crashes before offset commit
   - Verify event redelivery and idempotent handling
   - Validates FR-029 (at-least-once delivery)

5. **Event Schema Validation**:
   - Test invalid event schemas
   - Verify rejection and DLQ routing
   - Validates FR-008 (required event fields)

**Test Structure**:
```
tests/
├── unit/                    # Fast, isolated tests (<1s)
├── integration/             # Service + infrastructure tests (<30s)
├── e2e/                     # Full system tests (<60s)
├── contract/                # Schema validation tests
├── performance/             # Load and latency tests
├── fixtures/                # Reusable test fixtures
├── builders/                # Test data builders
├── helpers/                 # Async test helpers
└── components/              # Test Dapr components
```

**Key Test Helpers**:
- `wait_for_event()`: Poll topic for specific event with timeout
- `wait_for_condition()`: Poll for state change with timeout
- `EventBuilder`: Fluent API for creating test events
- `IdempotentEventHandler`: Reusable idempotency logic

**Alternatives Considered**:
- **Embedded Kafka**: Rejected due to limited feature parity with real Kafka
- **Mock Dapr SDK**: Used for unit tests only, not integration tests
- **Manual Docker Compose**: Rejected in favor of Testcontainers for better cleanup

---

## 3. MCP (Model Context Protocol) Integration with FastAPI

### Decision: Embedded MCP Tools in FastAPI Chat API

**Rationale**:
- Simpler architecture than separate MCP server
- Direct integration with Dapr Pub/Sub for event publishing
- No additional service to manage or deploy
- Aligns with Phase V event-driven architecture

**MCP Library**: Official `mcp` Python SDK (if available) or custom implementation

**Integration Pattern**: Embedded MCP tools with Claude API for intent parsing

**MCP Tool Definitions**:
```python
# Tool schema using Pydantic + JSON Schema
class TaskCreateTool:
    name: "create_task"
    description: "Create a new task with title, priority, due date, tags, recurrence"
    input_schema: {
        "type": "object",
        "properties": {
            "title": {"type": "string", "description": "Task title"},
            "priority": {"type": "string", "enum": ["low", "medium", "high"]},
            "due_date": {"type": "string", "format": "date-time"},
            "tags": {"type": "array", "items": {"type": "string"}},
            "recurrence": {"type": "string"}
        },
        "required": ["title"]
    }

# Similar tools: update_task, delete_task, search_tasks, list_tasks, complete_task
```

**Tool Invocation Flow**:
1. User sends chat message
2. Parse intent using Claude API with tool use
3. Validate tool input against schema (Pydantic)
4. Publish event to Kafka via Dapr Pub/Sub (async, 202 Accepted)
5. Return conversational response to user

**Intent Parsing with Claude**:
```python
# Use Claude API with native tool use support
response = client.messages.create(
    model="claude-3-5-sonnet-20241022",
    tools=MCP_TOOLS,  # Pass MCP tool definitions
    messages=[{"role": "user", "content": user_message}]
)

# Claude returns tool_use content block with tool name and arguments
for block in response.content:
    if block.type == "tool_use":
        tool_name = block.name
        tool_input = block.input
```

**Event-Driven Tool Invocation**:
- All MCP tools publish events to Kafka (no synchronous API calls)
- Chat API returns 202 Accepted immediately
- Task Service consumes events and processes asynchronously
- Aligns with Phase V principle XXIV (asynchronous advanced features)

**Best Practices**:
- Clear, unambiguous tool descriptions with examples
- JSON Schema validation for all tool inputs
- Correlation IDs for distributed tracing
- Idempotency keys for event deduplication
- Graceful handling of ambiguous commands (clarifying questions)

**Alternatives Considered**:
- **Separate MCP Server**: Rejected due to added complexity
- **Direct API Calls**: Rejected due to Phase V async requirement
- **Local NLP Models**: Rejected due to lower accuracy than Claude API

---

## 4. Dapr Pub/Sub and State Store Best Practices

### Decision: Dapr Pub/Sub for Kafka + Dapr State Store for Redis

**Rationale**:
- Dapr abstraction enables environment portability (local Minikube vs cloud)
- No direct Kafka or Redis SDKs in application code (Phase V principle XXII)
- Simplified configuration via Dapr Components
- Built-in retry, idempotency, and observability

### Dapr Pub/Sub Configuration

**Local Development (Redpanda Docker)**:
```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: redpanda-pubsub
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  - name: brokers
    value: "redpanda-0.redpanda.default.svc.cluster.local:9092"
  - name: authType
    value: "none"
  - name: consumerGroup
    value: "{appId}"
  - name: enableIdempotence
    value: "true"
  - name: initialOffset
    value: "newest"
```

**Production (Redpanda Cloud)**:
```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: redpanda-pubsub
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  - name: brokers
    value: "seed-{cluster-id}.cloud.redpanda.com:9092"
  - name: authType
    value: "sasl_scram_sha256"
  - name: saslUsername
    secretKeyRef:
      name: redpanda-credentials
      key: username
  - name: saslPassword
    secretKeyRef:
      name: redpanda-credentials
      key: password
  - name: enableTLS
    value: "true"
  - name: compressionType
    value: "snappy"
  - name: acks
    value: "all"
```

### Event Schema Design

**Base Event Schema**:
```json
{
  "eventId": "uuid (idempotency key)",
  "eventType": "{domain}.{entity}.{action}",
  "eventVersion": "major.minor (semantic versioning)",
  "timestamp": "ISO 8601 UTC",
  "source": "service-name",
  "userId": "uuid (for authorization)",
  "data": {},
  "metadata": {
    "correlationId": "uuid (trace ID)",
    "causationId": "uuid (parent event ID)"
  }
}
```

**Versioning Strategy**:
- Minor version (1.0 → 1.1): Backward-compatible changes (add optional fields)
- Major version (1.0 → 2.0): Breaking changes (remove/rename fields)
- Consumers support multiple versions within same major version

### Idempotency Patterns

**Pattern 1: Event Deduplication with TTL**:
```python
# Check if event already processed
idempotency_key = f"processed_events:{service_name}:{event_id}"
state = await dapr_client.get_state("statestore", idempotency_key)

if state.data:
    return {"status": "DUPLICATE"}

# Process event
result = await handler_func(event)

# Mark as processed with 7-day TTL
await dapr_client.save_state(
    "statestore",
    idempotency_key,
    json.dumps({"processedAt": timestamp, "result": result}),
    metadata={"ttlInSeconds": "604800"}
)
```

**Pattern 2: Transactional Outbox**:
- Combine state update + outbox storage in single transaction
- Publish event after transaction commits
- Retry from outbox if publish fails

### Dapr State Store Configuration

**Redis State Store**:
```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
spec:
  type: state.redis
  version: v1
  metadata:
  - name: redisHost
    value: "redis-master.default.svc.cluster.local:6379"
  - name: redisPassword
    secretKeyRef:
      name: redis-credentials
      key: password
  - name: maxRetries
    value: "3"
  - name: poolSize
    value: "20"
```

**State Store Patterns**:
- **Caching**: `get_or_compute()` with TTL
- **Session Management**: Session storage with auto-expiry
- **Idempotency**: Event deduplication with 7-day TTL
- **Distributed Locking**: User-level locks for strict ordering

### Event Ordering and Partitioning

**Partition Key Strategy**:
- Use `userId` as partition key for user-scoped events
- Ensures ordering within same user's events
- Events for different users may be processed out of order

```python
await dapr_client.publish_event(
    pubsub_name="redpanda-pubsub",
    topic_name=event_type,
    data=json.dumps(event),
    metadata={"partitionKey": user_id}
)
```

**Alternatives Considered**:
- **Direct Kafka SDK**: Rejected due to Phase V principle XXIII
- **Direct Redis SDK**: Rejected due to Phase V principle XXII
- **In-Memory State**: Rejected due to stateless container requirement

---

## Summary of Technical Decisions

| Component | Decision | Rationale |
|-----------|----------|-----------|
| **Intent Parsing** | Hybrid (spaCy + Claude API) | Fast, cost-effective, high accuracy |
| **Testing Framework** | Testcontainers + pytest-asyncio | Consistent environments, async support |
| **MCP Integration** | Embedded in FastAPI | Simpler architecture, event-driven |
| **Event Streaming** | Dapr Pub/Sub + Redpanda | Portable, no direct SDK usage |
| **State Management** | Dapr State Store + Redis | Idempotency, caching, sessions |
| **Idempotency** | State Store + TTL | Exactly-once semantics |
| **Event Schema** | JSON Schema + Versioning | Backward compatibility, validation |

---

## Next Steps

1. ✅ Research complete
2. → Proceed to Phase 1: Design & Contracts
   - Generate data-model.md (entity schemas, event schemas)
   - Generate contracts/ (Chat API OpenAPI, MCP tools, event schemas)
   - Generate quickstart.md (developer onboarding guide)
   - Update agent context

---

**Research Status**: ✅ COMPLETE - All technical unknowns resolved

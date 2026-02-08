# Phase V Cloud-Native Architecture Constitution

**Feature Branch**: `004-phase-v-cloud-native`
**Created**: 2026-02-01
**Status**: Active
**Purpose**: Define the foundational principles, patterns, and constraints for Phase V event-driven microservices architecture

---

## Core Principles

### 1. Event-Driven Architecture First

**Principle**: All inter-service communication MUST be asynchronous and event-driven by default.

**Rationale**: Event-driven architecture provides loose coupling, scalability, and resilience. Services should react to events rather than making synchronous calls, enabling independent scaling and deployment.

**Constraints**:
- Services MUST publish domain events for all state changes
- Services MUST NOT make direct HTTP calls to other services for business logic
- Synchronous communication is ONLY permitted for:
  - Health checks and readiness probes
  - Administrative operations (metrics, debugging)
  - External API gateways serving client requests
- All business workflows MUST be orchestrated via events

**Validation**:
- Architecture diagrams show event flows, not service-to-service calls
- Code reviews verify no direct service dependencies
- Integration tests validate event-driven workflows

---

### 2. Dapr as Infrastructure Abstraction Layer

**Principle**: All infrastructure concerns (pub/sub, state management, service invocation, secrets) MUST be abstracted through Dapr.

**Rationale**: Dapr provides portable, cloud-agnostic building blocks that prevent vendor lock-in and simplify infrastructure complexity. Applications remain infrastructure-agnostic.

**Constraints**:
- Services MUST use Dapr sidecars for all infrastructure interactions
- Services MUST NOT directly import cloud provider SDKs (AWS SDK, Azure SDK, etc.)
- State management MUST use Dapr State API, not direct database calls
- Pub/sub MUST use Dapr Pub/Sub API, not direct Kafka/Redis clients
- Service-to-service calls (when necessary) MUST use Dapr Service Invocation
- Secrets MUST be accessed via Dapr Secrets API

**Validation**:
- Dependency analysis shows no cloud provider SDKs in application code
- All Kubernetes pods have Dapr sidecar annotations
- Configuration uses Dapr Component YAML files

---

### 3. Kafka (Redpanda) as Event Backbone

**Principle**: Kafka (via Redpanda) is the authoritative event streaming platform for all domain events.

**Rationale**: Kafka provides durable, ordered, replayable event streams with high throughput. Redpanda offers Kafka-compatible API with simpler operations and lower resource requirements.

**Constraints**:
- All domain events MUST be published to Kafka topics
- Topic naming MUST follow convention: `{domain}.{entity}.{event-type}` (e.g., `habits.habit.created`)
- Events MUST be immutable and append-only
- Event schemas MUST be versioned and backward-compatible
- Consumers MUST be idempotent (handle duplicate events gracefully)
- Event retention MUST be configured per topic based on business requirements

**Validation**:
- All topics follow naming convention
- Event schemas are documented in contracts/events/
- Consumer code includes idempotency checks

---

### 4. Microservices Bounded by Domain

**Principle**: Services MUST be decomposed along domain boundaries, not technical layers.

**Rationale**: Domain-driven design ensures services have clear ownership, minimal coupling, and high cohesion. Each service owns its data and business logic.

**Constraints**:
- Each service MUST own its database/state store (no shared databases)
- Service boundaries MUST align with business capabilities (habits, analytics, notifications, etc.)
- Services MUST expose well-defined contracts (APIs and events)
- Cross-service queries MUST use eventual consistency patterns (CQRS, event sourcing)
- Services MUST be independently deployable

**Validation**:
- Each service has its own database schema/namespace
- No foreign key relationships across service databases
- Service dependency graph shows minimal coupling

---

### 5. Backward Compatibility with Phase IV

**Principle**: Phase V MUST maintain backward compatibility with Phase IV monolithic deployment.

**Rationale**: Incremental migration reduces risk. Phase IV infrastructure (Docker, Helm, Kubernetes) remains operational while Phase V adds event-driven capabilities.

**Constraints**:
- Phase IV monolithic services MUST continue to function unchanged
- Phase V services MUST be deployed alongside Phase IV services
- Shared resources (database, secrets) MUST be accessible to both phases
- Migration MUST be feature-flagged and reversible
- Phase IV can be deprecated only after Phase V is fully validated

**Validation**:
- Phase IV Helm chart deploys successfully
- Phase V Helm chart deploys alongside Phase IV without conflicts
- Feature flags control Phase IV vs Phase V routing

---

## Architectural Patterns

### Event Sourcing (Optional, Future)

**Pattern**: Store state changes as a sequence of events rather than current state.

**When to Use**: For audit trails, temporal queries, or complex state reconstruction.

**Constraints**:
- Event store MUST be append-only
- Events MUST be immutable
- State reconstruction MUST be deterministic

**Phase V Scope**: NOT required for initial implementation. Use traditional state management via Dapr State API.

---

### CQRS (Command Query Responsibility Segregation)

**Pattern**: Separate read and write models for different performance and consistency requirements.

**When to Use**: When read and write patterns differ significantly (e.g., analytics vs transactional).

**Constraints**:
- Write model handles commands and publishes events
- Read model subscribes to events and builds optimized views
- Read models accept eventual consistency

**Phase V Scope**: Implement for analytics service (read-heavy) but not for core habit tracking (simple CRUD).

---

### Saga Pattern for Distributed Transactions

**Pattern**: Coordinate multi-service workflows using compensating transactions.

**When to Use**: When a business operation spans multiple services and requires rollback capability.

**Constraints**:
- Each step MUST have a compensating action
- Saga state MUST be persisted
- Timeouts and retries MUST be configured

**Phase V Scope**: Implement for habit completion workflow (habit service → analytics service → notification service).

---

## Technology Standards

### Programming Languages

- **Backend Services**: Python 3.12+ (FastAPI) - maintains consistency with Phase IV
- **Event Schemas**: JSON Schema or Avro for validation
- **Infrastructure**: YAML for Kubernetes/Dapr manifests, Helm for packaging

### Frameworks and Libraries

- **Web Framework**: FastAPI (async-first, OpenAPI support)
- **Dapr SDK**: `dapr-ext-fastapi` for Python integration
- **Event Serialization**: JSON (human-readable) or Avro (compact, schema evolution)
- **Testing**: pytest, hypothesis (property-based testing), testcontainers (integration tests)

### Infrastructure Components

- **Container Runtime**: Docker 24+
- **Orchestration**: Kubernetes 1.28+
- **Service Mesh**: Dapr 1.12+ (sidecar pattern)
- **Event Streaming**: Redpanda 23.3+ (Kafka-compatible)
- **State Store**: Redis 7+ (via Dapr State API)
- **Secrets Management**: Kubernetes Secrets (via Dapr Secrets API)
- **Package Manager**: Helm 3.12+

---

## Service Decomposition Strategy

### Phase V Services

#### 1. Habit Service (Core Domain)
- **Responsibility**: Manage habit definitions (CRUD)
- **Events Published**: `habits.habit.created`, `habits.habit.updated`, `habits.habit.deleted`
- **State**: Habit definitions (name, description, user_id)
- **API**: REST API for habit management

#### 2. Completion Service (Core Domain)
- **Responsibility**: Track daily habit completions
- **Events Published**: `habits.completion.recorded`, `habits.completion.updated`
- **Events Consumed**: `habits.habit.deleted` (cleanup completions)
- **State**: Completion records (habit_id, date, status)
- **API**: REST API for completion tracking

#### 3. Analytics Service (Supporting Domain)
- **Responsibility**: Calculate streaks, generate reports
- **Events Consumed**: `habits.completion.recorded`, `habits.completion.updated`
- **State**: Aggregated analytics (streaks, weekly/monthly stats)
- **API**: REST API for analytics queries
- **Pattern**: CQRS read model

#### 4. Notification Service (Supporting Domain)
- **Responsibility**: Send reminders and achievement notifications
- **Events Consumed**: `habits.completion.recorded`, `analytics.streak.milestone`
- **State**: Notification preferences, delivery status
- **API**: REST API for notification preferences

#### 5. API Gateway (Infrastructure)
- **Responsibility**: Route client requests to appropriate services
- **Pattern**: Backend for Frontend (BFF)
- **Technology**: FastAPI with Dapr service invocation
- **Authentication**: JWT validation (shared with Phase IV)

---

## Event Schema Standards

### Event Structure

All events MUST follow this structure:

```json
{
  "eventId": "uuid-v4",
  "eventType": "habits.habit.created",
  "eventVersion": "1.0",
  "timestamp": "2026-02-01T12:00:00Z",
  "source": "habit-service",
  "userId": "user-uuid",
  "data": {
    // Event-specific payload
  },
  "metadata": {
    "correlationId": "uuid-v4",
    "causationId": "uuid-v4"
  }
}
```

### Event Naming Convention

- **Format**: `{domain}.{entity}.{action}`
- **Domain**: Business domain (habits, analytics, notifications)
- **Entity**: Domain entity (habit, completion, streak)
- **Action**: Past tense verb (created, updated, deleted, recorded)

### Event Versioning

- **Semantic Versioning**: Major.Minor (e.g., 1.0, 1.1, 2.0)
- **Breaking Changes**: Increment major version
- **Backward-Compatible Changes**: Increment minor version
- **Consumers**: MUST handle multiple versions gracefully

---

## Security Standards

### Authentication and Authorization

- **Authentication**: JWT tokens (shared with Phase IV)
- **Authorization**: User-scoped data isolation (userId in events)
- **Service-to-Service**: Dapr mTLS for inter-service communication
- **API Gateway**: Validates JWT before routing to services

### Data Privacy

- **PII Handling**: Minimize PII in events (use user IDs, not emails)
- **Encryption**: TLS for all network communication
- **Secrets**: Never log or expose secrets in events or logs

---

## Observability Standards

### Logging

- **Format**: Structured JSON logs
- **Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Context**: Include correlationId, userId, eventId in all logs

### Metrics

- **Event Metrics**: Publish rate, consume rate, lag
- **Service Metrics**: Request rate, latency, error rate
- **Infrastructure Metrics**: CPU, memory, disk, network

### Tracing

- **Distributed Tracing**: Dapr OpenTelemetry integration
- **Trace Context**: Propagate via event metadata (correlationId)

---

## Testing Standards

### Unit Tests

- **Coverage**: Minimum 80% code coverage
- **Scope**: Business logic, event handlers, state management
- **Mocking**: Mock Dapr SDK calls

### Integration Tests

- **Scope**: End-to-end event flows across services
- **Infrastructure**: Use testcontainers for Redpanda, Redis
- **Validation**: Verify event publishing, consumption, idempotency

### Contract Tests

- **Scope**: Validate event schemas and API contracts
- **Tools**: JSON Schema validation, Pact (consumer-driven contracts)

---

## Deployment Standards

### Kubernetes Resources

- **Dapr Annotations**: All pods MUST have Dapr sidecar annotations
- **Resource Limits**: CPU and memory limits MUST be defined
- **Health Probes**: Liveness and readiness probes MUST be configured
- **Labels**: Consistent labeling for service discovery

### Helm Charts

- **Structure**: One chart per service, umbrella chart for full deployment
- **Values**: Environment-specific values files (local, staging, production)
- **Dependencies**: Declare dependencies on infrastructure charts (Redpanda, Redis)

### Configuration Management

- **Dapr Components**: Define pub/sub, state store, secrets as Dapr Components
- **Environment Variables**: Minimize env vars, prefer Dapr configuration
- **Secrets**: Use Kubernetes Secrets via Dapr Secrets API

---

## Migration Strategy

### Phase IV to Phase V Transition

1. **Deploy Phase V alongside Phase IV** (no replacement)
2. **Feature flag** to route traffic to Phase V services
3. **Dual-write** events during transition (Phase IV publishes events)
4. **Validate** Phase V behavior matches Phase IV
5. **Gradually increase** Phase V traffic percentage
6. **Deprecate Phase IV** only after 100% Phase V validation

### Rollback Plan

- **Feature flag** to revert to Phase IV
- **Phase IV services** remain deployed and operational
- **Data consistency** ensured via event replay if needed

---

## Success Criteria

### Technical Metrics

- **Event Latency**: P95 < 100ms from publish to consume
- **Service Availability**: 99.9% uptime per service
- **Event Throughput**: Support 1000 events/second
- **Resource Efficiency**: Total resource usage < 4GB RAM, 4 CPU cores

### Operational Metrics

- **Deployment Time**: < 10 minutes for full Phase V deployment
- **Rollback Time**: < 5 minutes to revert to Phase IV
- **Incident Response**: < 15 minutes to diagnose issues via observability

### Business Metrics

- **Feature Parity**: 100% Phase IV features available in Phase V
- **User Experience**: No degradation in latency or reliability
- **Developer Experience**: Reduced complexity for adding new features

---

## Constraints and Limitations

### Out of Scope for Phase V

- **Multi-tenancy**: Single-tenant architecture (one deployment per user group)
- **Global Distribution**: Single-region deployment
- **Advanced Event Sourcing**: Use traditional state management
- **Complex Sagas**: Limit to simple 2-3 step workflows
- **Real-time Streaming Analytics**: Batch analytics sufficient

### Technical Debt Accepted

- **Eventual Consistency**: Accept eventual consistency for analytics
- **Manual Schema Management**: No schema registry (future enhancement)
- **Basic Observability**: Logs and metrics, no advanced APM

---

## Governance and Review

### Architecture Decision Records (ADRs)

- **Requirement**: All significant architectural decisions MUST be documented as ADRs
- **Location**: `specs/004-phase-v-cloud-native/adrs/`
- **Format**: Markdown with context, decision, consequences

### Code Review Standards

- **Event Schema Changes**: Require architecture review
- **New Services**: Require design review before implementation
- **Dapr Component Changes**: Require infrastructure review

### Compliance Checkpoints

- **Before Implementation**: Validate plan against constitution
- **During Implementation**: Code reviews enforce standards
- **Before Deployment**: Architecture review validates compliance

---

## Revision History

| Version | Date       | Author | Changes |
|---------|------------|--------|---------|
| 1.0     | 2026-02-01 | Claude | Initial constitution for Phase V |

---

**This constitution is the authoritative source for Phase V architectural decisions. All design artifacts, implementation plans, and code MUST comply with these principles and standards.**

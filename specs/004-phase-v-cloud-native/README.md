# Phase V Cloud-Native Event-Driven Architecture - Specifications

**Feature Branch**: `004-phase-v-cloud-native`
**Created**: 2026-02-01
**Status**: Specification Complete - Ready for Planning
**Methodology**: SpecKit Plus

---

## Overview

Phase V transforms the Phase IV monolithic Kubernetes deployment into a cloud-native, event-driven microservices architecture using:

- **Event-Driven Architecture**: Asynchronous communication via Kafka (Redpanda)
- **Dapr Integration**: Infrastructure abstraction for portability
- **Microservices Decomposition**: Independent services (habit, completion, analytics, notification)
- **Kubernetes + Helm**: Container orchestration and deployment
- **Backward Compatibility**: Coexists with Phase IV for incremental migration

---

## Specification Artifacts

### 1. Constitution (constitution.md)

**Purpose**: Foundational principles, patterns, and constraints

**Key Sections**:
- Core Principles (Event-Driven First, Dapr Abstraction, Kafka Backbone, Domain Boundaries, Backward Compatibility)
- Architectural Patterns (Event Sourcing, CQRS, Saga Pattern)
- Technology Standards (Languages, Frameworks, Infrastructure)
- Service Decomposition Strategy (5 services: habit, completion, analytics, notification, API gateway)
- Event Schema Standards (Structure, Naming, Versioning)
- Security Standards (Authentication, Authorization, Encryption)
- Observability Standards (Logging, Metrics, Tracing)
- Testing Standards (Unit, Integration, Contract Tests)
- Deployment Standards (Kubernetes, Helm, Dapr Components)
- Migration Strategy (Phase IV → Phase V transition, Rollback plan)

**Status**: ✅ Complete

---

### 2. Feature Specification (spec.md)

**Purpose**: Define WHAT to build (user-focused requirements)

**Key Sections**:
- **User Stories** (5 prioritized stories):
  1. Event-Driven Habit Completion Workflow (P1)
  2. Dapr-Abstracted Infrastructure (P2)
  3. Microservices Decomposition (P3)
  4. Kafka Event Streaming with Redpanda (P4)
  5. Backward Compatibility with Phase IV (P5)
- **Requirements** (44 Functional Requirements, 28 Non-Functional Requirements):
  - Event-Driven Communication (FR-001 to FR-010)
  - Dapr Integration (FR-011 to FR-017)
  - Microservices (FR-018 to FR-024)
  - Kafka/Redpanda (FR-025 to FR-030)
  - State Management (FR-031 to FR-034)
  - API Gateway (FR-035 to FR-039)
  - Backward Compatibility (FR-040 to FR-044)
  - Performance (NFR-001 to NFR-005)
  - Scalability (NFR-006 to NFR-009)
  - Reliability (NFR-010 to NFR-014)
  - Observability (NFR-015 to NFR-019)
  - Security (NFR-020 to NFR-024)
  - Resource Requirements (NFR-025 to NFR-028)
- **Success Criteria** (15 measurable outcomes)
- **Architecture Overview** (High-level diagrams and event flows)

**Status**: ✅ Complete

---

### 3. Data Model (data-model.md)

**Purpose**: Define event schemas, state structures, and data contracts

**Key Sections**:
- **Base Event Structure**: Standard fields for all events
- **Habit Domain Events** (3 events):
  - habits.habit.created (v1.0)
  - habits.habit.updated (v1.0)
  - habits.habit.deleted (v1.0)
- **Completion Domain Events** (2 events):
  - habits.completion.recorded (v1.0)
  - habits.completion.updated (v1.0)
- **Analytics Domain Events** (2 events):
  - analytics.streak.updated (v1.0)
  - analytics.streak.milestone (v1.0)
- **State Structures** (4 services):
  - Habit Service State (Redis db0)
  - Completion Service State (Redis db1)
  - Analytics Service State (Redis db2)
  - Notification Service State (Redis db3)
- **Event Retention Policies**: Per-topic retention configuration
- **Idempotency Strategy**: Event deduplication using eventId
- **Schema Evolution Strategy**: Backward-compatible and breaking changes

**Status**: ✅ Complete

---

### 4. API Contracts (contracts/api/)

**Purpose**: Define REST API contracts for client-service communication

**Files**:
- **api-gateway.md**: Complete API Gateway contract with all endpoints

**Key Sections**:
- Authentication (JWT Bearer Token)
- Habit Management Endpoints (POST, GET, PUT, DELETE /habits)
- Completion Management Endpoints (POST, PUT, GET /completions)
- Analytics Endpoints (GET /analytics/streaks, /analytics/reports/weekly, /analytics/reports/monthly)
- Notification Endpoints (GET /notifications, PUT /notifications/{id}/read)
- Health Endpoints (GET /health, /ready)
- Error Response Format
- Rate Limiting (100 req/min, 1000 req/hour)
- Versioning Strategy
- CORS Configuration
- Request/Response Examples

**Status**: ✅ Complete

---

### 5. Event Contracts (contracts/events/)

**Purpose**: Define event-driven communication contracts

**Files**:
- **event-contracts.md**: Complete event contracts for all domain events

**Key Sections**:
- Event Publishing Contract (Publisher responsibilities, example code)
- Event Consumption Contract (Consumer responsibilities, example code)
- Event Catalog (7 events with full specifications)
- Event Ordering Guarantees (Per-partition, cross-partition)
- Event Delivery Guarantees (At-least-once, idempotency)
- Event Retry and Dead Letter Queue (Retry policy, DLQ schema)
- Event Schema Validation (JSON Schema examples)
- Event Versioning Strategy (Minor vs major versions)
- Event Monitoring and Observability (Metrics, logging, tracing)
- Testing Contracts (Contract tests, idempotency tests)
- Security Considerations (Authorization, encryption, PII handling)

**Status**: ✅ Complete

---

## Architecture Summary

### Microservices

1. **Habit Service**
   - Responsibility: Manage habit definitions (CRUD)
   - Events Published: habits.habit.created, habits.habit.updated, habits.habit.deleted
   - State Store: Redis db0
   - API: REST API for habit management

2. **Completion Service**
   - Responsibility: Track daily habit completions
   - Events Published: habits.completion.recorded, habits.completion.updated
   - Events Consumed: habits.habit.deleted
   - State Store: Redis db1
   - API: REST API for completion tracking

3. **Analytics Service**
   - Responsibility: Calculate streaks, generate reports
   - Events Published: analytics.streak.updated, analytics.streak.milestone
   - Events Consumed: habits.completion.recorded, habits.completion.updated
   - State Store: Redis db2
   - API: REST API for analytics queries
   - Pattern: CQRS read model

4. **Notification Service**
   - Responsibility: Send reminders and achievement notifications
   - Events Consumed: analytics.streak.milestone
   - State Store: Redis db3
   - API: REST API for notification preferences

5. **API Gateway**
   - Responsibility: Route client requests, aggregate responses
   - Technology: FastAPI with Dapr service invocation
   - Authentication: JWT validation

### Infrastructure Components

- **Dapr 1.12+**: Service mesh for infrastructure abstraction
- **Redpanda 23.3+**: Kafka-compatible event streaming platform
- **Redis 7+**: State store for Dapr State API
- **Kubernetes 1.28+**: Container orchestration
- **Helm 3.12+**: Package management
- **PostgreSQL**: Shared database (backward compatibility with Phase IV)

### Event Flow Example

```
User marks habit complete
    ↓
API Gateway (JWT validation)
    ↓
Completion Service (Dapr Service Invocation)
    ↓ Save to Redis (Dapr State API)
    ↓ Publish event (Dapr Pub/Sub API)
    ↓
Redpanda (habits.completion.recorded topic)
    ↓
Analytics Service (consume event)
    ↓ Calculate streak
    ↓ Save to Redis (Dapr State API)
    ↓ Publish events (Dapr Pub/Sub API)
    ↓
Redpanda (analytics.streak.updated, analytics.streak.milestone topics)
    ↓
Notification Service (consume milestone event)
    ↓ Send notification
```

---

## Key Design Decisions

### 1. Dapr for Infrastructure Abstraction

**Decision**: Use Dapr for all infrastructure interactions (pub/sub, state, secrets, service invocation)

**Rationale**:
- Cloud-agnostic (no vendor lock-in)
- Simplified infrastructure complexity
- Portable across environments
- Built-in observability and resilience

**Trade-offs**:
- Additional sidecar overhead (CPU, memory)
- Learning curve for Dapr concepts
- Dependency on Dapr project maturity

---

### 2. Redpanda Instead of Kafka

**Decision**: Use Redpanda as the Kafka-compatible event streaming platform

**Rationale**:
- Kafka-compatible API (no code changes)
- Simpler operations (no ZooKeeper)
- Lower resource requirements (< 1GB RAM)
- Better performance for small clusters

**Trade-offs**:
- Smaller ecosystem than Kafka
- Less mature than Kafka (but production-ready)

---

### 3. Redis for State Management

**Decision**: Use Redis as the Dapr state store

**Rationale**:
- Fast in-memory storage
- Simple key-value model
- Dapr Redis component well-supported
- Suitable for local development

**Trade-offs**:
- Not durable by default (need persistence configuration)
- Limited query capabilities (no SQL)
- Single-threaded (may bottleneck at scale)

---

### 4. CQRS for Analytics Service Only

**Decision**: Implement CQRS pattern only for analytics service, not for habit/completion services

**Rationale**:
- Analytics has different read/write patterns (read-heavy)
- Habit/completion services are simple CRUD (no need for CQRS complexity)
- Incremental adoption of CQRS

**Trade-offs**:
- Eventual consistency for analytics (acceptable)
- More complex analytics service implementation

---

### 5. Backward Compatibility with Phase IV

**Decision**: Phase V coexists with Phase IV, no replacement

**Rationale**:
- Incremental migration reduces risk
- Rollback capability if Phase V fails
- Gradual traffic shifting via feature flags

**Trade-offs**:
- Increased infrastructure complexity (two deployments)
- Shared database may cause contention
- Longer migration timeline

---

## Success Criteria Summary

Phase V is successful when:

1. ✅ **Deployment**: Complete Phase V architecture deploys to local Kubernetes in < 15 minutes
2. ✅ **Performance**: Event publishing latency < 100ms (P95), end-to-end workflow < 2 seconds (P95)
3. ✅ **Throughput**: System handles 1000 events/second without lag > 100 messages
4. ✅ **Scalability**: Each service scales independently (2-10 replicas) without code changes
5. ✅ **Reliability**: System survives single pod failures without data loss
6. ✅ **Portability**: Switching infrastructure providers requires only Dapr YAML changes
7. ✅ **Compatibility**: Phase IV and Phase V coexist with feature flag routing
8. ✅ **Rollback**: Rollback to Phase IV completes in < 5 minutes
9. ✅ **Idempotency**: All events processed exactly once (verified by duplicate injection tests)
10. ✅ **Observability**: Distributed tracing shows complete event flow
11. ✅ **Resource Efficiency**: Total usage < 4GB RAM, 4 CPU cores (local development)
12. ✅ **Infrastructure Abstraction**: 100% of infrastructure interactions use Dapr APIs
13. ✅ **Schema Validation**: Event schema validation catches breaking changes before deployment

---

## Next Steps

### 1. Planning Phase (plan.md)

Create technical implementation plan:
- Infrastructure setup (Dapr, Redpanda, Redis)
- Service implementation approach
- Dapr component configuration
- Kubernetes manifest structure
- Helm chart design
- Testing strategy
- Deployment workflow

### 2. Task Breakdown (tasks.md)

Break down implementation into actionable tasks:
- Infrastructure tasks (Dapr installation, Redpanda deployment, Redis deployment)
- Service implementation tasks (habit, completion, analytics, notification, API gateway)
- Configuration tasks (Dapr components, Kubernetes manifests, Helm charts)
- Testing tasks (unit tests, integration tests, contract tests)
- Documentation tasks (deployment guide, troubleshooting guide)

### 3. Implementation

Execute tasks following SpecKit Plus methodology:
- Implement services according to plan
- Write tests for all components
- Deploy to local Kubernetes
- Validate against success criteria

### 4. Validation

Verify Phase V meets all requirements:
- Functional testing (all user stories)
- Performance testing (latency, throughput)
- Reliability testing (failure scenarios)
- Compatibility testing (Phase IV coexistence)
- Observability testing (metrics, logs, traces)

---

## Compliance Checklist

### Constitution Compliance

- ✅ Event-Driven Architecture First: All inter-service communication is asynchronous
- ✅ Dapr as Infrastructure Abstraction: All infrastructure interactions use Dapr APIs
- ✅ Kafka (Redpanda) as Event Backbone: All domain events published to Kafka topics
- ✅ Microservices Bounded by Domain: Services aligned with business capabilities
- ✅ Backward Compatibility with Phase IV: Phase V coexists with Phase IV

### SpecKit Plus Compliance

- ✅ Constitution: Foundational principles and constraints defined
- ✅ Specification: User stories, requirements, and success criteria defined
- ✅ Data Model: Event schemas and state structures defined
- ✅ Contracts: API and event contracts defined
- ⏳ Plan: Technical implementation approach (next step)
- ⏳ Tasks: Actionable task breakdown (next step)
- ⏳ Implementation: Execute tasks (future step)
- ⏳ Validation: Verify against success criteria (future step)

### Kubernetes Best Practices

- ✅ Resource Limits: All services will have CPU and memory limits
- ✅ Health Probes: All services will have liveness and readiness probes
- ✅ Security: All services will run as non-root users
- ✅ Observability: All services will emit metrics, logs, and traces
- ✅ Scalability: All services will support horizontal scaling

---

## Risk Assessment

### High Risks

1. **Event Ordering Complexity**: Out-of-order events may cause incorrect streak calculations
   - Mitigation: Implement idempotency and handle out-of-order events gracefully

2. **Dapr Learning Curve**: Team may be unfamiliar with Dapr concepts
   - Mitigation: Provide Dapr training and documentation

3. **Eventual Consistency**: Analytics may be temporarily inconsistent
   - Mitigation: Set user expectations, implement refresh mechanisms

### Medium Risks

1. **Resource Constraints**: Local Kubernetes may run out of resources
   - Mitigation: Configure resource limits, use lightweight components (Redpanda)

2. **Phase IV/V Conflicts**: Shared database may cause contention
   - Mitigation: Use separate schemas/namespaces, monitor database performance

3. **Event Schema Evolution**: Breaking changes may break consumers
   - Mitigation: Implement versioning strategy, contract tests

### Low Risks

1. **Redpanda Maturity**: Redpanda is less mature than Kafka
   - Mitigation: Redpanda is production-ready, Kafka-compatible API allows switching

2. **Redis Durability**: Redis may lose data on crash
   - Mitigation: Configure Redis persistence (AOF or RDB)

---

## Document Status

| Document | Status | Completeness | Review Status |
|----------|--------|--------------|---------------|
| constitution.md | ✅ Complete | 100% | Ready for Review |
| spec.md | ✅ Complete | 100% | Ready for Review |
| data-model.md | ✅ Complete | 100% | Ready for Review |
| contracts/api/api-gateway.md | ✅ Complete | 100% | Ready for Review |
| contracts/events/event-contracts.md | ✅ Complete | 100% | Ready for Review |
| plan.md | ⏳ Pending | 0% | Not Started |
| tasks.md | ⏳ Pending | 0% | Not Started |

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-02-01 | Claude (Master Infrastructure Orchestrator) | Initial Phase V specifications created |

---

**Phase V Specification Status: COMPLETE ✅**

**Ready for Planning Phase**

All specification artifacts are complete and compliant with SpecKit Plus methodology and Phase V Constitution. The specifications provide a comprehensive foundation for implementing the cloud-native event-driven architecture.

**Next Action**: Create plan.md to define the technical implementation approach.

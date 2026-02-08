# Feature Specification: Phase V Cloud-Native Event-Driven Architecture

**Feature Branch**: `004-phase-v-cloud-native`
**Created**: 2026-02-01
**Status**: Draft
**Input**: User description: "Initialize Phase V Advanced Cloud Deployment specifications with event-driven microservices architecture, Dapr for infrastructure abstraction, Kafka (Redpanda) for event streaming, and Kubernetes + Helm for deployment. Build on existing Phase IV infrastructure."

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Event-Driven Habit Completion Workflow (Priority: P1)

As a user, I want my habit completions to trigger automatic analytics updates and notifications so that I receive immediate feedback on my progress without manual refreshes.

**Why this priority**: This is the core event-driven workflow that demonstrates the value of Phase V architecture. It validates the entire event pipeline from habit service → analytics service → notification service.

**Independent Test**: Can be fully tested by marking a habit complete, verifying that the completion event is published to Kafka, consumed by analytics service (streak calculation), and triggers a notification event. Success means the user sees updated analytics and receives a notification without page refresh.

**Acceptance Scenarios**:

1. **Given** a user marks a habit as complete, **When** the completion is recorded, **Then** a `habits.completion.recorded` event is published to Kafka within 100ms
2. **Given** a completion event is published, **When** the analytics service consumes it, **Then** the streak count is recalculated and a `analytics.streak.updated` event is published within 500ms
3. **Given** a streak milestone is reached (e.g., 7-day streak), **When** the analytics service detects it, **Then** a `analytics.streak.milestone` event is published
4. **Given** a streak milestone event is published, **When** the notification service consumes it, **Then** a congratulatory notification is sent to the user within 1 second
5. **Given** multiple completion events are published rapidly, **When** the analytics service processes them, **Then** all events are processed exactly once (idempotency)

---

### User Story 2 - Dapr-Abstracted Infrastructure (Priority: P2)

As a developer, I need all infrastructure interactions (pub/sub, state management, secrets) abstracted through Dapr so that I can switch infrastructure providers without changing application code.

**Why this priority**: Dapr abstraction is the foundation for cloud-agnostic architecture. Without it, services would be tightly coupled to specific infrastructure (Kafka, Redis, etc.).

**Independent Test**: Can be fully tested by deploying the application with Dapr components configured for Redpanda and Redis, then switching to different providers (e.g., RabbitMQ, PostgreSQL) by only changing Dapr component YAML files, without modifying application code.

**Acceptance Scenarios**:

1. **Given** a service needs to publish an event, **When** it uses the Dapr Pub/Sub API, **Then** the event is published to the configured message broker (Redpanda) without the service importing Kafka libraries
2. **Given** a service needs to store state, **When** it uses the Dapr State API, **Then** the state is persisted to the configured state store (Redis) without the service importing Redis libraries
3. **Given** a service needs to access secrets, **When** it uses the Dapr Secrets API, **Then** secrets are retrieved from Kubernetes Secrets without the service importing Kubernetes client libraries
4. **Given** Dapr components are reconfigured to use different providers, **When** services are redeployed, **Then** services continue to function without code changes
5. **Given** a service invokes another service, **When** it uses Dapr Service Invocation, **Then** the call is routed through Dapr sidecars with automatic retries and circuit breaking

---

### User Story 3 - Microservices Decomposition (Priority: P3)

As a developer, I need the monolithic Phase IV application decomposed into independent microservices (habit, completion, analytics, notification) so that I can scale and deploy services independently based on load.

**Why this priority**: Service decomposition enables independent scaling and deployment but depends on event-driven communication being functional first.

**Independent Test**: Can be fully tested by deploying each service independently, scaling individual services (e.g., 3 replicas of analytics service), and verifying that the system continues to function correctly with different replica counts per service.

**Acceptance Scenarios**:

1. **Given** the habit service is deployed, **When** I scale it to 3 replicas, **Then** all replicas can handle habit CRUD operations without conflicts
2. **Given** the analytics service is under heavy load, **When** I scale it to 5 replicas, **Then** completion events are distributed across replicas and processed exactly once
3. **Given** the notification service is down, **When** completion events are published, **Then** the habit and analytics services continue to function normally (loose coupling)
4. **Given** I need to update the analytics service, **When** I deploy a new version, **Then** the deployment completes without affecting habit or completion services (independent deployment)
5. **Given** each service has its own database/state store, **When** I query data, **Then** no service directly accesses another service's database (data ownership)

---

### User Story 4 - Kafka Event Streaming with Redpanda (Priority: P4)

As a developer, I need a Kafka-compatible event streaming platform (Redpanda) deployed in Kubernetes so that I can publish and consume events with durability, ordering, and replay capabilities.

**Why this priority**: Kafka/Redpanda is the event backbone but can be deployed and tested independently of application services.

**Independent Test**: Can be fully tested by deploying Redpanda in Kubernetes, creating topics, publishing test events, consuming events, and verifying durability (events survive pod restarts) and ordering (events consumed in publish order).

**Acceptance Scenarios**:

1. **Given** Redpanda is deployed in Kubernetes, **When** I create a topic `habits.habit.created`, **Then** the topic is created with configured partitions and replication factor
2. **Given** a topic exists, **When** I publish 1000 events, **Then** all events are persisted and available for consumption
3. **Given** events are published to a topic, **When** a consumer reads them, **Then** events are delivered in the order they were published (per partition)
4. **Given** a consumer crashes mid-processing, **When** it restarts, **Then** it resumes from the last committed offset without losing or duplicating events
5. **Given** Redpanda pods are restarted, **When** they come back online, **Then** all previously published events are still available (durability)

---

### User Story 5 - Backward Compatibility with Phase IV (Priority: P5)

As a developer, I need Phase V services to coexist with Phase IV monolithic deployment so that I can migrate incrementally and roll back if issues arise.

**Why this priority**: Backward compatibility reduces migration risk but is lower priority than proving Phase V architecture works independently.

**Independent Test**: Can be fully tested by deploying both Phase IV and Phase V in the same Kubernetes cluster, routing traffic to Phase V via feature flags, and verifying that Phase IV continues to function if Phase V is disabled.

**Acceptance Scenarios**:

1. **Given** Phase IV is deployed, **When** I deploy Phase V alongside it, **Then** both deployments coexist without resource conflicts
2. **Given** a feature flag is set to "Phase V", **When** a user marks a habit complete, **Then** the request is routed to Phase V services
3. **Given** a feature flag is set to "Phase IV", **When** a user marks a habit complete, **Then** the request is routed to Phase IV monolithic service
4. **Given** Phase V encounters an error, **When** I disable the Phase V feature flag, **Then** traffic immediately reverts to Phase IV without data loss
5. **Given** Phase IV and Phase V share the same database, **When** Phase V publishes events, **Then** Phase IV can still read and write data without conflicts

---

### Edge Cases

- What happens when Kafka/Redpanda is unavailable and events cannot be published?
- How does the system handle event schema evolution (new fields, removed fields)?
- What happens when a consumer is slow and event lag increases?
- How does the system handle duplicate events (at-least-once delivery)?
- What happens when a service publishes an event but crashes before committing state?
- How does the system handle out-of-order events (e.g., completion.updated before completion.recorded)?
- What happens when Dapr sidecars fail or restart?
- How does the system handle circular event dependencies (service A → service B → service A)?

---

## Requirements *(mandatory)*

### Functional Requirements

#### Event-Driven Communication Requirements

- **FR-001**: System MUST publish a `habits.habit.created` event when a new habit is created
- **FR-002**: System MUST publish a `habits.habit.updated` event when a habit is modified
- **FR-003**: System MUST publish a `habits.habit.deleted` event when a habit is deleted
- **FR-004**: System MUST publish a `habits.completion.recorded` event when a habit is marked complete
- **FR-005**: System MUST publish a `habits.completion.updated` event when a completion status changes
- **FR-006**: System MUST publish a `analytics.streak.updated` event when a streak is recalculated
- **FR-007**: System MUST publish a `analytics.streak.milestone` event when a streak milestone is reached (7, 30, 100 days)
- **FR-008**: All events MUST include eventId, eventType, eventVersion, timestamp, source, userId, and data fields
- **FR-009**: All events MUST include correlationId and causationId in metadata for tracing
- **FR-010**: Events MUST be immutable (never modified after publishing)

#### Dapr Integration Requirements

- **FR-011**: All services MUST use Dapr Pub/Sub API for publishing and subscribing to events
- **FR-012**: All services MUST use Dapr State API for persisting application state
- **FR-013**: All services MUST use Dapr Secrets API for accessing sensitive configuration
- **FR-014**: All services MUST use Dapr Service Invocation for synchronous service-to-service calls (when necessary)
- **FR-015**: All Kubernetes pods MUST have Dapr sidecar annotations (`dapr.io/enabled: "true"`)
- **FR-016**: Dapr components MUST be defined as Kubernetes Custom Resources (pub/sub, state store, secrets)
- **FR-017**: Services MUST NOT directly import infrastructure client libraries (Kafka, Redis, etc.)

#### Microservices Requirements

- **FR-018**: System MUST decompose into at least 4 independent services: habit, completion, analytics, notification
- **FR-019**: Each service MUST have its own state store (no shared databases)
- **FR-020**: Each service MUST be independently deployable via Helm
- **FR-021**: Each service MUST expose health endpoints (`/health`, `/ready`) for Kubernetes probes
- **FR-022**: Each service MUST implement graceful shutdown (drain in-flight requests, commit offsets)
- **FR-023**: Services MUST communicate asynchronously via events (no direct HTTP calls for business logic)
- **FR-024**: Services MUST be idempotent (handle duplicate events gracefully)

#### Kafka/Redpanda Requirements

- **FR-025**: System MUST deploy Redpanda in Kubernetes with at least 1 broker (3 for production)
- **FR-026**: System MUST create topics for all event types with appropriate partitions and replication
- **FR-027**: Topics MUST follow naming convention: `{domain}.{entity}.{action}` (e.g., `habits.habit.created`)
- **FR-028**: Events MUST be published with keys (e.g., userId) for partition ordering
- **FR-029**: Consumers MUST commit offsets after successful processing (at-least-once delivery)
- **FR-030**: System MUST configure event retention policies per topic (e.g., 7 days for completion events)

#### State Management Requirements

- **FR-031**: System MUST deploy Redis as the Dapr state store
- **FR-032**: Each service MUST use a separate Redis database or key prefix for isolation
- **FR-033**: State operations MUST use Dapr State API transactions for consistency
- **FR-034**: State MUST be persisted before publishing events (outbox pattern)

#### API Gateway Requirements

- **FR-035**: System MUST provide an API Gateway service for routing client requests
- **FR-036**: API Gateway MUST validate JWT tokens before routing requests
- **FR-037**: API Gateway MUST use Dapr Service Invocation to call backend services
- **FR-038**: API Gateway MUST aggregate responses from multiple services when necessary
- **FR-039**: API Gateway MUST implement rate limiting and circuit breaking

#### Backward Compatibility Requirements

- **FR-040**: Phase V services MUST coexist with Phase IV monolithic deployment
- **FR-041**: System MUST support feature flags to route traffic between Phase IV and Phase V
- **FR-042**: Phase V services MUST access the same PostgreSQL database as Phase IV (shared data)
- **FR-043**: Phase V event publishing MUST NOT break Phase IV functionality
- **FR-044**: System MUST support rollback to Phase IV within 5 minutes

### Non-Functional Requirements

#### Performance Requirements

- **NFR-001**: Event publishing latency MUST be < 100ms (P95)
- **NFR-002**: Event consumption latency MUST be < 500ms from publish to process (P95)
- **NFR-003**: End-to-end workflow latency (completion → analytics → notification) MUST be < 2 seconds (P95)
- **NFR-004**: System MUST support 1000 events/second throughput
- **NFR-005**: API Gateway response time MUST be < 200ms (P95)

#### Scalability Requirements

- **NFR-006**: Each service MUST support horizontal scaling (2-10 replicas)
- **NFR-007**: System MUST handle 10,000 concurrent users
- **NFR-008**: Kafka consumer groups MUST distribute load across replicas
- **NFR-009**: State store MUST support concurrent access from multiple service replicas

#### Reliability Requirements

- **NFR-010**: Each service MUST have 99.9% availability
- **NFR-011**: Event delivery MUST be at-least-once (no event loss)
- **NFR-012**: Services MUST implement retry logic with exponential backoff
- **NFR-013**: Services MUST implement circuit breakers for external dependencies
- **NFR-014**: System MUST survive single pod failures without data loss

#### Observability Requirements

- **NFR-015**: All services MUST emit structured JSON logs with correlationId
- **NFR-016**: All services MUST expose Prometheus metrics endpoints
- **NFR-017**: All services MUST participate in distributed tracing via Dapr OpenTelemetry
- **NFR-018**: System MUST provide dashboards for event lag, throughput, and error rates
- **NFR-019**: System MUST alert on event lag > 1000 messages or error rate > 1%

#### Security Requirements

- **NFR-020**: All inter-service communication MUST use Dapr mTLS
- **NFR-021**: All events MUST include userId for authorization
- **NFR-022**: Services MUST validate userId matches JWT token claims
- **NFR-023**: Secrets MUST be stored in Kubernetes Secrets and accessed via Dapr
- **NFR-024**: Services MUST run as non-root users in containers

#### Resource Requirements

- **NFR-025**: Total resource usage MUST be < 4GB RAM and 4 CPU cores (local development)
- **NFR-026**: Each service MUST define resource requests and limits
- **NFR-027**: Redpanda MUST be configured for low-resource environments (< 1GB RAM)
- **NFR-028**: Redis MUST be configured with memory limits and eviction policies

### Key Entities

#### Services

- **Habit Service**: Manages habit definitions (CRUD operations)
- **Completion Service**: Tracks daily habit completions
- **Analytics Service**: Calculates streaks and generates reports (CQRS read model)
- **Notification Service**: Sends reminders and achievement notifications
- **API Gateway**: Routes client requests and aggregates responses

#### Events

- **habits.habit.created**: Published when a new habit is created
- **habits.habit.updated**: Published when a habit is modified
- **habits.habit.deleted**: Published when a habit is deleted
- **habits.completion.recorded**: Published when a habit is marked complete
- **habits.completion.updated**: Published when a completion status changes
- **analytics.streak.updated**: Published when a streak is recalculated
- **analytics.streak.milestone**: Published when a streak milestone is reached

#### Infrastructure Components

- **Dapr Sidecar**: Provides infrastructure abstraction for each service
- **Redpanda Cluster**: Kafka-compatible event streaming platform
- **Redis Cluster**: State store for Dapr State API
- **Kubernetes Cluster**: Orchestration platform for all services
- **Helm Charts**: Package management for deployment

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Developers can deploy the complete Phase V architecture to a local Kubernetes cluster in under 15 minutes using Helm
- **SC-002**: Event publishing latency is < 100ms (P95) measured from service call to Kafka acknowledgment
- **SC-003**: End-to-end workflow latency (completion → analytics → notification) is < 2 seconds (P95)
- **SC-004**: System handles 1000 events/second without event lag exceeding 100 messages
- **SC-005**: Each service can be scaled independently (2-10 replicas) without code changes
- **SC-006**: Services can be deployed independently without affecting other services (zero downtime)
- **SC-007**: System survives single pod failures (any service) without data loss or user-visible errors
- **SC-008**: Switching infrastructure providers (e.g., Kafka → RabbitMQ) requires only Dapr component YAML changes, no code changes
- **SC-009**: Phase IV and Phase V coexist in the same cluster with feature flag routing working correctly
- **SC-010**: Rollback from Phase V to Phase IV completes in < 5 minutes with zero data loss
- **SC-011**: All events are processed exactly once (idempotency) verified by duplicate event injection tests
- **SC-012**: Distributed tracing shows complete event flow from API Gateway → services → Kafka → consumers
- **SC-013**: Total resource usage is < 4GB RAM and 4 CPU cores for local development deployment
- **SC-014**: 100% of infrastructure interactions use Dapr APIs (no direct client libraries in application code)
- **SC-015**: Event schema validation catches breaking changes before deployment

---

## Architecture Overview

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Kubernetes Cluster                        │
│                                                                  │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                      API Gateway                           │ │
│  │  (FastAPI + Dapr Service Invocation)                       │ │
│  │  - JWT Validation                                          │ │
│  │  - Request Routing                                         │ │
│  │  - Response Aggregation                                    │ │
│  └────────────────────────────────────────────────────────────┘ │
│           │                                                      │
│           │ Dapr Service Invocation                             │
│           ▼                                                      │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                    Microservices Layer                      ││
│  │                                                             ││
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ││
│  │  │  Habit   │  │Completion│  │Analytics │  │Notification││
│  │  │ Service  │  │ Service  │  │ Service  │  │  Service   ││
│  │  │          │  │          │  │          │  │            ││
│  │  │ + Dapr   │  │ + Dapr   │  │ + Dapr   │  │  + Dapr    ││
│  │  │ Sidecar  │  │ Sidecar  │  │ Sidecar  │  │  Sidecar   ││
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘  ││
│  │       │              │              │              │       ││
│  └───────┼──────────────┼──────────────┼──────────────┼───────┘│
│          │              │              │              │        │
│          │ Dapr Pub/Sub │              │              │        │
│          ▼              ▼              ▼              ▼        │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │              Redpanda (Kafka-compatible)                    ││
│  │  Topics:                                                    ││
│  │  - habits.habit.created                                     ││
│  │  - habits.habit.updated                                     ││
│  │  - habits.habit.deleted                                     ││
│  │  - habits.completion.recorded                               ││
│  │  - habits.completion.updated                                ││
│  │  - analytics.streak.updated                                 ││
│  │  - analytics.streak.milestone                               ││
│  └─────────────────────────────────────────────────────────────┘│
│                                                                  │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │              Redis (Dapr State Store)                       ││
│  │  Databases:                                                 ││
│  │  - db0: Habit Service State                                 ││
│  │  - db1: Completion Service State                            ││
│  │  - db2: Analytics Service State                             ││
│  │  - db3: Notification Service State                          ││
│  └─────────────────────────────────────────────────────────────┘│
│                                                                  │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │         PostgreSQL (Shared with Phase IV)                   ││
│  │  - Legacy data access for backward compatibility            ││
│  └─────────────────────────────────────────────────────────────┘│
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

### Event Flow Example: Habit Completion

```
1. User marks habit complete via Frontend
   ↓
2. API Gateway receives request, validates JWT
   ↓
3. API Gateway → Completion Service (Dapr Service Invocation)
   ↓
4. Completion Service:
   - Saves completion to Redis (Dapr State API)
   - Publishes habits.completion.recorded event (Dapr Pub/Sub API)
   ↓
5. Redpanda receives event, persists to topic
   ↓
6. Analytics Service consumes event:
   - Recalculates streak
   - Saves updated streak to Redis (Dapr State API)
   - Publishes analytics.streak.updated event
   - If milestone reached, publishes analytics.streak.milestone event
   ↓
7. Notification Service consumes analytics.streak.milestone event:
   - Sends congratulatory notification to user
   ↓
8. Frontend receives real-time update (WebSocket or polling)
```

---

## Assumptions

- Kubernetes cluster (Minikube or Docker Desktop) is running with at least 4GB RAM and 4 CPU cores
- Dapr 1.12+ is installed in the Kubernetes cluster (`dapr init -k`)
- Helm 3.12+ is installed on the developer's machine
- Phase IV infrastructure (Docker images, Helm charts) is functional and tested
- PostgreSQL database (Neon) is accessible from the Kubernetes cluster
- Developers have basic familiarity with event-driven architecture and Dapr concepts
- Network connectivity is available for pulling Docker images and Helm charts
- JWT authentication mechanism from Phase IV is reusable in Phase V

---

## Out of Scope

- **Cloud Deployment**: Phase V focuses on local Kubernetes (Minikube/Docker Desktop), not AWS/GCP/Azure
- **Advanced Event Sourcing**: Use traditional state management, not full event sourcing
- **Schema Registry**: Manual schema management, no Confluent Schema Registry or Avro
- **Complex Sagas**: Limit to simple 2-3 step workflows, no saga orchestration framework
- **Real-time Streaming Analytics**: Batch analytics sufficient, no Kafka Streams or Flink
- **Multi-tenancy**: Single-tenant architecture, one deployment per user group
- **Global Distribution**: Single-region deployment, no geo-replication
- **Advanced Observability**: Basic logs and metrics, no Jaeger/Zipkin or Grafana dashboards
- **CI/CD Pipeline**: Manual deployment via Helm, no automated pipelines
- **Load Testing**: Functional testing only, no performance benchmarking

---

## Next Steps

1. **Create data-model.md**: Define event schemas and state structures
2. **Create contracts/**: Define API contracts and event contracts
3. **Create plan.md**: Define technical implementation approach
4. **Create tasks.md**: Break down implementation into actionable tasks
5. **Implement services**: Build microservices following the plan
6. **Deploy and validate**: Deploy to Kubernetes and validate against success criteria

---

**This specification is the authoritative source for Phase V requirements. All implementation work MUST comply with these requirements and the Phase V Constitution.**

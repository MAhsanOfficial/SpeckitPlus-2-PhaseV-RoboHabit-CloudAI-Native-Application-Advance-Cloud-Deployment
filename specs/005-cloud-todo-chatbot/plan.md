# Implementation Plan: Advanced Cloud Todo Chatbot

**Branch**: `005-cloud-todo-chatbot` | **Date**: 2026-02-02 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/005-cloud-todo-chatbot/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

This feature implements a Phase V cloud-native todo chatbot system with event-driven microservices architecture. The system enables natural language task management through a chat interface, with advanced features including due dates, reminders, recurring tasks, priorities, tags, search/filter/sort capabilities, and comprehensive audit logging. The architecture consists of four microservices (Chat API, Notification Service, Recurring Task Service, Audit Log Service) deployed on Kubernetes using Helm, with Dapr for infrastructure abstraction and Kafka (Redpanda Cloud) for event streaming.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI 0.104+, Dapr SDK for Python 1.12+, SQLModel 0.0.14+ (from Phase IV), Pydantic 2.5+, NEEDS CLARIFICATION (MCP library for FastAPI, NLP library for intent parsing)
**Storage**: PostgreSQL 15+ (Neon Serverless from Phase IV), Redis 7+ (Dapr State Store), Kafka/Redpanda Cloud (event streaming)
**Testing**: pytest 7.4+, pytest-asyncio for async tests, NEEDS CLARIFICATION (integration testing strategy for event-driven services)
**Target Platform**: Kubernetes 1.28+ (Minikube for local, Oracle Cloud/AKS/GKE for production), Linux containers (Docker)
**Project Type**: Event-driven microservices (4 services: Chat API, Notification Service, Recurring Task Service, Audit Log Service)
**Performance Goals**: Chat API < 500ms P95, Task search < 200ms P95, 100 concurrent chat sessions, 10,000 notifications/hour
**Constraints**: Event-driven only (no synchronous service calls), Dapr-only infrastructure (no direct Kafka SDK), stateless services, < 200ms P95 for search operations, at-least-once delivery for reminders, exactly-once processing for recurring tasks
**Scale/Scope**: 10,000 tasks per user, 1,000 concurrent users, 1,000 recurring tasks, 4 microservices, Helm charts for deployment

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Phase V Cloud-Native Gates

This is a Phase V cloud-native feature. Validating against Phase V principles (XX-XXIX):

- [x] **Event-Driven Architecture (XX)**: ✅ PASS - All service communication via Kafka events (task.created, task.updated, reminder.scheduled, etc.). No synchronous service-to-service calls.
- [x] **Service Decoupling (XXI)**: ✅ PASS - Four independent services (Chat API, Notification, Recurring Task, Audit Log) with no shared databases. Each service owns its data domain.
- [x] **Dapr-Only Infrastructure (XXII)**: ✅ PASS - All infrastructure via Dapr APIs: Pub/Sub for Kafka, State Store for Redis, Service Invocation for inter-service calls.
- [x] **Kafka via Dapr Pub/Sub Only (XXIII)**: ✅ PASS - No direct Kafka SDK usage. All event publishing/subscription via Dapr Pub/Sub component.
- [x] **Asynchronous Advanced Features (XXIV)**: ✅ PASS - Reminders, recurring tasks, and audit logging are fully asynchronous. Chat API returns 202 Accepted for long-running operations.
- [x] **Independent Service Scalability (XXV)**: ✅ PASS - Each service has independent HPA configuration. Stateless design enables horizontal scaling.
- [x] **Environment Portability (XXVI)**: ✅ PASS - Same code runs on Minikube (local Redpanda Docker) and cloud (Redpanda Cloud). Environment-specific config via Helm values.
- [x] **Redpanda Cloud Default (XXVII)**: ✅ PASS - Redpanda Cloud for production, Redpanda Docker for local development. Kafka-compatible API usage.
- [x] **Helm-Only Deployment (XXVIII)**: ✅ PASS - All deployments via Helm charts. No raw kubectl apply except for Dapr initialization.
- [x] **Constitution Compliance (XXIX)**: ✅ PASS - All Phase V principles validated. No deviations.

### Phase IV Infrastructure Gates (Inherited)

Validating Phase IV principles that apply to Phase V services:

- [x] **Phase III Code Immutability (XI)**: ✅ PASS - Phase II/III task management code is reused via API calls, not modified.
- [x] **Reproducible Deployment (XIII)**: ✅ PASS - All dependencies pinned, immutable image tags, declarative Helm charts.
- [x] **Minikube Compatibility (XIV)**: ✅ PASS - Resources sized for local development, LoadBalancer via minikube tunnel.
- [x] **Container Statelessness (XVI)**: ✅ PASS - All services stateless, state in PostgreSQL/Redis via Dapr.
- [x] **Configuration Externalized (XVII)**: ✅ PASS - All config via ConfigMaps/Secrets, no hardcoded values.
- [x] **Secrets Management (XVIII)**: ✅ PASS - Secrets in Kubernetes Secrets, documented in .env.example.

### Phase II/III Application Gates (Inherited)

- [x] **Security & Data Isolation (III)**: ✅ PASS - JWT authentication mandatory, user data isolation enforced.
- [x] **Phase II Sacred Codebase (VI)**: ✅ PASS - Phase II task APIs reused, not modified.
- [x] **Additive Phase III Architecture (VII)**: ✅ PASS - New services added, existing services unchanged.
- [x] **Stateless AI Interaction (VIII)**: ✅ PASS - Chat API stateless, conversation history in database.
- [x] **MCP-First Tool Interface (IX)**: ✅ PASS - AI agents interact via MCP tools, not direct database access.

**GATE STATUS**: ✅ ALL GATES PASSED - Proceeding to Phase 0 research.

---

## Post-Design Constitution Re-Check

*Re-evaluated after Phase 1 design completion (data-model.md, contracts/, quickstart.md)*

### Phase V Cloud-Native Gates (Re-Validation)

- [x] **Event-Driven Architecture (XX)**: ✅ CONFIRMED - All service communication via Kafka events. Event schemas defined in contracts/events/. No synchronous service-to-service calls in design.
- [x] **Service Decoupling (XXI)**: ✅ CONFIRMED - Four independent services with clear boundaries. Each service owns its data (RecurringTask, Reminder, AuditLog, ChatConversation). No shared databases.
- [x] **Dapr-Only Infrastructure (XXII)**: ✅ CONFIRMED - All infrastructure via Dapr APIs. Dapr Pub/Sub for Kafka, Dapr State Store for Redis. No direct SDKs in design.
- [x] **Kafka via Dapr Pub/Sub Only (XXIII)**: ✅ CONFIRMED - Event publishing via Dapr Pub/Sub API. Dapr component configurations defined for local and cloud.
- [x] **Asynchronous Advanced Features (XXIV)**: ✅ CONFIRMED - MCP tools return 202 Accepted. Event processing is asynchronous. Chat API design shows non-blocking operations.
- [x] **Independent Service Scalability (XXV)**: ✅ CONFIRMED - Each service independently scalable. Stateless design with state in Dapr State Store. HPA configurations planned in Helm charts.
- [x] **Environment Portability (XXVI)**: ✅ CONFIRMED - Same code for Minikube and cloud. Environment-specific config via Helm values. Dapr components for local (Redpanda Docker) and cloud (Redpanda Cloud).
- [x] **Redpanda Cloud Default (XXVII)**: ✅ CONFIRMED - Redpanda Cloud for production, Redpanda Docker for local. Kafka-compatible API usage. Dapr component configs defined for both.
- [x] **Helm-Only Deployment (XXVIII)**: ✅ CONFIRMED - Deployment via Helm charts. Quickstart.md shows Helm installation commands. No raw kubectl apply in design.
- [x] **Constitution Compliance (XXIX)**: ✅ CONFIRMED - All Phase V principles validated in design. No deviations.

### Design Artifacts Validation

- [x] **data-model.md**: ✅ Complete - Entities, event schemas, state store schemas defined
- [x] **contracts/chat-api.yaml**: ✅ Complete - OpenAPI 3.0 specification with JWT auth
- [x] **contracts/mcp-tools.yaml**: ✅ Complete - 9 MCP tools with JSON schemas
- [x] **contracts/events/task-events.yaml**: ✅ Complete - 4 event types with schemas
- [x] **contracts/events/recurring-task-events.yaml**: ✅ Complete - 2 event types
- [x] **contracts/events/reminder-events.yaml**: ✅ Complete - 3 event types
- [x] **quickstart.md**: ✅ Complete - Developer onboarding guide with local and cloud setup
- [x] **research.md**: ✅ Complete - All technical decisions documented

### Technical Decisions Alignment

| Decision | Constitution Principle | Status |
|----------|----------------------|--------|
| Hybrid NLP (spaCy + Claude) | IX (MCP-First), XXIV (Async) | ✅ Aligned |
| Testcontainers + pytest | N/A (Testing strategy) | ✅ Best practice |
| Embedded MCP in FastAPI | XXIV (Async), XXII (Dapr-only) | ✅ Aligned |
| Dapr Pub/Sub for Kafka | XXII, XXIII | ✅ Aligned |
| Dapr State Store for Redis | XXII, XVI (Stateless) | ✅ Aligned |
| Event-driven tool invocation | XX, XXIV | ✅ Aligned |
| Idempotency via State Store | XXV (Scalability) | ✅ Aligned |
| Partition key = userId | XXI (Decoupling) | ✅ Aligned |

**POST-DESIGN GATE STATUS**: ✅ ALL GATES PASSED - Design complies with Phase V Constitution

## Project Structure

### Documentation (this feature)

```text
specs/005-cloud-todo-chatbot/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/           # Phase 1 output (/sp.plan command)
│   ├── chat-api.yaml    # Chat API OpenAPI specification
│   ├── mcp-tools.yaml   # MCP tool definitions
│   └── events/          # Event schemas
│       ├── task-events.yaml
│       ├── reminder-events.yaml
│       └── audit-events.yaml
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
# Event-driven microservices architecture (Phase V)
services/
├── chat-api/
│   ├── src/
│   │   ├── main.py              # FastAPI application entry point
│   │   ├── api/
│   │   │   ├── chat.py          # Chat endpoint handlers
│   │   │   └── health.py        # Health check endpoints
│   │   ├── services/
│   │   │   ├── intent_parser.py # NLP intent parsing
│   │   │   ├── mcp_handler.py   # MCP tool invocation
│   │   │   └── task_client.py   # Task API client (via Dapr)
│   │   ├── models/
│   │   │   ├── chat.py          # Chat message models
│   │   │   └── intent.py        # Intent models
│   │   └── config.py            # Configuration management
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── contract/
│   ├── Dockerfile
│   └── requirements.txt
│
├── notification-service/
│   ├── src/
│   │   ├── main.py              # Service entry point
│   │   ├── handlers/
│   │   │   ├── reminder_handler.py    # Reminder event handler
│   │   │   └── overdue_handler.py     # Overdue check handler
│   │   ├── services/
│   │   │   ├── notification_sender.py # Notification delivery
│   │   │   └── scheduler.py           # Reminder scheduling
│   │   ├── models/
│   │   │   └── notification.py        # Notification models
│   │   └── config.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
│
├── recurring-task-service/
│   ├── src/
│   │   ├── main.py              # Service entry point
│   │   ├── handlers/
│   │   │   └── recurrence_handler.py  # Recurrence event handler
│   │   ├── services/
│   │   │   ├── recurrence_engine.py   # Recurrence pattern processing
│   │   │   └── task_creator.py        # Task instance creation
│   │   ├── models/
│   │   │   └── recurrence.py          # Recurrence models
│   │   └── config.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
│
└── audit-log-service/
    ├── src/
    │   ├── main.py              # Service entry point
    │   ├── handlers/
    │   │   └── audit_handler.py       # Audit event handler
    │   ├── services/
    │   │   ├── audit_logger.py        # Audit log persistence
    │   │   └── query_service.py       # Audit log queries
    │   ├── models/
    │   │   └── audit.py               # Audit log models
    │   └── config.py
    ├── tests/
    ├── Dockerfile
    └── requirements.txt

# Kubernetes and Helm artifacts
helm/
├── cloud-todo-chatbot/          # Umbrella chart
│   ├── Chart.yaml
│   ├── values.yaml              # Default values (Minikube)
│   ├── values-cloud.yaml        # Cloud-specific values
│   ├── templates/
│   │   ├── chat-api/
│   │   │   ├── deployment.yaml
│   │   │   ├── service.yaml
│   │   │   ├── hpa.yaml
│   │   │   └── dapr-component.yaml
│   │   ├── notification-service/
│   │   │   ├── deployment.yaml
│   │   │   ├── dapr-component.yaml
│   │   │   └── hpa.yaml
│   │   ├── recurring-task-service/
│   │   │   ├── deployment.yaml
│   │   │   ├── dapr-component.yaml
│   │   │   └── hpa.yaml
│   │   ├── audit-log-service/
│   │   │   ├── deployment.yaml
│   │   │   ├── dapr-component.yaml
│   │   │   └── hpa.yaml
│   │   ├── dapr-components/
│   │   │   ├── pubsub-kafka.yaml    # Kafka/Redpanda Pub/Sub
│   │   │   ├── statestore-redis.yaml # Redis State Store
│   │   │   └── secrets.yaml          # Secrets component
│   │   └── configmaps/
│   │       └── app-config.yaml
│   └── README.md
│
└── infrastructure/              # Infrastructure dependencies
    ├── redpanda/                # Local Redpanda (Docker Compose)
    │   └── docker-compose.yaml
    └── redis/                   # Local Redis (Docker Compose)
        └── docker-compose.yaml

# Reused from Phase IV (not modified)
backend/                         # Phase II/III task management API
frontend/                        # Phase II/III web UI
```

**Structure Decision**: Event-driven microservices architecture with four independent services. Each service has its own Docker container, Helm chart, and Dapr sidecar. Services communicate exclusively via Kafka events (Dapr Pub/Sub). Infrastructure dependencies (Redpanda, Redis) are deployed via Docker Compose for local development and managed services for cloud deployment. Phase II/III backend and frontend are reused without modification.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |

# Implementation Tasks: Advanced Cloud Todo Chatbot

**Feature**: 005-cloud-todo-chatbot
**Branch**: `005-cloud-todo-chatbot`
**Date**: 2026-02-02
**Status**: Ready for Implementation

---

## Overview

This document provides a complete, dependency-ordered task breakdown for implementing the Phase V cloud-native todo chatbot system. Tasks are organized by user story to enable independent implementation and testing.

**Total Tasks**: 87
**Estimated Phases**: 8 (Setup + Foundational + 6 User Stories)
**MVP Scope**: Phase 3 (User Story 1 - Chat Interface)

---

## Implementation Strategy

### Incremental Delivery Approach

1. **Phase 1-2**: Setup infrastructure and foundational components
2. **Phase 3 (MVP)**: User Story 1 - Basic chat interface with task CRUD
3. **Phase 4**: User Story 2 - Due dates and reminders
4. **Phase 5**: User Story 3 - Recurring tasks
5. **Phase 6**: User Story 4 - Priorities and tags (already in US1)
6. **Phase 7**: User Story 5 - Search, filter, sort
7. **Phase 8**: User Story 6 - Audit logging

### Parallel Execution Opportunities

Tasks marked with `[P]` can be executed in parallel with other `[P]` tasks in the same phase, as they operate on different files or have no dependencies on incomplete tasks.

---

## Phase 1: Setup & Infrastructure

**Goal**: Initialize project structure, configure infrastructure dependencies, and set up development environment.

**Tasks**:

- [X] T001 Create services directory structure per plan.md project structure
- [X] T002 [P] Create Chat API service structure in services/chat-api/
- [X] T003 [P] Create Notification Service structure in services/notification-service/
- [X] T004 [P] Create Recurring Task Service structure in services/recurring-task-service/
- [X] T005 [P] Create Audit Log Service structure in services/audit-log-service/
- [X] T006 [P] Create requirements.txt for Chat API in services/chat-api/requirements.txt
- [X] T007 [P] Create requirements.txt for Notification Service in services/notification-service/requirements.txt
- [X] T008 [P] Create requirements.txt for Recurring Task Service in services/recurring-task-service/requirements.txt
- [X] T009 [P] Create requirements.txt for Audit Log Service in services/audit-log-service/requirements.txt
- [X] T010 Create Redpanda Docker Compose configuration in helm/infrastructure/redpanda/docker-compose.yaml
- [X] T011 Create Redis Docker Compose configuration in helm/infrastructure/redis/docker-compose.yaml
- [X] T012 Create Dapr Pub/Sub component for local Redpanda in k8s/dapr-components/pubsub-redpanda-local.yaml
- [X] T013 Create Dapr Pub/Sub component for Redpanda Cloud in k8s/dapr-components/pubsub-redpanda-cloud.yaml
- [X] T014 Create Dapr State Store component for Redis in k8s/dapr-components/statestore-redis.yaml
- [X] T015 Create Dapr Secrets component in k8s/dapr-components/secrets.yaml
- [X] T016 [P] Create .env.example for Chat API in services/chat-api/.env.example
- [X] T017 [P] Create .env.example for Notification Service in services/notification-service/.env.example
- [X] T018 [P] Create .env.example for Recurring Task Service in services/recurring-task-service/.env.example
- [X] T019 [P] Create .env.example for Audit Log Service in services/audit-log-service/.env.example
- [X] T020 Create pytest configuration in services/chat-api/pytest.ini
- [X] T021 Create testcontainers setup for integration tests in services/chat-api/tests/conftest.py

---

## Phase 2: Foundational Components

**Goal**: Implement shared foundational components required by all user stories.

**Blocking Prerequisites**: Phase 1 must be complete.

**Tasks**:

- [X] T022 [P] Implement configuration management in services/chat-api/src/config.py
- [X] T023 [P] Implement configuration management in services/notification-service/src/config.py
- [X] T024 [P] Implement configuration management in services/recurring-task-service/src/config.py
- [X] T025 [P] Implement configuration management in services/audit-log-service/src/config.py
- [X] T026 [P] Implement health check endpoint in services/chat-api/src/api/health.py
- [x] T027 [P] Implement health check endpoint in services/notification-service/src/api/health.py
- [x] T028 [P] Implement health check endpoint in services/recurring-task-service/src/api/health.py
- [x] T029 [P] Implement health check endpoint in services/audit-log-service/src/api/health.py
- [X] T030 Implement Dapr client wrapper for Pub/Sub in services/chat-api/src/services/dapr_client.py
- [X] T031 Implement event publisher base class in services/chat-api/src/services/event_publisher.py
- [X] T032 Implement idempotency handler using Dapr State Store in services/chat-api/src/services/idempotency.py
- [X] T033 [P] Create base event schema models in services/chat-api/src/models/events.py
- [X] T034 [P] Create JWT authentication middleware in services/chat-api/src/middleware/auth.py
- [X] T035 Implement structured logging configuration in services/chat-api/src/utils/logging.py

---

## Phase 3: User Story 1 - Create and Manage Tasks via Chat Interface (P1) 🎯 MVP

**Story Goal**: Enable users to create, update, complete, and delete tasks through natural language chat commands.

**Independent Test**: Send chat message "Create a task to buy groceries" → Verify task created with title "buy groceries" and default priority "medium".

**Acceptance Criteria**:
- User can create tasks via chat
- User can update task priority via chat
- User can mark tasks complete via chat
- User can delete tasks via chat
- User can list tasks via chat

**Tasks**:

### Chat Models & Schemas

- [X] T036 [P] [US1] Create ChatMessage model in services/chat-api/src/models/chat.py
- [X] T037 [P] [US1] Create Intent model in services/chat-api/src/models/intent.py
- [X] T038 [P] [US1] Create ChatConversation SQLModel in services/chat-api/src/models/conversation.py
- [X] T039 [P] [US1] Create ChatMessage SQLModel in services/chat-api/src/models/message.py

### NLP Intent Parsing

- [X] T040 [US1] Implement rule-based intent parser using spaCy in services/chat-api/src/services/intent_parser.py
- [X] T041 [US1] Implement LLM-based intent parser using Claude API in services/chat-api/src/services/llm_parser.py
- [X] T042 [US1] Implement hybrid intent parser (rule-based + LLM fallback) in services/chat-api/src/services/hybrid_parser.py
- [X] T043 [US1] Implement date/time parsing using dateparser in services/chat-api/src/services/date_parser.py

### MCP Tool Implementation

- [X] T044 [P] [US1] Implement create_task MCP tool in services/chat-api/src/services/mcp_tools/create_task.py
- [X] T045 [P] [US1] Implement update_task MCP tool in services/chat-api/src/services/mcp_tools/update_task.py
- [X] T046 [P] [US1] Implement complete_task MCP tool in services/chat-api/src/services/mcp_tools/complete_task.py
- [X] T047 [P] [US1] Implement delete_task MCP tool in services/chat-api/src/services/mcp_tools/delete_task.py
- [X] T048 [P] [US1] Implement list_tasks MCP tool in services/chat-api/src/services/mcp_tools/list_tasks.py
- [X] T049 [US1] Implement MCP tool handler (orchestrator) in services/chat-api/src/services/mcp_handler.py

### Event Publishing

- [X] T050 [US1] Implement task.created event publisher in services/chat-api/src/services/events/task_created.py
- [X] T051 [US1] Implement task.updated event publisher in services/chat-api/src/services/events/task_updated.py
- [X] T052 [US1] Implement task.completed event publisher in services/chat-api/src/services/events/task_completed.py
- [X] T053 [US1] Implement task.deleted event publisher in services/chat-api/src/services/events/task_deleted.py

### Chat API Endpoints

- [X] T054 [US1] Implement POST /api/chat endpoint in services/chat-api/src/api/chat.py
- [X] T055 [US1] Implement GET /api/chat/conversations endpoint in services/chat-api/src/api/chat.py
- [X] T056 [US1] Implement GET /api/chat/conversations/{id} endpoint in services/chat-api/src/api/chat.py

### FastAPI Application

- [X] T057 [US1] Implement FastAPI application entry point in services/chat-api/src/main.py
- [X] T058 [US1] Configure CORS and middleware in services/chat-api/src/main.py

### Dockerfile & Deployment

- [X] T059 [US1] Create Dockerfile for Chat API in services/chat-api/Dockerfile
- [X] T060 [US1] Create Helm chart for Chat API in helm/cloud-todo-chatbot/templates/chat-api/

---

## Phase 4: User Story 2 - Set Due Dates and Receive Reminders (P2)

**Story Goal**: Enable users to set due dates on tasks and receive automated reminders.

**Independent Test**: Create task with due date → Wait for reminder time → Verify notification sent.

**Acceptance Criteria**:
- User can set due dates via chat
- System sends reminders 1 hour before due date
- System sends overdue notifications
- Reminders are cancelled when tasks are completed

**Tasks**:

### Notification Service Models

- [x] T061 [P] [US2] Create Reminder SQLModel in services/notification-service/src/models/reminder.py
- [x] T062 [P] [US2] Create Notification model in services/notification-service/src/models/notification.py

### Event Handlers

- [x] T063 [US2] Implement task.created event handler in services/notification-service/src/handlers/task_created_handler.py
- [x] T064 [US2] Implement task.updated event handler in services/notification-service/src/handlers/task_updated_handler.py
- [x] T065 [US2] Implement task.completed event handler in services/notification-service/src/handlers/task_completed_handler.py
- [x] T066 [US2] Implement task.deleted event handler in services/notification-service/src/handlers/task_deleted_handler.py

### Reminder Scheduling

- [x] T067 [US2] Implement reminder scheduler using Dapr Jobs API in services/notification-service/src/services/scheduler.py
- [x] T068 [US2] Implement overdue check scheduler in services/notification-service/src/services/overdue_checker.py

### Notification Delivery

- [x] T069 [US2] Implement push notification sender in services/notification-service/src/services/notification_sender.py
- [x] T070 [US2] Implement reminder.scheduled event publisher in services/notification-service/src/services/events/reminder_scheduled.py
- [x] T071 [US2] Implement reminder.sent event publisher in services/notification-service/src/services/events/reminder_sent.py

### FastAPI Application

- [x] T072 [US2] Implement FastAPI application entry point in services/notification-service/src/main.py
- [x] T073 [US2] Configure Dapr Pub/Sub subscriptions in services/notification-service/src/main.py

### Dockerfile & Deployment

- [x] T074 [US2] Create Dockerfile for Notification Service in services/notification-service/Dockerfile
- [x] T075 [US2] Create Helm chart for Notification Service in helm/cloud-todo-chatbot/templates/notification-service/

---

## Phase 5: User Story 3 - Create Recurring Tasks (P3)

**Story Goal**: Enable users to create recurring tasks that automatically generate new instances.

**Independent Test**: Create recurring task "water plants every Monday" → Wait for Monday → Verify new task instance created.

**Acceptance Criteria**:
- User can create recurring tasks via chat
- System creates new task instances at recurrence time
- User can stop recurring tasks
- Completing an instance doesn't stop recurrence

**Tasks**:

### Recurring Task Service Models

- [x] T076 [P] [US3] Create RecurringTask SQLModel in services/recurring-task-service/src/models/recurring_task.py
- [x] T077 [P] [US3] Create RecurrenceConfig model in services/recurring-task-service/src/models/recurrence_config.py

### Recurrence Engine

- [x] T078 [US3] Implement recurrence pattern parser in services/recurring-task-service/src/services/recurrence_parser.py
- [x] T079 [US3] Implement next execution time calculator in services/recurring-task-service/src/services/execution_calculator.py
- [x] T080 [US3] Implement task instance creator in services/recurring-task-service/src/services/task_creator.py

### Event Handlers

- [x] T081 [US3] Implement recurring task scheduler using Dapr Jobs API in services/recurring-task-service/src/services/scheduler.py
- [x] T082 [US3] Implement recurring.instance.created event publisher in services/recurring-task-service/src/services/events/instance_created.py

### MCP Tools (Chat API Extension)

- [x] T083 [US3] Implement create_recurring_task MCP tool in services/chat-api/src/services/mcp_tools/create_recurring_task.py
- [x] T084 [US3] Implement stop_recurring_task MCP tool in services/chat-api/src/services/mcp_tools/stop_recurring_task.py

### FastAPI Application

- [x] T085 [US3] Implement FastAPI application entry point in services/recurring-task-service/src/main.py

### Dockerfile & Deployment

- [x] T086 [US3] Create Dockerfile for Recurring Task Service in services/recurring-task-service/Dockerfile
- [x] T087 [US3] Create Helm chart for Recurring Task Service in helm/cloud-todo-chatbot/templates/recurring-task-service/

---

## Phase 6: User Story 4 - Organize Tasks with Priorities and Tags (P4)

**Story Goal**: Enable users to assign priorities and tags to tasks for better organization.

**Independent Test**: Create task with high priority and tags → Filter by priority → Verify correct results.

**Acceptance Criteria**:
- User can set task priority via chat
- User can add tags to tasks via chat
- User can filter tasks by priority
- User can filter tasks by tags

**Note**: Priority and tag functionality is already implemented in User Story 1 (T044-T048). This phase adds filtering capabilities.

**Tasks**:

### Search & Filter (Chat API Extension)

- [x] T088 [P] [US4] Implement search_tasks MCP tool in services/chat-api/src/services/mcp_tools/search_tasks.py
- [-] T089 [US4] Implement filter by priority logic in services/chat-api/src/services/filters/priority_filter.py
- [-] T090 [US4] Implement filter by tags logic in services/chat-api/src/services/filters/tag_filter.py

---

## Phase 7: User Story 5 - Search, Filter, and Sort Tasks (P5)

**Story Goal**: Enable users to search, filter, and sort tasks by various criteria.

**Independent Test**: Create multiple tasks → Search by keyword → Verify correct results returned.

**Acceptance Criteria**:
- User can search tasks by keyword
- User can filter by status, priority, tags, due date
- User can sort by due date, priority, creation date
- User can combine multiple filters

**Tasks**:

### Advanced Search & Filtering

- [ ] T091 [P] [US5] Implement keyword search logic in services/chat-api/src/services/search/keyword_search.py
- [ ] T092 [P] [US5] Implement filter by status logic in services/chat-api/src/services/filters/status_filter.py
- [ ] T093 [P] [US5] Implement filter by due date range logic in services/chat-api/src/services/filters/date_filter.py
- [ ] T094 [P] [US5] Implement sort by due date logic in services/chat-api/src/services/sorting/date_sort.py
- [ ] T095 [P] [US5] Implement sort by priority logic in services/chat-api/src/services/sorting/priority_sort.py
- [ ] T096 [P] [US5] Implement sort by creation date logic in services/chat-api/src/services/sorting/creation_sort.py
- [ ] T097 [US5] Implement combined filter orchestrator in services/chat-api/src/services/search/filter_orchestrator.py

---

## Phase 8: User Story 6 - Audit Log for Task Changes (P6)

**Story Goal**: Enable users to view history of changes to their tasks.

**Independent Test**: Create task → Update task → Delete task → Query audit log → Verify all operations logged.

**Acceptance Criteria**:
- All task operations are logged
- Audit logs include old and new values
- User can query audit logs by task ID
- User can query audit logs by date range
- Audit logs are immutable

**Tasks**:

### Audit Log Service Models

- [ ] T098 [P] [US6] Create AuditLog SQLModel in services/audit-log-service/src/models/audit_log.py

### Event Handlers

- [ ] T099 [US6] Implement task.created event handler in services/audit-log-service/src/handlers/task_created_handler.py
- [ ] T100 [US6] Implement task.updated event handler in services/audit-log-service/src/handlers/task_updated_handler.py
- [ ] T101 [US6] Implement task.deleted event handler in services/audit-log-service/src/handlers/task_deleted_handler.py
- [ ] T102 [US6] Implement task.completed event handler in services/audit-log-service/src/handlers/task_completed_handler.py

### Audit Log Persistence

- [ ] T103 [US6] Implement audit logger service in services/audit-log-service/src/services/audit_logger.py
- [ ] T104 [US6] Implement audit log query service in services/audit-log-service/src/services/query_service.py

### API Endpoints

- [ ] T105 [US6] Implement GET /api/audit/task/{task_id} endpoint in services/audit-log-service/src/api/audit.py
- [ ] T106 [US6] Implement GET /api/audit/user/{user_id} endpoint in services/audit-log-service/src/api/audit.py

### MCP Tools (Chat API Extension)

- [ ] T107 [US6] Implement get_task_history MCP tool in services/chat-api/src/services/mcp_tools/get_task_history.py

### FastAPI Application

- [ ] T108 [US6] Implement FastAPI application entry point in services/audit-log-service/src/main.py
- [ ] T109 [US6] Configure Dapr Pub/Sub subscriptions in services/audit-log-service/src/main.py

### Dockerfile & Deployment

- [ ] T110 [US6] Create Dockerfile for Audit Log Service in services/audit-log-service/Dockerfile
- [ ] T111 [US6] Create Helm chart for Audit Log Service in helm/cloud-todo-chatbot/templates/audit-log-service/

---

## Phase 9: Polish & Cross-Cutting Concerns

**Goal**: Add observability, CI/CD, and production-readiness features.

**Tasks**:

### Observability

- [ ] T112 [P] Implement Prometheus metrics exporter in services/chat-api/src/utils/metrics.py
- [ ] T113 [P] Implement OpenTelemetry tracing in services/chat-api/src/utils/tracing.py
- [ ] T114 [P] Create Grafana dashboard configuration in helm/cloud-todo-chatbot/dashboards/task-metrics.json
- [ ] T115 Configure Dapr distributed tracing in helm/cloud-todo-chatbot/templates/dapr-components/tracing.yaml

### CI/CD

- [ ] T116 Create GitHub Actions workflow for Chat API in .github/workflows/chat-api-ci.yaml
- [ ] T117 Create GitHub Actions workflow for Notification Service in .github/workflows/notification-service-ci.yaml
- [ ] T118 Create GitHub Actions workflow for Recurring Task Service in .github/workflows/recurring-task-service-ci.yaml
- [ ] T119 Create GitHub Actions workflow for Audit Log Service in .github/workflows/audit-log-service-ci.yaml
- [ ] T120 Create GitHub Actions workflow for Helm chart deployment in .github/workflows/deploy.yaml

### Helm Chart Finalization

- [ ] T121 Create Helm Chart.yaml in helm/cloud-todo-chatbot/Chart.yaml
- [ ] T122 Create Helm values.yaml (Minikube) in helm/cloud-todo-chatbot/values.yaml
- [ ] T123 Create Helm values-cloud.yaml (Production) in helm/cloud-todo-chatbot/values-cloud.yaml
- [ ] T124 Create Helm README in helm/cloud-todo-chatbot/README.md
- [ ] T125 Create ConfigMap template in helm/cloud-todo-chatbot/templates/configmaps/app-config.yaml
- [ ] T126 Create Secrets template in helm/cloud-todo-chatbot/templates/secrets/app-secrets.yaml

### Documentation

- [ ] T127 Create deployment guide in docs/DEPLOYMENT.md
- [ ] T128 Create troubleshooting guide in docs/TROUBLESHOOTING.md
- [ ] T129 Update main README.md with Phase V information

---

## Dependencies & Execution Order

### Critical Path

```
Phase 1 (Setup) → Phase 2 (Foundational) → Phase 3 (US1 - MVP) → Phase 4-8 (Remaining Stories) → Phase 9 (Polish)
```

### User Story Dependencies

- **US1 (P1)**: No dependencies (can start after Phase 2)
- **US2 (P2)**: Depends on US1 (needs task.created events)
- **US3 (P3)**: Depends on US1 (needs task creation capability)
- **US4 (P4)**: Depends on US1 (extends existing functionality)
- **US5 (P5)**: Depends on US1 (extends existing functionality)
- **US6 (P6)**: Depends on US1 (needs task events to log)

### Parallel Execution Examples

**Phase 1 (Setup)**: T002-T005 can run in parallel (different services)
**Phase 2 (Foundational)**: T022-T025, T026-T029 can run in parallel
**Phase 3 (US1)**: T036-T039 (models), T044-T048 (MCP tools) can run in parallel

---

## Testing Strategy

### Unit Tests (Per Service)

- Test intent parsing accuracy (>95% for common patterns)
- Test MCP tool input validation
- Test event schema validation
- Test idempotency logic
- Test recurrence pattern parsing

### Integration Tests (Per Service)

- Test end-to-end event flow (Chat API → Kafka → Notification Service)
- Test idempotency with duplicate events
- Test Dapr Pub/Sub integration
- Test Dapr State Store integration

### Contract Tests

- Validate event schemas against contracts/events/
- Validate API responses against contracts/chat-api.yaml
- Validate MCP tool schemas against contracts/mcp-tools.yaml

### Performance Tests

- Chat API response time < 500ms P95
- Task search < 200ms P95
- 100 concurrent chat sessions
- 10,000 notifications/hour

---

## Success Metrics

| Metric | Target | Validation Method |
|--------|--------|-------------------|
| Intent parsing accuracy | >95% | Unit tests with test dataset |
| Chat API latency | <500ms P95 | Load testing with k6 |
| Task search latency | <200ms P95 | Database query profiling |
| Reminder delivery accuracy | Within 1 minute | Integration tests |
| Recurring task creation | Within 5 minutes | Integration tests |
| Event processing idempotency | 100% | Duplicate event injection tests |
| Zero data loss | 100% | Service failure simulation tests |

---

## Task Completion Checklist

For each task, ensure:

- [ ] Code follows Phase V Constitution principles
- [ ] All infrastructure via Dapr APIs (no direct SDKs)
- [ ] Events published via Dapr Pub/Sub
- [ ] State managed via Dapr State Store
- [ ] Idempotency implemented for event handlers
- [ ] JWT authentication enforced
- [ ] Structured logging implemented
- [ ] Error handling implemented
- [ ] Type hints added (Python)
- [ ] Docstrings added for public functions
- [ ] Unit tests written (if applicable)
- [ ] Integration tests written (if applicable)

---

**Tasks Status**: ✅ READY FOR IMPLEMENTATION

**Next Steps**:
1. Start with Phase 1 (Setup) tasks T001-T021
2. Proceed to Phase 2 (Foundational) tasks T022-T035
3. Implement MVP (Phase 3 - User Story 1) tasks T036-T060
4. Deploy and validate MVP before proceeding to remaining user stories
5. Implement remaining user stories in priority order (P2-P6)
6. Complete Phase 9 (Polish) for production readiness

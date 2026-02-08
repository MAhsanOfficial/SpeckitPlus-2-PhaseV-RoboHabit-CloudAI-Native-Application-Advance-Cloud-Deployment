# Quickstart Guide: Advanced Cloud Todo Chatbot

**Feature**: 005-cloud-todo-chatbot
**Date**: 2026-02-02
**Target Audience**: Developers implementing Phase V services

## Overview

This guide helps developers quickly set up and understand the Phase V cloud-native todo chatbot architecture. The system consists of four event-driven microservices deployed on Kubernetes with Dapr and Kafka (Redpanda).

---

## Architecture Overview

```
┌─────────────────┐
│   User/Client   │
└────────┬────────┘
         │ HTTP/WebSocket
         ▼
┌─────────────────────────────────────────────────────────┐
│                    Chat API Service                      │
│  - Natural language processing (spaCy + Claude API)     │
│  - MCP tool invocation                                  │
│  - Conversation history management                      │
└────────┬────────────────────────────────────────────────┘
         │ Publishes events via Dapr Pub/Sub
         ▼
┌─────────────────────────────────────────────────────────┐
│              Kafka/Redpanda (Event Bus)                 │
│  Topics: task-events, reminder-events,                  │
│          recurring-task-events                          │
└─────┬───────────────┬───────────────┬───────────────────┘
      │               │               │
      ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ Notification │ │  Recurring   │ │  Audit Log   │
│   Service    │ │Task Service  │ │   Service    │
│              │ │              │ │              │
│ - Reminders  │ │ - Instance   │ │ - Immutable  │
│ - Overdue    │ │   creation   │ │   logging    │
│   checks     │ │ - Scheduling │ │ - History    │
└──────────────┘ └──────────────┘ └──────────────┘
```

---

## Prerequisites

### Required Software

- **Docker Desktop**: 4.25+ with Kubernetes enabled
- **Minikube**: 1.32+ (alternative to Docker Desktop)
- **Helm**: 3.13+
- **Dapr CLI**: 1.12+
- **kubectl**: 1.28+
- **Python**: 3.11+
- **Node.js**: 18+ (for frontend, if needed)

### Required Accounts

- **Redpanda Cloud**: Free tier account (for production)
- **Neon**: Serverless PostgreSQL account (from Phase II/III)
- **Anthropic/OpenAI**: API key for intent parsing

### Environment Setup

```bash
# Install Dapr CLI
curl -fsSL https://raw.githubusercontent.com/dapr/cli/master/install/install.sh | /bin/bash

# Initialize Dapr on Kubernetes
dapr init -k

# Verify Dapr installation
dapr status -k
```

---

## Local Development Setup

### Step 1: Start Infrastructure Dependencies

**Option A: Docker Compose (Recommended for local dev)**

```bash
# Navigate to infrastructure directory
cd helm/infrastructure

# Start Redpanda and Redis
docker-compose -f redpanda/docker-compose.yaml up -d
docker-compose -f redis/docker-compose.yaml up -d

# Verify services are running
docker ps
```

**Option B: Minikube with Helm**

```bash
# Start Minikube
minikube start --cpus=4 --memory=8192

# Install Redpanda
helm repo add redpanda https://charts.redpanda.com
helm install redpanda redpanda/redpanda --set replicas=1

# Install Redis
helm repo add bitnami https://charts.bitnami.com/bitnami
helm install redis bitnami/redis --set auth.enabled=false
```

### Step 2: Configure Dapr Components

```bash
# Create Dapr components directory
mkdir -p ~/.dapr/components

# Copy local development components
cp k8s/dapr-components/pubsub-redpanda-local.yaml ~/.dapr/components/
cp k8s/dapr-components/statestore-redis.yaml ~/.dapr/components/
```

### Step 3: Set Up Environment Variables

Create `.env` file in each service directory:

**services/chat-api/.env**
```bash
# API Keys
ANTHROPIC_API_KEY=your-anthropic-api-key
OPENAI_API_KEY=your-openai-api-key  # Alternative

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/todo_db

# Dapr
DAPR_HTTP_PORT=3500
DAPR_GRPC_PORT=50001

# Service Configuration
SERVICE_NAME=chat-api-service
LOG_LEVEL=INFO
```

**services/notification-service/.env**
```bash
DATABASE_URL=postgresql://user:password@localhost:5432/todo_db
DAPR_HTTP_PORT=3501
DAPR_GRPC_PORT=50002
SERVICE_NAME=notification-service
```

**services/recurring-task-service/.env**
```bash
DATABASE_URL=postgresql://user:password@localhost:5432/todo_db
DAPR_HTTP_PORT=3502
DAPR_GRPC_PORT=50003
SERVICE_NAME=recurring-task-service
```

**services/audit-log-service/.env**
```bash
DATABASE_URL=postgresql://user:password@localhost:5432/todo_db
DAPR_HTTP_PORT=3503
DAPR_GRPC_PORT=50004
SERVICE_NAME=audit-log-service
```

### Step 4: Install Python Dependencies

```bash
# For each service
cd services/chat-api
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Repeat for other services
```

### Step 5: Run Services with Dapr

**Terminal 1: Chat API Service**
```bash
cd services/chat-api
dapr run \
  --app-id chat-api-service \
  --app-port 8000 \
  --dapr-http-port 3500 \
  --dapr-grpc-port 50001 \
  --components-path ~/.dapr/components \
  -- python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2: Notification Service**
```bash
cd services/notification-service
dapr run \
  --app-id notification-service \
  --app-port 8001 \
  --dapr-http-port 3501 \
  --dapr-grpc-port 50002 \
  --components-path ~/.dapr/components \
  -- python -m uvicorn src.main:app --host 0.0.0.0 --port 8001
```

**Terminal 3: Recurring Task Service**
```bash
cd services/recurring-task-service
dapr run \
  --app-id recurring-task-service \
  --app-port 8002 \
  --dapr-http-port 3502 \
  --dapr-grpc-port 50003 \
  --components-path ~/.dapr/components \
  -- python -m uvicorn src.main:app --host 0.0.0.0 --port 8002
```

**Terminal 4: Audit Log Service**
```bash
cd services/audit-log-service
dapr run \
  --app-id audit-log-service \
  --app-port 8003 \
  --dapr-http-port 3503 \
  --dapr-grpc-port 50004 \
  --components-path ~/.dapr/components \
  -- python -m uvicorn src.main:app --host 0.0.0.0 --port 8003
```

---

## Testing the System

### 1. Health Check

```bash
# Check Chat API health
curl http://localhost:8000/health

# Check Dapr sidecar
curl http://localhost:3500/v1.0/healthz
```

### 2. Send Chat Message

```bash
# Create a task via chat
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{
    "message": "Create a task to buy groceries due tomorrow at 5pm with high priority"
  }'

# Expected response:
# {
#   "response": "I've created a high priority task 'buy groceries' due tomorrow at 5pm.",
#   "toolInvoked": "create_task",
#   "toolResult": {
#     "status": "accepted",
#     "eventId": "123e4567-e89b-12d3-a456-426614174000"
#   },
#   "conversationId": "550e8400-e29b-41d4-a716-446655440000",
#   "needsClarification": false
# }
```

### 3. Verify Event Flow

```bash
# Check Kafka topics
docker exec -it redpanda-0 rpk topic list

# Consume events from task-events topic
docker exec -it redpanda-0 rpk topic consume task-events --format json
```

### 4. Check Idempotency

```bash
# Publish duplicate event (same eventId)
# Verify only one task is created in database
```

---

## Key Concepts

### Event-Driven Architecture

All services communicate via events published to Kafka topics:

- **task-events**: Task lifecycle events (created, updated, completed, deleted)
- **reminder-events**: Reminder scheduling and notification events
- **recurring-task-events**: Recurring task instance creation events

### Idempotency

All event handlers are idempotent using Dapr State Store:

```python
# Check if event already processed
idempotency_key = f"processed_events:{service_name}:{event_id}"
state = await dapr_client.get_state("statestore", idempotency_key)

if state.data:
    return {"status": "DUPLICATE"}

# Process event...

# Mark as processed with 7-day TTL
await dapr_client.save_state(
    "statestore",
    idempotency_key,
    json.dumps({"processedAt": timestamp}),
    metadata={"ttlInSeconds": "604800"}
)
```

### MCP Tools

Chat API exposes MCP tools for task operations:

- `create_task`: Create new task
- `update_task`: Update existing task
- `complete_task`: Mark task as completed
- `delete_task`: Delete task
- `search_tasks`: Search and filter tasks
- `list_tasks`: List all tasks
- `create_recurring_task`: Create recurring task template
- `stop_recurring_task`: Stop recurring task
- `get_task_history`: Get audit log history

### Dapr Pub/Sub

All event publishing uses Dapr Pub/Sub API:

```python
await dapr_client.publish_event(
    pubsub_name="redpanda-pubsub",
    topic_name="task-events",
    data=json.dumps(event),
    metadata={"partitionKey": user_id}  # Ensures ordering per user
)
```

### Dapr State Store

State management uses Dapr State Store API:

```python
# Save state with TTL
await dapr_client.save_state(
    store_name="statestore",
    key="cache:user:123:tasks",
    value=json.dumps(data),
    metadata={"ttlInSeconds": "300"}
)

# Get state
state = await dapr_client.get_state("statestore", key)
data = json.loads(state.data) if state.data else None
```

---

## Kubernetes Deployment

### Deploy to Minikube

```bash
# Build Docker images
docker build -t chat-api:latest services/chat-api
docker build -t notification-service:latest services/notification-service
docker build -t recurring-task-service:latest services/recurring-task-service
docker build -t audit-log-service:latest services/audit-log-service

# Load images into Minikube
minikube image load chat-api:latest
minikube image load notification-service:latest
minikube image load recurring-task-service:latest
minikube image load audit-log-service:latest

# Install Helm chart
helm install cloud-todo-chatbot ./helm/cloud-todo-chatbot \
  --values ./helm/cloud-todo-chatbot/values.yaml

# Verify deployment
kubectl get pods
kubectl get services

# Access Chat API
minikube service chat-api-service --url
```

### Deploy to Cloud (Oracle/AKS/GKE)

```bash
# Build and push images to registry
docker build -t your-registry/chat-api:v1.0.0 services/chat-api
docker push your-registry/chat-api:v1.0.0

# Create Kubernetes secrets
kubectl create secret generic redpanda-credentials \
  --from-literal=username=your-username \
  --from-literal=password=your-password

kubectl create secret generic redis-credentials \
  --from-literal=password=your-redis-password

# Install Helm chart with cloud values
helm install cloud-todo-chatbot ./helm/cloud-todo-chatbot \
  --values ./helm/cloud-todo-chatbot/values-cloud.yaml \
  --set image.registry=your-registry \
  --set image.tag=v1.0.0

# Verify deployment
kubectl get pods -w
kubectl logs -f deployment/chat-api-service
```

---

## Troubleshooting

### Issue: Events not being consumed

**Solution**:
```bash
# Check Dapr sidecar logs
kubectl logs -f pod/chat-api-service-xxx -c daprd

# Check Kafka consumer groups
docker exec -it redpanda-0 rpk group list
docker exec -it redpanda-0 rpk group describe notification-service-group

# Verify Dapr Pub/Sub component
kubectl get component redpanda-pubsub -o yaml
```

### Issue: Duplicate events being processed

**Solution**:
```bash
# Check idempotency keys in Redis
redis-cli KEYS "processed_events:*"
redis-cli GET "processed_events:chat-api-service:event-id"

# Verify TTL is set
redis-cli TTL "processed_events:chat-api-service:event-id"
```

### Issue: High latency in chat responses

**Solution**:
- Check if using rule-based parser first (should be <10ms)
- Verify LLM API latency (should be <300ms)
- Check Dapr sidecar overhead
- Monitor Kafka producer latency

---

## Performance Benchmarks

| Metric | Target | Measurement |
|--------|--------|-------------|
| Chat API response time | <500ms P95 | Use `curl -w "@curl-format.txt"` |
| Task search latency | <200ms P95 | Query database directly |
| Event processing latency | <500ms | Measure timestamp diff |
| Reminder delivery accuracy | Within 1 minute | Check reminder.sent events |
| Recurring task creation | Within 5 minutes | Check recurring.instance.created |

---

## Next Steps

1. **Implement Services**: Follow `tasks.md` for implementation tasks
2. **Write Tests**: Use `tests/` structure from research.md
3. **Configure CI/CD**: Set up GitHub Actions for automated deployment
4. **Monitor**: Set up Prometheus + Grafana for observability
5. **Scale**: Configure HPA for horizontal scaling

---

## Resources

- **Spec**: `specs/005-cloud-todo-chatbot/spec.md`
- **Data Model**: `specs/005-cloud-todo-chatbot/data-model.md`
- **API Contracts**: `specs/005-cloud-todo-chatbot/contracts/`
- **Research**: `specs/005-cloud-todo-chatbot/research.md`
- **Dapr Docs**: https://docs.dapr.io
- **Redpanda Docs**: https://docs.redpanda.com
- **Helm Docs**: https://helm.sh/docs

---

**Quickstart Status**: ✅ COMPLETE - Ready for development

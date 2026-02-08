# Phase V Cloud-Native Todo Chatbot - Microservices

This directory contains the four event-driven microservices that comprise the Phase V cloud-native todo chatbot system.

## Architecture Overview

```
┌─────────────────┐
│   Chat API      │ ← User interactions via natural language
│   (Port 8000)   │
└────────┬────────┘
         │ Publishes events
         ▼
┌─────────────────────────────────────────┐
│         Kafka/Redpanda (Events)         │
│  Topics: task-events, reminder-events,  │
│          recurring-task-events          │
└──┬──────────────┬──────────────┬────────┘
   │              │              │
   ▼              ▼              ▼
┌──────────┐  ┌──────────┐  ┌──────────┐
│Notification│ │Recurring │  │Audit Log │
│  Service   │ │Task Svc  │  │ Service  │
│(Port 8002) │ │(Port 8003)│ │(Port 8004)│
└──────────┘  └──────────┘  └──────────┘
```

## Services

### 1. Chat API Service (`chat-api/`)

**Purpose**: Natural language interface for task management

**Key Features**:
- Hybrid NLP intent parsing (spaCy + Claude API)
- MCP tool invocation for task operations
- Event publishing via Dapr Pub/Sub
- JWT authentication
- Conversation history management

**Port**: 8000
**Dapr App ID**: `chat-api`

**Dependencies**:
- FastAPI 0.109+
- Dapr SDK 1.12+
- spaCy (en_core_web_sm)
- Anthropic Claude API
- SQLModel 0.0.14+

**Environment Variables**: See `chat-api/.env.example`

### 2. Notification Service (`notification-service/`)

**Purpose**: Reminder scheduling and notification delivery

**Key Features**:
- Automatic reminder scheduling (1 hour before due date)
- Overdue task notifications
- Multi-channel delivery (push, email, SMS, webhook)
- Event-driven reminder cancellation
- APScheduler for job scheduling

**Port**: 8002
**Dapr App ID**: `notification-service`

**Dependencies**:
- FastAPI 0.109+
- Dapr SDK 1.12+
- APScheduler 3.10+
- SQLModel 0.0.14+

**Environment Variables**: See `notification-service/.env.example`

### 3. Recurring Task Service (`recurring-task-service/`)

**Purpose**: Recurring task template management and instance creation

**Key Features**:
- Recurrence pattern parsing (daily, weekly, monthly, yearly, custom cron)
- Automatic task instance creation
- Next execution time calculation
- Exactly-once processing guarantees
- APScheduler for recurrence checks

**Port**: 8003
**Dapr App ID**: `recurring-task-service`

**Dependencies**:
- FastAPI 0.109+
- Dapr SDK 1.12+
- APScheduler 3.10+
- croniter 2.0+
- SQLModel 0.0.14+

**Environment Variables**: See `recurring-task-service/.env.example`

### 4. Audit Log Service (`audit-log-service/`)

**Purpose**: Immutable audit logging for compliance and history tracking

**Key Features**:
- Append-only audit log storage
- Field-level change tracking
- Query API for audit history
- Event-driven logging (all task operations)
- Data retention policies

**Port**: 8004
**Dapr App ID**: `audit-log-service`

**Dependencies**:
- FastAPI 0.109+
- Dapr SDK 1.12+
- SQLModel 0.0.14+

**Environment Variables**: See `audit-log-service/.env.example`

## Common Infrastructure

All services share:
- **Database**: PostgreSQL 15+ (Neon Serverless)
- **Event Streaming**: Kafka/Redpanda (via Dapr Pub/Sub)
- **State Store**: Redis 7+ (via Dapr State Store)
- **Observability**: OpenTelemetry + Prometheus

## Development Setup

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Dapr CLI 1.12+
- kubectl 1.28+
- Minikube 1.32+ (for local Kubernetes)

### 1. Install Dependencies

```bash
# For each service
cd chat-api
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Download spaCy model (chat-api only)
python -m spacy download en_core_web_sm
```

### 2. Start Infrastructure

```bash
# Start Redpanda
cd ../helm/infrastructure/redpanda
docker-compose up -d

# Start Redis
cd ../redis
docker-compose up -d

# Verify services
docker ps
```

### 3. Configure Environment

```bash
# For each service
cd services/chat-api
cp .env.example .env
# Edit .env with your configuration
```

### 4. Initialize Dapr

```bash
# Initialize Dapr for Kubernetes
dapr init -k

# Apply Dapr components
kubectl apply -f k8s/dapr-components/
```

### 5. Run Services Locally (with Dapr)

```bash
# Terminal 1: Chat API
cd services/chat-api
dapr run --app-id chat-api --app-port 8000 --dapr-http-port 3500 \
  --components-path ../../k8s/dapr-components \
  -- python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Notification Service
cd services/notification-service
dapr run --app-id notification-service --app-port 8002 --dapr-http-port 3501 \
  --components-path ../../k8s/dapr-components \
  -- python -m uvicorn src.main:app --host 0.0.0.0 --port 8002 --reload

# Terminal 3: Recurring Task Service
cd services/recurring-task-service
dapr run --app-id recurring-task-service --app-port 8003 --dapr-http-port 3502 \
  --components-path ../../k8s/dapr-components \
  -- python -m uvicorn src.main:app --host 0.0.0.0 --port 8003 --reload

# Terminal 4: Audit Log Service
cd services/audit-log-service
dapr run --app-id audit-log-service --app-port 8004 --dapr-http-port 3503 \
  --components-path ../../k8s/dapr-components \
  -- python -m uvicorn src.main:app --host 0.0.0.0 --port 8004 --reload
```

## Testing

### Unit Tests

```bash
cd services/chat-api
pytest tests/unit -v
```

### Integration Tests (requires infrastructure)

```bash
cd services/chat-api
pytest tests/integration -v -m integration
```

### Contract Tests

```bash
cd services/chat-api
pytest tests/contract -v -m contract
```

### All Tests

```bash
cd services/chat-api
pytest -v
```

## Building Docker Images

```bash
# Build all services
docker build -t chat-api:latest services/chat-api/
docker build -t notification-service:latest services/notification-service/
docker build -t recurring-task-service:latest services/recurring-task-service/
docker build -t audit-log-service:latest services/audit-log-service/

# Or use docker-compose (if available)
docker-compose build
```

## Deployment

### Local (Minikube)

```bash
# Start Minikube
minikube start --cpus=4 --memory=8192

# Deploy with Helm
helm install cloud-todo-chatbot helm/cloud-todo-chatbot/

# Verify deployment
kubectl get pods
kubectl get services
```

### Cloud (Production)

```bash
# Deploy with cloud-specific values
helm install cloud-todo-chatbot helm/cloud-todo-chatbot/ \
  -f helm/cloud-todo-chatbot/values-cloud.yaml \
  --set secrets.jwtSecretKey=$JWT_SECRET \
  --set secrets.anthropicApiKey=$ANTHROPIC_API_KEY
```

## Service Communication

All services communicate exclusively via Kafka events (Dapr Pub/Sub):

1. **Chat API** publishes events:
   - `task.created`
   - `task.updated`
   - `task.completed`
   - `task.deleted`

2. **Notification Service** consumes:
   - `task.created` → Schedule reminder
   - `task.updated` → Update reminder
   - `task.completed` → Cancel reminder
   - `task.deleted` → Cancel reminder

3. **Recurring Task Service** publishes:
   - `recurring.instance.created`

4. **Audit Log Service** consumes:
   - All task events
   - All reminder events
   - All recurring task events

## Observability

### Health Checks

```bash
curl http://localhost:8000/health  # Chat API
curl http://localhost:8002/health  # Notification Service
curl http://localhost:8003/health  # Recurring Task Service
curl http://localhost:8004/health  # Audit Log Service
```

### Metrics

```bash
curl http://localhost:9090/metrics  # Chat API
curl http://localhost:9091/metrics  # Notification Service
curl http://localhost:9092/metrics  # Recurring Task Service
curl http://localhost:9093/metrics  # Audit Log Service
```

### Logs

```bash
# View logs (Kubernetes)
kubectl logs -f deployment/chat-api
kubectl logs -f deployment/notification-service

# View logs (Docker)
docker logs -f chat-api
```

## Troubleshooting

### Service won't start

```bash
# Check Dapr sidecar
dapr list

# Check logs
kubectl logs -f <pod-name> -c daprd
kubectl logs -f <pod-name> -c <service-name>
```

### Events not being consumed

```bash
# Check Dapr Pub/Sub component
kubectl get component redpanda-pubsub -o yaml

# Check topic subscriptions
kubectl get subscription -o yaml

# Verify Kafka topics
docker exec -it redpanda-local rpk topic list
```

### Database connection issues

```bash
# Check database URL in .env
echo $DATABASE_URL

# Test connection
psql $DATABASE_URL
```

## Phase V Constitution Compliance

All services follow Phase V principles:

- **Event-Driven Architecture (XX)**: All communication via Kafka events
- **Service Decoupling (XXI)**: Independent services, no shared databases
- **Dapr-Only Infrastructure (XXII)**: All infrastructure via Dapr APIs
- **Kafka via Dapr Pub/Sub Only (XXIII)**: No direct Kafka SDK usage
- **Asynchronous Advanced Features (XXIV)**: Non-blocking operations
- **Independent Service Scalability (XXV)**: Stateless, horizontally scalable
- **Environment Portability (XXVI)**: Same code for local and cloud
- **Redpanda Cloud Default (XXVII)**: Production uses Redpanda Cloud
- **Helm-Only Deployment (XXVIII)**: All deployments via Helm charts

## Next Steps

1. Complete Phase 2: Foundational Components (T022-T035)
2. Implement Phase 3: MVP - User Story 1 (T036-T060)
3. Deploy to Minikube for local testing
4. Deploy to cloud for production

## Support

For issues or questions:
- Check `specs/005-cloud-todo-chatbot/` for detailed specifications
- Review `helm/infrastructure/README.md` for infrastructure setup
- See individual service README files (when available)

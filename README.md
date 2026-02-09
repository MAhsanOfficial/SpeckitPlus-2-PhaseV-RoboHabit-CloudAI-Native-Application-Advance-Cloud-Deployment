# 🚀 Habit Tracker & Cloud-Native Todo Chatbot

**Multi-Phase Full-Stack Application with Cloud Deployment**

**Overall Status**: ✅ **PRODUCTION READY**

A comprehensive project journey from simple habit tracking to cloud-native microservices architecture with AI-powered task management.

---

## 📋 Table of Contents

- [Project Journey](#project-journey)
- [Phase Overview](#phase-overview)
- [Phase V - Cloud-Native Todo Chatbot](#phase-v---cloud-native-todo-chatbot)
- [Quick Start](#quick-start)
- [Deployment Options](#deployment-options)
- [Architecture](#architecture)
- [Features](#features)
- [Project Structure](#project-structure)
- [API Documentation](#api-documentation)
- [Development](#development)
- [Monitoring](#monitoring)
- [Documentation](#documentation)

---

## 🎯 Project Journey

Yeh project ek complete learning journey hai jo simple habit tracker se shuru hoke cloud-native microservices tak pohoncha hai:

### Phase I: Habit Tracker Foundation (✅ Complete)
- **Tech Stack**: Next.js 14 + FastAPI + PostgreSQL
- **Features**: 
  - User authentication (JWT)
  - Habit CRUD operations
  - Streak tracking
  - Premium VIP UI with GSAP animations
  - Robotic theme with kinetic effects
- **Status**: Fully functional monolithic application
- **Location**: `frontend/` and `backend/` directories

### Phase II: Enhanced Features (✅ Complete)
- **Added**: 
  - Advanced analytics
  - Habit insights
  - Gemini AI integration for habit analysis
  - Improved UI/UX
  - Better error handling
- **Status**: Production-ready with AI features

### Phase III: Chatbot Integration (✅ Complete)
- **Added**:
  - Natural language chat interface
  - Intelligent chatbot for habit management
  - Conversation persistence
  - MCP (Model Context Protocol) tools
  - Session management
- **Status**: AI-powered habit tracking

### Phase IV: Infrastructure Setup (✅ Complete)
- **Added**:
  - Docker containerization
  - Kubernetes manifests
  - Helm charts
  - Dapr integration
  - Local development setup
- **Status**: Container-ready application

### Phase V: Cloud-Native Microservices (✅ Complete - Current)
- **Complete Rewrite**: Event-driven microservices architecture
- **Services**: 4 independent microservices
- **Infrastructure**: Kubernetes + Dapr + Kafka + Redis
- **Features**: Todo chatbot with reminders, recurring tasks, audit logging
- **Status**: Production-ready cloud-native application

---

## 📊 Phase Overview

| Phase | Focus | Tech Stack | Status | Lines of Code |
|-------|-------|-----------|--------|---------------|
| **Phase I** | Habit Tracker | Next.js + FastAPI | ✅ Complete | ~2,000 |
| **Phase II** | AI Features | + Gemini AI | ✅ Complete | ~2,500 |
| **Phase III** | Chatbot | + Claude AI + MCP | ✅ Complete | ~3,000 |
| **Phase IV** | Infrastructure | + Docker + K8s | ✅ Complete | ~3,500 |
| **Phase V** | Cloud-Native | Microservices + Dapr | ✅ Complete | ~5,000+ |
| **Total** | - | - | ✅ Complete | **~16,000+** |

---

## 🚀 Phase V - Cloud-Native Todo Chatbot

**Current Phase Status**: ✅ **100% COMPLETE & PRODUCTION READY**

Phase V is a **complete cloud-native microservices application** that provides:

- 🤖 **Natural Language Chat Interface** - Create and manage tasks using conversational AI
- 📊 **Event-Driven Architecture** - Microservices communicating via Kafka/Redpanda
- ⏰ **Automated Reminders** - Smart notifications for due dates and overdue tasks
- 🔄 **Recurring Tasks** - Flexible scheduling (daily, weekly, monthly, custom patterns)
- 🔍 **Advanced Search & Filter** - Multi-criteria search with sorting
- 📝 **Audit Logging** - Immutable compliance trail for all operations
- ☁️ **Cloud Deployment** - Ready for AWS, GCP, Azure, or free tier (Upstash)
- 📈 **Full Observability** - Metrics, tracing, and dashboards

---

## ✨ Features

### Core Features ✅

| Feature | Description | Status |
|---------|-------------|--------|
| **Natural Language Chat** | Create tasks via conversational interface | ✅ Complete |
| **Task Management** | CRUD operations with priorities and tags | ✅ Complete |
| **Smart Reminders** | Automated notifications before due dates | ✅ Complete |
| **Recurring Tasks** | Daily, weekly, monthly, custom patterns | ✅ Complete |
| **Search & Filter** | Multi-criteria search with sorting | ✅ Complete |
| **Audit Logging** | Complete history of all operations | ✅ Complete |

### Technical Features ✅

| Feature | Technology | Status |
|---------|-----------|--------|
| **Microservices** | 4 independent services | ✅ Complete |
| **Event Streaming** | Kafka/Redpanda with Dapr | ✅ Complete |
| **State Management** | Redis with Dapr | ✅ Complete |
| **Database** | PostgreSQL (Neon Serverless) | ✅ Complete |
| **Orchestration** | Kubernetes + Helm | ✅ Complete |
| **Observability** | Prometheus + Grafana + OpenTelemetry | ✅ Complete |
| **CI/CD** | GitHub Actions | ✅ Complete |
| **Documentation** | Comprehensive guides | ✅ Complete |

---

## 🏗️ Architecture

### Services

| Service | Port | Purpose | Technology | Status |
|---------|------|---------|-----------|--------|
| **chat-api** | 8000 | Natural language interface, MCP tools | FastAPI + Claude AI | ✅ Complete |
| **notification-service** | 8001 | Reminders and notifications | FastAPI + Dapr Jobs | ✅ Complete |
| **recurring-task-service** | 8002 | Recurring task automation | FastAPI + Scheduler | ✅ Complete |
| **audit-log-service** | 8003 | Immutable audit trail | FastAPI + PostgreSQL | ✅ Complete |

### Infrastructure Stack

```
┌─────────────────────────────────────────────────────────────┐
│                    Kubernetes Cluster                        │
│                                                              │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────┐│
│  │  Chat API  │  │Notification│  │ Recurring  │  │ Audit  ││
│  │  + Dapr    │  │  + Dapr    │  │  + Dapr    │  │ + Dapr ││
│  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  └────┬───┘│
│        │                │                │              │    │
│        └────────────────┴────────────────┴──────────────┘    │
│                          │                                   │
│                    ┌─────▼─────┐                            │
│                    │  Redpanda │  (Kafka-compatible)        │
│                    │  + Redis  │  (Event streaming + State) │
│                    └───────────┘                            │
│                                                              │
│                    ┌───────────┐                            │
│                    │PostgreSQL │  (Neon Serverless)         │
│                    └───────────┘                            │
└─────────────────────────────────────────────────────────────┘
```

### Event Flow

```
User → Chat API → Parse Intent → Execute MCP Tool
                                      ↓
                              Publish Event (Kafka)
                                      ↓
                    ┌─────────────────┼─────────────────┐
                    ↓                 ↓                 ↓
            Notification      Recurring Task      Audit Log
             Service            Service            Service
                    ↓                 ↓                 ↓
              Send Reminder    Create Instance    Log Action
```

### Event Topics

- `tasks.task.created` - New task created
- `tasks.task.updated` - Task modified
- `tasks.task.completed` - Task marked complete
- `tasks.task.deleted` - Task removed
- `reminders.scheduled` - Reminder scheduled
- `reminders.sent` - Reminder delivered
- `recurring.instance.created` - Recurring task instance created

---

## 🚀 Quick Start

### Prerequisites

- **Docker Desktop** (Windows/Mac) or Docker Engine (Linux)
- **Kubernetes** (Minikube, Docker Desktop, or cloud provider)
- **Helm** 3.12+
- **kubectl** 1.27+
- **Dapr CLI** 1.12+

### Option 1: Automated Deployment (Recommended) ⚡

#### Upstash Free Tier (Best for Testing)
```bash
# Git Bash (Windows)
./deploy-to-upstash-free.sh

# PowerShell (Windows)
.\DEPLOY-UPSTASH.ps1
```

#### Redpanda Cloud (Production)
```bash
# Windows
.\DEPLOY-PHASE-V.bat

# Linux/Mac
./deploy-to-redpanda-cloud.sh
```

### Option 2: Manual Deployment

#### Step 1: Start Docker & Minikube
```bash
# Start Docker Desktop (ensure it's running)
docker ps

# Start Minikube
minikube start --cpus=4 --memory=8192 --driver=docker
```

#### Step 2: Install Dapr
```bash
dapr init -k
```

#### Step 3: Create Secrets
```bash
kubectl create secret generic app-secrets \
  --from-literal=database-url="postgresql://user:pass@host/db" \
  --from-literal=anthropic-api-key="sk-ant-..." \
  --from-literal=jwt-secret="your-secret-key-32-chars" \
  --from-literal=kafka-brokers="broker:9092" \
  --from-literal=kafka-username="user" \
  --from-literal=kafka-password="pass" \
  --from-literal=redis-host="redis-host" \
  --from-literal=redis-password="redis-pass"
```

#### Step 4: Deploy Dapr Components
```bash
kubectl apply -f k8s/dapr-components/
```

#### Step 5: Build & Load Images
```bash
# Build images
docker build -t chat-api:latest services/chat-api/
docker build -t notification-service:latest services/notification-service/
docker build -t recurring-task-service:latest services/recurring-task-service/
docker build -t audit-log-service:latest services/audit-log-service/

# Load to Minikube
minikube image load chat-api:latest
minikube image load notification-service:latest
minikube image load recurring-task-service:latest
minikube image load audit-log-service:latest
```

#### Step 6: Deploy with Helm
```bash
helm install cloud-todo-chatbot helm/cloud-todo-chatbot/
```

#### Step 7: Verify
```bash
# Check pods (should show 2/2 Running)
kubectl get pods

# Port forward
kubectl port-forward svc/chat-api 8000:8000

# Test
curl http://localhost:8000/health/live
```

### Verification Script
```powershell
# Run automated verification
.\VERIFY-PHASE-V.ps1

# Or for cloud deployments
.\VERIFY-CLOUD-DEPLOYMENT.ps1
```

---

## 📚 Complete Documentation Index

### Quick Start Guides
- **[README.md](README.md)** - Main documentation (this file)
- **[PHASE-V-README.md](PHASE-V-README.md)** - Phase V quick start
- **[CLOUD-SETUP-CHECKLIST.md](CLOUD-SETUP-CHECKLIST.md)** - Pre-deployment checklist

### Deployment Guides
- **[CLOUD-DEPLOYMENT-GUIDE.md](docs/CLOUD-DEPLOYMENT-GUIDE.md)** - Complete cloud deployment guide
  - Upstash Free Tier
  - AWS EKS
  - Google Cloud GKE
  - Azure AKS
  - Redpanda Cloud
- **[DEPLOYMENT.md](docs/DEPLOYMENT.md)** - General deployment guide
- **[TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)** - Common issues and solutions

### Project Summaries
- **[COMPLETE-PROJECT-SUMMARY.md](COMPLETE-PROJECT-SUMMARY.md)** - Complete project journey
- **[PROJECT-SUMMARY.md](PROJECT-SUMMARY.md)** - Quick overview
- **[PHASE-V-100-PERCENT-COMPLETE.md](PHASE-V-100-PERCENT-COMPLETE.md)** - Completion report
- **[PHASE-V-FINAL-COMPLETION-REPORT.md](PHASE-V-FINAL-COMPLETION-REPORT.md)** - Final status

### Technical Specifications
- **[Phase V Architecture Spec](specs/004-phase-v-cloud-native/spec.md)** - Architecture specification
- **[Implementation Spec](specs/005-cloud-todo-chatbot/spec.md)** - Feature specification
- **[Implementation Plan](specs/005-cloud-todo-chatbot/plan.md)** - Technical plan
- **[Tasks Breakdown](specs/005-cloud-todo-chatbot/tasks.md)** - 129 tasks
- **[Data Model](specs/005-cloud-todo-chatbot/data-model.md)** - Database schema

### Deployment Scripts
- **[DEPLOY-UPSTASH.ps1](DEPLOY-UPSTASH.ps1)** - Upstash free tier deployment (Windows)
- **[deploy-to-upstash-free.sh](deploy-to-upstash-free.sh)** - Upstash deployment (Linux/Mac)
- **[DEPLOY-PHASE-V.ps1](DEPLOY-PHASE-V.ps1)** - Redpanda Cloud deployment (Windows)
- **[DEPLOY-PHASE-V.bat](DEPLOY-PHASE-V.bat)** - Redpanda Cloud deployment (Windows batch)
- **[deploy-to-redpanda-cloud.sh](deploy-to-redpanda-cloud.sh)** - Redpanda deployment (Linux/Mac)

### Verification Scripts
- **[VERIFY-PHASE-V.ps1](VERIFY-PHASE-V.ps1)** - Local deployment verification
- **[VERIFY-CLOUD-DEPLOYMENT.ps1](VERIFY-CLOUD-DEPLOYMENT.ps1)** - Cloud deployment verification

---

## ☁️ Deployment Options

### Quick Comparison

| Option | Cost | Setup Time | Best For | Free Tier |
|--------|------|------------|----------|-----------|
| **Upstash** | FREE | 5 min | Testing, demos | ✅ Yes |
| **Minikube** | FREE | 10 min | Development | ✅ Yes |
| **AWS EKS** | ~$170/mo | 20 min | Production | ❌ No |
| **GCP GKE** | ~$170/mo | 20 min | Production | ❌ No |
| **Azure AKS** | ~$170/mo | 20 min | Production | ❌ No |
| **Redpanda** | ~$100/mo | 10 min | Production | 30-day trial |

### 1. Upstash Free Tier (⭐ Recommended for Testing)
- **Cost**: 100% FREE (no credit card required)
- **Services**: Kafka + Redis (cloud-hosted)
- **Setup Time**: 5 minutes (fully automated)
- **Limits**: 10K messages/day, 10K commands/day, 256MB storage
- **Perfect for**: Testing, demos, learning, small projects

**Quick Deploy**:
```powershell
# Windows - New Setup
.\DEPLOY-UPSTASH.ps1

# Windows - Complete Existing Setup
.\COMPLETE-UPSTASH-SETUP.ps1

# Linux/Mac
./deploy-to-upstash-free.sh
```

**Setup Guide**: See [UPSTASH-SETUP-GUIDE.md](UPSTASH-SETUP-GUIDE.md) for detailed instructions

### 2. Local Development (Minikube)
- **Cost**: FREE
- **Use Case**: Local development and testing
- **Setup Time**: 10-15 minutes
- **Resources**: 4GB RAM, 2 CPU cores
- **Perfect for**: Development, debugging, testing

### 3. AWS EKS (Production)
- **Cost**: ~$170/month
- **Services**: Managed Kubernetes + ECR
- **Setup Time**: 20 minutes
- **Features**: Auto-scaling, high availability, global distribution
- **Perfect for**: Production workloads, enterprise applications

### 4. Google Cloud GKE (Production)
- **Cost**: ~$170/month
- **Services**: Managed Kubernetes + GCR
- **Setup Time**: 20 minutes
- **Features**: Auto-scaling, high availability, global distribution
- **Perfect for**: Production workloads, enterprise applications

### 5. Azure AKS (Production)
- **Cost**: ~$170/month
- **Services**: Managed Kubernetes + ACR
- **Setup Time**: 20 minutes
- **Features**: Auto-scaling, high availability, global distribution
- **Perfect for**: Production workloads, enterprise applications

### 6. Redpanda Cloud (Production)
- **Cost**: ~$100-300/month (30-day free trial)
- **Services**: Managed Kafka (Redpanda)
- **Setup Time**: 10 minutes (automated)
- **Features**: High availability, monitoring, Kafka-compatible
- **Perfect for**: Production with managed event streaming

**Quick Deploy**:
```powershell
# Windows
.\DEPLOY-PHASE-V.bat

# Linux/Mac
./deploy-to-redpanda-cloud.sh
```

---

## 📖 Detailed Cloud Deployment Guides

For detailed step-by-step instructions for each cloud platform:

- **[Cloud Deployment Guide](docs/CLOUD-DEPLOYMENT-GUIDE.md)** - Complete guide for all platforms
- **[Cloud Setup Checklist](CLOUD-SETUP-CHECKLIST.md)** - Pre-deployment checklist
- **[Deployment Guide](docs/DEPLOYMENT.md)** - General deployment instructions
- **[Troubleshooting Guide](docs/TROUBLESHOOTING.md)** - Common issues and solutions

---

## 🚀 Quick Start Examples

### Upstash Free Tier (Fastest)

```powershell
# 1. Create accounts (5 minutes)
# - Upstash: https://upstash.com (Kafka + Redis)
# - Neon: https://neon.tech (PostgreSQL)
# - Anthropic: https://console.anthropic.com (API key)

# 2. Run deployment script
.\DEPLOY-UPSTASH.ps1

# 3. Test
kubectl port-forward svc/chat-api 8000:8000
curl http://localhost:8000/health/live
```

### AWS EKS (Production)

```bash
# 1. Create EKS cluster
eksctl create cluster --name cloud-todo-chatbot --region us-east-1

# 2. Build and push images
aws ecr get-login-password | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com
docker build -t <account>.dkr.ecr.us-east-1.amazonaws.com/chat-api:1.0.0 services/chat-api/
docker push <account>.dkr.ecr.us-east-1.amazonaws.com/chat-api:1.0.0
# ... repeat for other services

# 3. Deploy with Helm
helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot \
  --values ./helm/cloud-todo-chatbot/values-cloud.yaml \
  --set global.imageRegistry=<account>.dkr.ecr.us-east-1.amazonaws.com
```

### GCP GKE (Production)

```bash
# 1. Create GKE cluster
gcloud container clusters create cloud-todo-chatbot --zone us-central1-a

# 2. Build and push images
gcloud auth configure-docker
docker build -t gcr.io/<project>/chat-api:1.0.0 services/chat-api/
docker push gcr.io/<project>/chat-api:1.0.0
# ... repeat for other services

# 3. Deploy with Helm
helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot \
  --values ./helm/cloud-todo-chatbot/values-cloud.yaml \
  --set global.imageRegistry=gcr.io/<project>
```

### Azure AKS (Production)

```bash
# 1. Create AKS cluster
az aks create --resource-group todo-chatbot-rg --name cloud-todo-chatbot

# 2. Build and push images
az acr login --name cloudtodochatbot
docker build -t cloudtodochatbot.azurecr.io/chat-api:1.0.0 services/chat-api/
docker push cloudtodochatbot.azurecr.io/chat-api:1.0.0
# ... repeat for other services

# 3. Deploy with Helm
helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot \
  --values ./helm/cloud-todo-chatbot/values-cloud.yaml \
  --set global.imageRegistry=cloudtodochatbot.azurecr.io
```

#### AWS EKS
```bash
eksctl create cluster --name todo-chatbot --region us-east-1
helm install cloud-todo-chatbot helm/cloud-todo-chatbot/ \
  --values helm/cloud-todo-chatbot/values-cloud.yaml
```

#### GCP GKE
```bash
gcloud container clusters create todo-chatbot --zone us-central1-a
helm install cloud-todo-chatbot helm/cloud-todo-chatbot/
```

#### Azure AKS
```bash
az aks create --resource-group todo-chatbot --name todo-chatbot
helm install cloud-todo-chatbot helm/cloud-todo-chatbot/
```

---

## 📁 Project Structure

```
.
├── services/                           # Microservices
│   ├── chat-api/                      # Natural language chat interface
│   │   ├── src/
│   │   │   ├── api/                   # FastAPI endpoints
│   │   │   ├── models/                # Data models
│   │   │   ├── services/              # Business logic
│   │   │   │   ├── filters/           # Search filters
│   │   │   │   ├── sorting/           # Sorting logic
│   │   │   │   ├── search/            # Search engine
│   │   │   │   └── mcp_tools/         # MCP tool implementations
│   │   │   ├── middleware/            # Auth, CORS
│   │   │   └── utils/                 # Metrics, tracing, logging
│   │   ├── tests/                     # Unit & integration tests
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   │
│   ├── notification-service/          # Reminders and notifications
│   │   ├── src/
│   │   │   ├── handlers/              # Event handlers
│   │   │   ├── services/              # Scheduling, delivery
│   │   │   └── models/                # Reminder models
│   │   └── Dockerfile
│   │
│   ├── recurring-task-service/        # Recurring task automation
│   │   ├── src/
│   │   │   ├── services/              # Recurrence engine
│   │   │   └── models/                # Recurring task models
│   │   └── Dockerfile
│   │
│   └── audit-log-service/             # Audit logging
│       ├── src/
│       │   ├── api/                   # Audit query endpoints
│       │   ├── handlers/              # Event handlers
│       │   ├── models/                # AuditLog model
│       │   └── services/              # Logger & query
│       └── Dockerfile
│
├── helm/                               # Helm charts
│   ├── cloud-todo-chatbot/            # Main application chart
│   │   ├── templates/                 # Kubernetes manifests
│   │   │   ├── chat-api-deployment.yaml
│   │   │   ├── notification-service-deployment.yaml
│   │   │   ├── recurring-task-service-deployment.yaml
│   │   │   ├── audit-log-service-deployment.yaml
│   │   │   └── dapr-components/       # Dapr configurations
│   │   ├── dashboards/                # Grafana dashboards
│   │   ├── values.yaml                # Local/Minikube values
│   │   ├── values-cloud.yaml          # Production cloud values
│   │   └── values-local-upstash.yaml  # Upstash values
│   │
│   └── infrastructure/                # Local infrastructure
│       ├── redpanda/                  # Kafka (local)
│       └── redis/                     # Redis (local)
│
├── k8s/                                # Kubernetes manifests
│   ├── base/                          # Base configurations
│   └── dapr-components/               # Dapr component definitions
│       ├── pubsub-redpanda-local.yaml
│       ├── pubsub-redpanda-cloud.yaml
│       ├── pubsub-upstash-kafka.yaml
│       ├── statestore-redis.yaml
│       ├── statestore-upstash-redis.yaml
│       └── secrets.yaml
│
├── .github/workflows/                  # CI/CD pipelines
│   ├── chat-api-ci.yaml
│   ├── notification-service-ci.yaml
│   ├── recurring-task-service-ci.yaml
│   ├── audit-log-service-ci.yaml
│   └── deploy.yaml
│
├── specs/                              # Feature specifications
│   ├── 004-phase-v-cloud-native/      # Phase V architecture spec
│   └── 005-cloud-todo-chatbot/        # Implementation spec
│       ├── spec.md                    # Feature specification
│       ├── plan.md                    # Implementation plan
│       ├── tasks.md                   # Task breakdown
│       ├── data-model.md              # Data models
│       └── contracts/                 # API contracts
│
├── docs/                               # Documentation
│   ├── DEPLOYMENT.md                  # Deployment guide
│   ├── TROUBLESHOOTING.md             # Troubleshooting guide
│   └── PHASE-V-COMPLETE-GUIDE.md      # Complete guide
│
├── backend/                            # Phase II/III backend (legacy)
│   └── src/                           # Reused for database models
│
├── frontend/                           # Phase II/III frontend (legacy)
│   └── src/                           # Can be integrated
│
├── deploy-to-upstash-free.sh          # Upstash deployment script
├── DEPLOY-UPSTASH.ps1                 # Windows Upstash script
├── deploy-to-redpanda-cloud.sh        # Redpanda deployment script
├── DEPLOY-PHASE-V.bat                 # Windows deployment script
├── VERIFY-PHASE-V.ps1                 # Verification script
├── PHASE-V-100-PERCENT-COMPLETE.md    # Completion report
└── README.md                          # This file
```

---

## 📚 API Documentation

### Chat API (Port 8000)

#### Chat Endpoints
```bash
# Send chat message
POST /api/chat
{
  "message": "Create a task to buy groceries tomorrow at 5pm",
  "conversation_id": "optional-uuid"
}

# List conversations
GET /api/chat/conversations

# Get conversation detail
GET /api/chat/conversations/{id}
```

#### Health Endpoints
```bash
GET /health/live      # Liveness probe
GET /health/ready     # Readiness probe
```

### Notification Service (Port 8001)

```bash
GET /health/live      # Liveness probe
GET /health/ready     # Readiness probe
```

### Recurring Task Service (Port 8002)

```bash
GET /health/live      # Liveness probe
GET /health/ready     # Readiness probe
```

### Audit Log Service (Port 8003)

```bash
# Get task audit history
GET /api/audit/task/{task_id}?user_id={user_id}

# Get user audit history
GET /api/audit/user/{user_id}?start_date=2024-01-01&end_date=2024-12-31&limit=100

# Health endpoints
GET /health/live      # Liveness probe
GET /health/ready     # Readiness probe
```

### MCP Tools (Chat API)

Available tools for natural language processing:

- `create_task` - Create a new task
- `update_task` - Update existing task
- `complete_task` - Mark task as complete
- `delete_task` - Delete a task
- `list_tasks` - List all tasks
- `search_tasks` - Search with filters
- `create_recurring_task` - Create recurring task
- `stop_recurring_task` - Stop recurring task
- `get_task_history` - Get audit history

---

## 🛠️ Development

### Local Development Setup

```bash
# Clone repository
git clone <repo-url>
cd cloud-todo-chatbot

# Install dependencies for a service
cd services/chat-api
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# Run locally with Dapr
dapr run --app-id chat-api \
  --app-port 8000 \
  --dapr-http-port 3500 \
  --components-path ../../k8s/dapr-components \
  -- python -m uvicorn src.main:app --reload
```

### Testing

```bash
# Run unit tests
cd services/chat-api
pytest tests/unit/ -v

# Run integration tests
pytest tests/integration/ -v

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test
pytest tests/unit/test_intent_parser.py -v
```

### Building Docker Images

```bash
# Build single service
docker build -t chat-api:latest services/chat-api/

# Build all services
for service in chat-api notification-service recurring-task-service audit-log-service; do
  docker build -t $service:latest services/$service/
done

# Push to registry
docker tag chat-api:latest your-registry/chat-api:1.0.0
docker push your-registry/chat-api:1.0.0
```

### Code Quality

```bash
# Format code
black services/chat-api/src/

# Lint
flake8 services/chat-api/src/ --max-line-length=100

# Type checking
mypy services/chat-api/src/ --ignore-missing-imports
```

---

## 📊 Monitoring

### Prometheus Metrics

```bash
# Port forward Prometheus
kubectl port-forward svc/prometheus 9090:9090

# Access at http://localhost:9090
```

**Available Metrics**:
- `chat_api_requests_total` - Total requests
- `chat_api_request_duration_seconds` - Request duration
- `chat_api_tasks_created_total` - Tasks created
- `chat_api_tasks_completed_total` - Tasks completed
- `chat_api_events_published_total` - Events published
- `chat_api_active_connections` - Active connections

### Grafana Dashboards

```bash
# Port forward Grafana
kubectl port-forward svc/grafana 3000:80

# Access at http://localhost:3000
# Default: admin/prom-operator
```

**Dashboards**:
- Task Metrics - Task operations and performance
- HTTP Metrics - Request rates and latencies
- Event Metrics - Event publishing and consumption
- System Metrics - CPU, memory, network

### Dapr Dashboard

```bash
# Start Dapr dashboard
dapr dashboard -k -p 8080

# Access at http://localhost:8080
```

### Distributed Tracing

```bash
# View traces in Dapr dashboard
# Or configure Zipkin/Jaeger for advanced tracing
```

### Logs

```bash
# View logs for a service
kubectl logs -l app=chat-api -f

# View Dapr sidecar logs
kubectl logs -l app=chat-api -c daprd -f

# View all logs
kubectl logs -l app=chat-api --all-containers=true -f
```

---

## 📖 Documentation

### Guides
- **[Deployment Guide](docs/DEPLOYMENT.md)** - Complete deployment instructions
- **[Troubleshooting Guide](docs/TROUBLESHOOTING.md)** - Common issues and solutions
- **[Phase V Complete Guide](docs/PHASE-V-COMPLETE-GUIDE.md)** - Comprehensive guide

### Specifications
- **[Phase V Spec](specs/004-phase-v-cloud-native/spec.md)** - Architecture specification
- **[Implementation Spec](specs/005-cloud-todo-chatbot/spec.md)** - Feature specification
- **[Implementation Plan](specs/005-cloud-todo-chatbot/plan.md)** - Technical plan
- **[Tasks Breakdown](specs/005-cloud-todo-chatbot/tasks.md)** - Task list (129 tasks)
- **[Data Model](specs/005-cloud-todo-chatbot/data-model.md)** - Database schema

### Status Reports
- **[100% Complete Report](PHASE-V-100-PERCENT-COMPLETE.md)** - Completion summary
- **[Final Report](PHASE-V-FINAL-COMPLETION-REPORT.md)** - Final status

---

## 🎯 Implementation Status

**Status**: ✅ **100% COMPLETE**

| Phase | Tasks | Status |
|-------|-------|--------|
| Phase 1: Setup & Infrastructure | 21/21 | ✅ Complete |
| Phase 2: Foundational Components | 14/14 | ✅ Complete |
| Phase 3: Chat Interface (MVP) | 25/25 | ✅ Complete |
| Phase 4: Reminders | 15/15 | ✅ Complete |
| Phase 5: Recurring Tasks | 12/12 | ✅ Complete |
| Phase 6: Priorities & Tags | 3/3 | ✅ Complete |
| Phase 7: Search & Filter | 7/7 | ✅ Complete |
| Phase 8: Audit Logging | 14/14 | ✅ Complete |
| Phase 9: Production Polish | 18/18 | ✅ Complete |
| **Total** | **129/129** | **✅ 100%** |

---

## 🚀 Features Implemented

### ✅ Core Features
- [x] Natural language chat interface
- [x] Task CRUD operations
- [x] Priority levels (low, medium, high)
- [x] Tags and categories
- [x] Due dates and reminders
- [x] Recurring tasks (daily, weekly, monthly, custom)
- [x] Search and filter (multi-criteria)
- [x] Audit logging (immutable trail)

### ✅ Technical Features
- [x] Microservices architecture (4 services)
- [x] Event-driven communication (Kafka/Redpanda)
- [x] State management (Redis with Dapr)
- [x] Database persistence (PostgreSQL)
- [x] Kubernetes deployment (Helm charts)
- [x] Service mesh (Dapr)
- [x] Observability (Prometheus + Grafana + OpenTelemetry)
- [x] CI/CD (GitHub Actions)
- [x] Auto-scaling (HPA)
- [x] Health checks and probes
- [x] Distributed tracing
- [x] Structured logging

---

## 🔧 Configuration

### Environment Variables

Each service uses these common variables:

```bash
# Service Configuration
ENVIRONMENT=production
SERVICE_NAME=chat-api
SERVICE_VERSION=1.0.0
DEBUG=false
LOG_LEVEL=INFO

# Database
DATABASE_URL=postgresql://user:pass@host:5432/db

# Dapr
DAPR_HTTP_PORT=3500
DAPR_GRPC_PORT=50001
DAPR_PUBSUB_NAME=pubsub
DAPR_STATE_STORE_NAME=statestore

# API Keys
ANTHROPIC_API_KEY=sk-ant-...
JWT_SECRET=your-secret-key

# Kafka (if not using Dapr)
KAFKA_BROKERS=broker:9092
KAFKA_USERNAME=user
KAFKA_PASSWORD=pass

# Redis (if not using Dapr)
REDIS_HOST=redis-host
REDIS_PORT=6379
REDIS_PASSWORD=pass
```

---

## 🤝 Contributing

This is a Phase V project for GIAIC Hackathon. For contributions:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

---

## 📄 License

Proprietary - GIAIC Hackathon Phase V

---

## 🙏 Acknowledgments

Built with:
- **FastAPI** - Modern Python web framework
- **Dapr** - Distributed application runtime
- **Kubernetes** - Container orchestration
- **Helm** - Package manager for Kubernetes
- **Kafka/Redpanda** - Event streaming
- **Redis** - State store
- **PostgreSQL** - Database
- **Prometheus** - Metrics
- **Grafana** - Dashboards
- **OpenTelemetry** - Distributed tracing
- **Claude AI** - Natural language processing

---

## 📞 Support

### Quick Help
```bash
# Verify deployment
.\VERIFY-PHASE-V.ps1

# Check logs
kubectl logs -l app=chat-api -f

# Dapr dashboard
dapr dashboard -k

# Port forward
kubectl port-forward svc/chat-api 8000:8000
```

### Documentation
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Specifications](specs/005-cloud-todo-chatbot/spec.md)

### Common Issues
- **Pods not starting**: Check `kubectl describe pod <pod-name>`
- **Database connection**: Verify secrets with `kubectl get secrets`
- **Kafka connection**: Check Dapr component with `kubectl describe component pubsub`
- **Image pull errors**: For Minikube, use `minikube image load <image>`

---

## 🎉 Success!

**Phase V is 100% complete and production-ready!**

Deploy now:
```bash
# Upstash (Free)
./deploy-to-upstash-free.sh

# Redpanda Cloud
.\DEPLOY-PHASE-V.bat

# AWS/GCP/Azure
helm install cloud-todo-chatbot helm/cloud-todo-chatbot/ \
  --values helm/cloud-todo-chatbot/values-cloud.yaml
```

**Happy Deploying! 🚀**

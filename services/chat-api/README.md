# Chat API Service

Natural language chat interface for task management.

## Overview

The Chat API service provides a conversational interface for managing tasks through natural language commands. It uses hybrid NLP (rule-based + LLM fallback) for intent parsing and MCP tools for task operations.

## Features

- Natural language task creation, updates, and queries
- Hybrid intent parsing (spaCy + Claude API)
- Event-driven architecture with Dapr Pub/Sub
- JWT authentication
- Idempotent event processing
- Structured logging

## Architecture

```
User → Chat API → Intent Parser → MCP Tools → Event Publisher → Kafka
                                                                    ↓
                                                            Task Service
```

## Development

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- Dapr CLI
- PostgreSQL (Neon Serverless)
- Redis
- Redpanda/Kafka

### Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

2. Configure environment:
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. Start infrastructure:
```bash
# Start Redpanda
cd ../../helm/infrastructure/redpanda
docker-compose up -d

# Start Redis
cd ../redis
docker-compose up -d
```

4. Run service with Dapr:
```bash
dapr run --app-id chat-api --app-port 8000 --dapr-http-port 3500 --dapr-grpc-port 50001 --components-path ../../k8s/dapr-components -- python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

### Testing

```bash
# Run all tests
pytest

# Run unit tests only
pytest -m unit

# Run integration tests
pytest -m integration

# Run with coverage
pytest --cov=src --cov-report=html
```

## API Endpoints

### Health Checks

- `GET /health/live` - Liveness probe
- `GET /health/ready` - Readiness probe

### Chat

- `POST /api/chat` - Send chat message
- `GET /api/chat/conversations` - List conversations
- `GET /api/chat/conversations/{id}` - Get conversation detail

## Configuration

See `.env.example` for all configuration options.

Key settings:
- `DATABASE_URL` - PostgreSQL connection string
- `ANTHROPIC_API_KEY` - Claude API key for LLM parsing
- `JWT_SECRET_KEY` - Secret key for JWT tokens
- `DAPR_HTTP_PORT` - Dapr HTTP port (default: 3500)

## Deployment

### Docker

```bash
docker build -t chat-api:latest .
docker run -p 8000:8000 --env-file .env chat-api:latest
```

### Kubernetes with Helm

```bash
helm install chat-api ../../helm/cloud-todo-chatbot
```

## License

Proprietary - GIAIC Hackathon Phase V

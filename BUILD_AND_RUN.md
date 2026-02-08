# Quick Start: Build and Run

This guide provides quick commands to build and run the Phase V cloud-native todo chatbot system.

## Prerequisites

- Docker Desktop
- Minikube
- kubectl
- Helm 3
- Dapr CLI
- Python 3.11+

## Quick Start (Minikube)

### 1. Start Minikube

```bash
minikube start --cpus=4 --memory=8192 --driver=docker
minikube addons enable ingress
```

### 2. Install Dapr

```bash
dapr init -k
dapr status -k
```

### 3. Start Infrastructure

```bash
# Terminal 1: Start Redpanda
cd helm/infrastructure/redpanda
docker-compose up

# Terminal 2: Start Redis
cd helm/infrastructure/redis
docker-compose up
```

### 4. Build Docker Images

```bash
# Use Minikube Docker daemon
eval $(minikube docker-env)

# Build all services
docker build -t chat-api:latest services/chat-api/
docker build -t notification-service:latest services/notification-service/
docker build -t recurring-task-service:latest services/recurring-task-service/
docker build -t audit-log-service:latest services/audit-log-service/
```

### 5. Apply Dapr Components

```bash
kubectl apply -f k8s/dapr-components/
kubectl get components
```

### 6. Deploy with Helm

```bash
helm install cloud-todo-chatbot ./helm/cloud-todo-chatbot
kubectl get pods
kubectl get services
```

### 7. Access Services

```bash
# Port forward chat-api
kubectl port-forward svc/chat-api 8000:8000

# Test in another terminal
curl http://localhost:8000/health/live
curl http://localhost:8000/
```

### 8. Test Chat API

```bash
# Create a test JWT token (for development)
export JWT_TOKEN="your-test-token"

# Send chat message
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -d '{"message": "Create a task to buy groceries tomorrow at 5pm"}'
```

## Local Development (Without Kubernetes)

### 1. Start Infrastructure

```bash
# Start Redpanda
cd helm/infrastructure/redpanda
docker-compose up -d

# Start Redis
cd helm/infrastructure/redis
docker-compose up -d
```

### 2. Install Dependencies

```bash
cd services/chat-api
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env with your configuration
```

### 4. Run with Dapr

```bash
dapr run \
  --app-id chat-api \
  --app-port 8000 \
  --dapr-http-port 3500 \
  --dapr-grpc-port 50001 \
  --components-path ../../k8s/dapr-components \
  -- python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

### 5. Test Endpoints

```bash
# Health check
curl http://localhost:8000/health/live

# API docs (if DEBUG=true)
open http://localhost:8000/docs
```

## Running Tests

### Unit Tests

```bash
cd services/chat-api
pytest tests/unit/ -v
```

### Integration Tests

```bash
cd services/chat-api
pytest tests/integration/ -v
```

### All Tests with Coverage

```bash
cd services/chat-api
pytest --cov=src --cov-report=html --cov-report=term
```

## Monitoring

### Dapr Dashboard

```bash
dapr dashboard -k
# Open http://localhost:8080
```

### View Logs

```bash
# Chat API logs
kubectl logs -l app=chat-api -f

# Dapr sidecar logs
kubectl logs -l app=chat-api -c daprd -f

# All services
kubectl logs -l app.kubernetes.io/name=cloud-todo-chatbot -f
```

### Check Resources

```bash
kubectl get all
kubectl get pods
kubectl get services
kubectl get components
kubectl top pods
```

## Cleanup

### Stop Services

```bash
# Uninstall Helm release
helm uninstall cloud-todo-chatbot

# Delete Dapr components
kubectl delete -f k8s/dapr-components/

# Stop infrastructure
cd helm/infrastructure/redpanda && docker-compose down
cd helm/infrastructure/redis && docker-compose down

# Stop Minikube
minikube stop
```

### Clean Docker Images

```bash
docker rmi chat-api:latest
docker rmi notification-service:latest
docker rmi recurring-task-service:latest
docker rmi audit-log-service:latest
```

## Troubleshooting

### Pods Not Starting

```bash
kubectl describe pod <pod-name>
kubectl logs <pod-name> -c chat-api
kubectl logs <pod-name> -c daprd
```

### Dapr Issues

```bash
dapr status -k
kubectl get components
kubectl describe component redpanda-pubsub
```

### Network Issues

```bash
kubectl get svc
kubectl get ingress
kubectl port-forward svc/chat-api 8000:8000
```

### Reset Everything

```bash
helm uninstall cloud-todo-chatbot
kubectl delete -f k8s/dapr-components/
dapr uninstall -k
minikube delete
minikube start --cpus=4 --memory=8192
```

## Production Deployment

For production deployment to cloud Kubernetes:

```bash
# Build and push images
export REGISTRY=ghcr.io/your-org
docker build -t $REGISTRY/chat-api:1.0.0 services/chat-api/
docker push $REGISTRY/chat-api:1.0.0

# Deploy with production values
helm install cloud-todo-chatbot ./helm/cloud-todo-chatbot \
  --values ./helm/cloud-todo-chatbot/values-cloud.yaml \
  --set global.imageRegistry=$REGISTRY
```

See [DEPLOYMENT.md](docs/DEPLOYMENT.md) for complete production deployment guide.

## Support

- **Documentation**: See `docs/` directory
- **Troubleshooting**: See `docs/TROUBLESHOOTING.md`
- **API Docs**: http://localhost:8000/docs (when DEBUG=true)
- **Dapr Dashboard**: http://localhost:8080 (when running `dapr dashboard -k`)

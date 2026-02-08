# Phase V Deployment Guide

Complete guide for deploying the Cloud-Native Todo Chatbot system.

## Prerequisites

### Required Tools
- Docker Desktop (Windows/Mac) or Docker Engine (Linux)
- Kubernetes cluster (Minikube, Docker Desktop, or cloud provider)
- Helm 3.12+
- kubectl 1.27+
- Dapr CLI 1.12+

### Required Credentials
- PostgreSQL database URL (Neon recommended)
- Anthropic API key
- Kafka/Redpanda credentials (Upstash or Redpanda Cloud)
- Redis credentials (Upstash recommended)
- JWT secret key (32+ characters)

## Quick Start (Local Development)

### 1. Start Docker Desktop
```bash
# Ensure Docker is running
docker ps
```

### 2. Start Minikube
```bash
minikube start --cpus=4 --memory=8192 --driver=docker
```

### 3. Install Dapr
```bash
dapr init -k
```

### 4. Create Secrets
```bash
kubectl create secret generic app-secrets \
  --from-literal=database-url="postgresql://..." \
  --from-literal=anthropic-api-key="sk-..." \
  --from-literal=jwt-secret="your-secret-key" \
  --from-literal=kafka-brokers="..." \
  --from-literal=kafka-username="..." \
  --from-literal=kafka-password="..." \
  --from-literal=redis-host="..." \
  --from-literal=redis-password="..."
```

### 5. Deploy Dapr Components
```bash
kubectl apply -f k8s/dapr-components/
```

### 6. Build Docker Images
```bash
# Chat API
docker build -t chat-api:latest services/chat-api/

# Notification Service
docker build -t notification-service:latest services/notification-service/

# Recurring Task Service
docker build -t recurring-task-service:latest services/recurring-task-service/

# Audit Log Service
docker build -t audit-log-service:latest services/audit-log-service/
```

### 7. Load Images to Minikube
```bash
minikube image load chat-api:latest
minikube image load notification-service:latest
minikube image load recurring-task-service:latest
minikube image load audit-log-service:latest
```

### 8. Deploy with Helm
```bash
helm install cloud-todo-chatbot helm/cloud-todo-chatbot/ \
  --values helm/cloud-todo-chatbot/values.yaml
```

### 9. Verify Deployment
```bash
# Check pods
kubectl get pods

# Check services
kubectl get svc

# Check Dapr components
kubectl get components

# Port forward
kubectl port-forward svc/chat-api 8000:8000
```

### 10. Test
```bash
# Health check
curl http://localhost:8000/health/live

# Create task
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{"message": "Create a task to buy groceries"}'
```

## Production Deployment

### 1. Configure Cloud Provider
```bash
# AWS EKS
eksctl create cluster --name todo-chatbot --region us-east-1

# GCP GKE
gcloud container clusters create todo-chatbot --zone us-central1-a

# Azure AKS
az aks create --resource-group todo-chatbot --name todo-chatbot
```

### 2. Install Dapr
```bash
dapr init -k --enable-ha=true --enable-mtls=true
```

### 3. Deploy with Production Values
```bash
helm install cloud-todo-chatbot helm/cloud-todo-chatbot/ \
  --values helm/cloud-todo-chatbot/values-cloud.yaml \
  --set chatApi.image.tag=1.0.0 \
  --set notificationService.image.tag=1.0.0 \
  --set recurringTaskService.image.tag=1.0.0 \
  --set auditLogService.image.tag=1.0.0
```

### 4. Configure Ingress
```bash
# Install NGINX Ingress Controller
helm install ingress-nginx ingress-nginx/ingress-nginx

# Install cert-manager for TLS
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml
```

### 5. Configure Monitoring
```bash
# Install Prometheus
helm install prometheus prometheus-community/kube-prometheus-stack

# Install Grafana dashboards
kubectl apply -f helm/cloud-todo-chatbot/dashboards/
```

## Automated Deployment (Recommended)

### Using Upstash (Free Tier)
```bash
# Git Bash (Windows)
./deploy-to-upstash-free.sh

# PowerShell (Windows)
.\DEPLOY-UPSTASH.ps1
```

### Using Redpanda Cloud
```bash
# Windows
.\DEPLOY-PHASE-V.bat

# Linux/Mac
./deploy-to-redpanda-cloud.sh
```

## Verification

### Check All Services
```bash
.\VERIFY-PHASE-V.ps1
```

### Manual Verification
```bash
# Check pods (should show 2/2 Running)
kubectl get pods

# Check Dapr components
kubectl get components

# Check secrets
kubectl get secrets

# View logs
kubectl logs -l app=chat-api -f
kubectl logs -l app=notification-service -f
kubectl logs -l app=recurring-task-service -f
kubectl logs -l app=audit-log-service -f

# Dapr dashboard
dapr dashboard -k
```

## Troubleshooting

### Pods Not Starting
```bash
# Check pod status
kubectl describe pod <pod-name>

# Check events
kubectl get events --sort-by='.lastTimestamp'

# Check Dapr sidecar
kubectl logs <pod-name> -c daprd
```

### Database Connection Issues
```bash
# Test database connection
kubectl run -it --rm debug --image=postgres:15 --restart=Never -- \
  psql "postgresql://..."
```

### Kafka Connection Issues
```bash
# Check Dapr component
kubectl describe component pubsub

# Test Kafka connection
kubectl run -it --rm kafka-test --image=confluentinc/cp-kafka:latest --restart=Never -- \
  kafka-console-producer --broker-list <broker> --topic test
```

### Image Pull Issues
```bash
# For Minikube
minikube image ls
minikube image load <image-name>

# For cloud providers
docker login
docker push <image-name>
```

## Scaling

### Manual Scaling
```bash
# Scale chat-api
kubectl scale deployment chat-api --replicas=3

# Scale notification-service
kubectl scale deployment notification-service --replicas=2
```

### Auto-scaling
```bash
# Enable HPA
kubectl autoscale deployment chat-api \
  --cpu-percent=70 \
  --min=2 \
  --max=10
```

## Monitoring

### Prometheus Metrics
```bash
# Port forward Prometheus
kubectl port-forward svc/prometheus-kube-prometheus-prometheus 9090:9090

# Access at http://localhost:9090
```

### Grafana Dashboards
```bash
# Port forward Grafana
kubectl port-forward svc/prometheus-grafana 3000:80

# Access at http://localhost:3000
# Default credentials: admin/prom-operator
```

### Dapr Dashboard
```bash
dapr dashboard -k -p 8080

# Access at http://localhost:8080
```

## Backup and Recovery

### Database Backup
```bash
# Backup PostgreSQL
pg_dump "postgresql://..." > backup.sql

# Restore
psql "postgresql://..." < backup.sql
```

### Kubernetes Resources
```bash
# Backup all resources
kubectl get all -o yaml > backup.yaml

# Restore
kubectl apply -f backup.yaml
```

## Cleanup

### Remove Deployment
```bash
# Uninstall Helm chart
helm uninstall cloud-todo-chatbot

# Delete secrets
kubectl delete secret app-secrets

# Delete Dapr components
kubectl delete -f k8s/dapr-components/
```

### Stop Minikube
```bash
minikube stop
minikube delete
```

## Next Steps

- Configure CI/CD pipelines
- Set up monitoring alerts
- Configure backup automation
- Implement disaster recovery
- Performance testing
- Security hardening

## Support

For issues and questions:
- Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- Review logs: `kubectl logs -l app=chat-api -f`
- Run verification: `.\VERIFY-PHASE-V.ps1`
- Check Dapr dashboard: `dapr dashboard -k`

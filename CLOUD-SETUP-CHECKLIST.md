# ☁️ Cloud Setup Checklist

Quick checklist for cloud deployment of Phase V.

---

## 📋 Pre-Deployment Checklist

### 1. Accounts Setup ✅

- [ ] **Database**: Neon PostgreSQL account created
  - URL: https://neon.tech
  - Free tier: ✅ Available
  - Connection string copied

- [ ] **AI API**: Anthropic Claude API key obtained
  - URL: https://console.anthropic.com
  - API key copied: `sk-ant-xxx`

- [ ] **Event Streaming**: Choose one
  - [ ] Upstash Kafka (FREE) - https://upstash.com
  - [ ] Redpanda Cloud (30-day trial) - https://redpanda.com
  - [ ] Self-hosted Kafka/Redpanda

- [ ] **State Store**: Choose one
  - [ ] Upstash Redis (FREE) - https://upstash.com
  - [ ] Cloud Redis (AWS/GCP/Azure)
  - [ ] Self-hosted Redis

### 2. Tools Installation ✅

- [ ] **Docker**: Installed and running
  ```bash
  docker --version
  docker ps
  ```

- [ ] **Kubernetes CLI**: kubectl installed
  ```bash
  kubectl version --client
  ```

- [ ] **Helm**: Package manager installed
  ```bash
  helm version
  ```

- [ ] **Dapr CLI**: Installed
  ```bash
  dapr version
  ```

- [ ] **Cloud CLI**: Choose one
  - [ ] AWS CLI: `aws --version`
  - [ ] GCP CLI: `gcloud --version`
  - [ ] Azure CLI: `az --version`

### 3. Kubernetes Cluster ✅

Choose your deployment target:

- [ ] **Local Development**: Minikube
  ```bash
  minikube start --cpus=4 --memory=8192
  ```

- [ ] **AWS EKS**: Cluster created
  ```bash
  eksctl create cluster --name cloud-todo-chatbot
  ```

- [ ] **GCP GKE**: Cluster created
  ```bash
  gcloud container clusters create cloud-todo-chatbot
  ```

- [ ] **Azure AKS**: Cluster created
  ```bash
  az aks create --name cloud-todo-chatbot
  ```

### 4. Credentials Collected ✅

- [ ] **Database URL**
  ```
  postgresql://user:pass@host.neon.tech:5432/db
  ```

- [ ] **Anthropic API Key**
  ```
  sk-ant-xxx
  ```

- [ ] **JWT Secret Key** (min 32 characters)
  ```
  your-secret-key-32-chars-minimum
  ```

- [ ] **Kafka Credentials** (if using Upstash/Redpanda)
  - Endpoint: `xxx.upstash.io:9092`
  - Username: `xxx`
  - Password: `xxx`

- [ ] **Redis Credentials** (if using Upstash)
  - Endpoint: `redis-xxx.upstash.io:6379`
  - Password: `xxx`

---

## 🚀 Deployment Steps

### Step 1: Initialize Dapr ✅

```bash
# Initialize Dapr on Kubernetes
dapr init -k

# Verify Dapr installation
dapr status -k

# Expected output:
# NAME                   NAMESPACE    HEALTHY  STATUS   REPLICAS  VERSION  AGE
# dapr-operator          dapr-system  True     Running  1         1.12.0   1m
# dapr-sidecar-injector  dapr-system  True     Running  1         1.12.0   1m
# dapr-sentry            dapr-system  True     Running  1         1.12.0   1m
# dapr-placement-server  dapr-system  True     Running  1         1.12.0   1m
```

- [ ] Dapr initialized successfully
- [ ] All Dapr components running

### Step 2: Create Kubernetes Secrets ✅

```bash
# Database credentials
kubectl create secret generic db-credentials \
  --from-literal=database-url="postgresql://user:pass@host/db"

# API keys
kubectl create secret generic api-keys \
  --from-literal=anthropic-api-key="sk-ant-xxx" \
  --from-literal=jwt-secret-key="your-secret-key-32-chars"

# Kafka credentials (if using Upstash/Redpanda)
kubectl create secret generic kafka-credentials \
  --from-literal=username="xxx" \
  --from-literal=password="xxx"

# Redis credentials (if using Upstash)
kubectl create secret generic redis-credentials \
  --from-literal=password="xxx"

# Verify secrets
kubectl get secrets
```

- [ ] Database credentials created
- [ ] API keys created
- [ ] Kafka credentials created (if applicable)
- [ ] Redis credentials created (if applicable)

### Step 3: Configure Dapr Components ✅

```bash
# Apply Dapr components
kubectl apply -f k8s/dapr-components/

# Verify components
kubectl get components

# Expected output:
# NAME                AGE
# pubsub              1m
# statestore          1m
# secretstore         1m
```

- [ ] Pub/Sub component configured
- [ ] State store component configured
- [ ] Secret store component configured

### Step 4: Build and Push Docker Images ✅

#### For Minikube (Local)
```bash
# Use Minikube's Docker daemon
eval $(minikube docker-env)

# Build images
docker build -t chat-api:latest services/chat-api/
docker build -t notification-service:latest services/notification-service/
docker build -t recurring-task-service:latest services/recurring-task-service/
docker build -t audit-log-service:latest services/audit-log-service/
```

#### For Cloud (AWS/GCP/Azure)
```bash
# Set registry (replace with your registry)
REGISTRY="your-registry.com"

# Build and push
docker build -t $REGISTRY/chat-api:1.0.0 services/chat-api/
docker push $REGISTRY/chat-api:1.0.0

docker build -t $REGISTRY/notification-service:1.0.0 services/notification-service/
docker push $REGISTRY/notification-service:1.0.0

docker build -t $REGISTRY/recurring-task-service:1.0.0 services/recurring-task-service/
docker push $REGISTRY/recurring-task-service:1.0.0

docker build -t $REGISTRY/audit-log-service:1.0.0 services/audit-log-service/
docker push $REGISTRY/audit-log-service:1.0.0
```

- [ ] All images built successfully
- [ ] All images pushed to registry (if cloud)

### Step 5: Deploy with Helm ✅

#### For Minikube (Local)
```bash
helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot \
  --set global.imageRegistry="" \
  --set chatApi.image.pullPolicy=Never \
  --set notificationService.image.pullPolicy=Never \
  --set recurringTaskService.image.pullPolicy=Never \
  --set auditLogService.image.pullPolicy=Never \
  --wait \
  --timeout 10m
```

#### For Cloud (Production)
```bash
helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot \
  --values ./helm/cloud-todo-chatbot/values-cloud.yaml \
  --set global.imageRegistry=$REGISTRY \
  --set chatApi.image.tag=1.0.0 \
  --set notificationService.image.tag=1.0.0 \
  --set recurringTaskService.image.tag=1.0.0 \
  --set auditLogService.image.tag=1.0.0 \
  --wait \
  --timeout 10m
```

- [ ] Helm chart deployed successfully
- [ ] All pods running

### Step 6: Verify Deployment ✅

```bash
# Check pods (should show 2/2 READY)
kubectl get pods

# Check services
kubectl get services

# Check Dapr components
kubectl get components

# Port forward and test
kubectl port-forward svc/chat-api 8000:8000

# In new terminal
curl http://localhost:8000/health/live
# Expected: {"status":"healthy"}
```

- [ ] All pods running (2/2 READY)
- [ ] All services created
- [ ] Health check passing

---

## 📊 Post-Deployment Verification

### 1. Health Checks ✅

```bash
# Chat API
curl http://localhost:8000/health/live
curl http://localhost:8000/health/ready

# Notification Service
kubectl port-forward svc/notification-service 8001:8001
curl http://localhost:8001/health/live

# Recurring Task Service
kubectl port-forward svc/recurring-task-service 8002:8002
curl http://localhost:8002/health/live

# Audit Log Service
kubectl port-forward svc/audit-log-service 8003:8003
curl http://localhost:8003/health/live
```

- [ ] Chat API healthy
- [ ] Notification service healthy
- [ ] Recurring task service healthy
- [ ] Audit log service healthy

### 2. Functional Tests ✅

```bash
# Create a task
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "message": "Create a task to test deployment"
  }'

# List tasks
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "message": "Show me all tasks"
  }'
```

- [ ] Task creation working
- [ ] Task listing working
- [ ] Events being published

### 3. Monitoring Setup ✅

```bash
# Dapr Dashboard
dapr dashboard -k -p 8080
# Access: http://localhost:8080

# Prometheus (if enabled)
kubectl port-forward svc/prometheus 9090:9090
# Access: http://localhost:9090

# Grafana (if enabled)
kubectl port-forward svc/grafana 3000:80
# Access: http://localhost:3000
```

- [ ] Dapr dashboard accessible
- [ ] Prometheus accessible (if enabled)
- [ ] Grafana accessible (if enabled)

### 4. Logs Verification ✅

```bash
# Check logs for each service
kubectl logs -l app=chat-api -c chat-api --tail=50
kubectl logs -l app=notification-service -c notification-service --tail=50
kubectl logs -l app=recurring-task-service -c recurring-task-service --tail=50
kubectl logs -l app=audit-log-service -c audit-log-service --tail=50

# Check Dapr sidecar logs
kubectl logs -l app=chat-api -c daprd --tail=50
```

- [ ] No error logs
- [ ] Services logging correctly
- [ ] Dapr sidecars working

---

## 🎯 Deployment Options Summary

### Option 1: Upstash Free Tier (Recommended for Testing)

**Cost**: FREE ✅  
**Setup Time**: 5 minutes  
**Best For**: Testing, demos, learning

**Quick Deploy**:
```bash
# Windows
.\DEPLOY-UPSTASH.ps1

# Linux/Mac
./deploy-to-upstash-free.sh
```

- [ ] Upstash Kafka configured
- [ ] Upstash Redis configured
- [ ] Deployed successfully

### Option 2: AWS EKS (Production)

**Cost**: ~$170/month  
**Setup Time**: 20 minutes  
**Best For**: Production workloads

**Quick Deploy**:
```bash
eksctl create cluster --name cloud-todo-chatbot
# Follow AWS EKS section in CLOUD-DEPLOYMENT-GUIDE.md
```

- [ ] EKS cluster created
- [ ] ECR repositories created
- [ ] Images pushed to ECR
- [ ] Application deployed

### Option 3: GCP GKE (Production)

**Cost**: ~$170/month  
**Setup Time**: 20 minutes  
**Best For**: Production workloads

**Quick Deploy**:
```bash
gcloud container clusters create cloud-todo-chatbot
# Follow GCP GKE section in CLOUD-DEPLOYMENT-GUIDE.md
```

- [ ] GKE cluster created
- [ ] GCR repositories created
- [ ] Images pushed to GCR
- [ ] Application deployed

### Option 4: Azure AKS (Production)

**Cost**: ~$170/month  
**Setup Time**: 20 minutes  
**Best For**: Production workloads

**Quick Deploy**:
```bash
az aks create --name cloud-todo-chatbot
# Follow Azure AKS section in CLOUD-DEPLOYMENT-GUIDE.md
```

- [ ] AKS cluster created
- [ ] ACR repositories created
- [ ] Images pushed to ACR
- [ ] Application deployed

### Option 5: Minikube (Local Development)

**Cost**: FREE ✅  
**Setup Time**: 10 minutes  
**Best For**: Local development

**Quick Deploy**:
```bash
minikube start --cpus=4 --memory=8192
dapr init -k
# Follow local deployment steps
```

- [ ] Minikube started
- [ ] Dapr initialized
- [ ] Application deployed locally

---

## 🐛 Troubleshooting Checklist

### Pods Not Starting

- [ ] Check pod status: `kubectl get pods`
- [ ] Describe pod: `kubectl describe pod <pod-name>`
- [ ] Check logs: `kubectl logs <pod-name> -c <container-name>`
- [ ] Check events: `kubectl get events --sort-by='.lastTimestamp'`

### Database Connection Issues

- [ ] Verify secret exists: `kubectl get secret db-credentials`
- [ ] Check connection string format
- [ ] Test connection from pod
- [ ] Check database firewall rules

### Kafka Connection Issues

- [ ] Verify Dapr component: `kubectl describe component pubsub`
- [ ] Check Kafka credentials
- [ ] Check Dapr sidecar logs: `kubectl logs <pod-name> -c daprd`
- [ ] Verify Kafka broker accessibility

### Image Pull Errors

- [ ] For Minikube: Use `minikube image load <image>`
- [ ] For cloud: Verify registry credentials
- [ ] Check image name and tag
- [ ] Verify imagePullPolicy setting

---

## 📚 Documentation References

- [ ] [README.md](README.md) - Main documentation
- [ ] [CLOUD-DEPLOYMENT-GUIDE.md](docs/CLOUD-DEPLOYMENT-GUIDE.md) - Detailed cloud guide
- [ ] [DEPLOYMENT.md](docs/DEPLOYMENT.md) - General deployment guide
- [ ] [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) - Troubleshooting guide
- [ ] [Specification](specs/005-cloud-todo-chatbot/spec.md) - Feature specification

---

## ✅ Deployment Complete!

Once all checkboxes are marked:

🎉 **Congratulations!** Your Phase V application is now running in the cloud!

**Next Steps**:
1. Configure custom domain (optional)
2. Set up SSL/TLS certificates (optional)
3. Configure monitoring alerts
4. Set up backup and disaster recovery
5. Document your deployment

**Support**:
- Check logs: `kubectl logs -l app=chat-api -f`
- Dapr dashboard: `dapr dashboard -k`
- Health check: `curl http://localhost:8000/health/live`

**Happy Cloud Computing! ☁️**

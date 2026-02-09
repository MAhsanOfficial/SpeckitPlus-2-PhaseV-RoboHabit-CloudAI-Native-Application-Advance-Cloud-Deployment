# ☁️ Cloud Deployment Guide

Complete guide for deploying Phase V to various cloud platforms.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Prerequisites](#prerequisites)
- [Deployment Options](#deployment-options)
- [Option 1: Upstash Free Tier](#option-1-upstash-free-tier-recommended)
- [Option 2: AWS EKS](#option-2-aws-eks)
- [Option 3: Google Cloud GKE](#option-3-google-cloud-gke)
- [Option 4: Azure AKS](#option-4-azure-aks)
- [Option 5: Redpanda Cloud](#option-5-redpanda-cloud)
- [Post-Deployment](#post-deployment)
- [Monitoring](#monitoring)
- [Troubleshooting](#troubleshooting)

---

## 🎯 Overview

Phase V can be deployed to any Kubernetes cluster. This guide covers:

- **Free Tier**: Upstash (100% free, no credit card)
- **Cloud Providers**: AWS, GCP, Azure
- **Managed Kafka**: Redpanda Cloud
- **Local Development**: Minikube

---

## ✅ Prerequisites

### Required Tools

```bash
# Kubernetes CLI
kubectl version --client

# Helm package manager
helm version

# Dapr CLI
dapr version

# Docker
docker --version

# Cloud CLI (choose one)
aws --version        # For AWS
gcloud --version     # For GCP
az --version         # For Azure
```

### Required Accounts

1. **Database**: [Neon](https://neon.tech) (PostgreSQL - Free tier)
2. **AI API**: [Anthropic](https://console.anthropic.com) (Claude API)
3. **Event Streaming**: Choose one:
   - [Upstash](https://upstash.com) (Free tier - Recommended)
   - [Redpanda Cloud](https://redpanda.com) (30-day trial)
   - Self-hosted Kafka/Redpanda

---

## 🚀 Deployment Options

### Comparison Table

| Option | Cost | Setup Time | Best For | Scalability |
|--------|------|------------|----------|-------------|
| **Upstash Free** | FREE | 5 min | Testing, demos | Low |
| **AWS EKS** | $70+/month | 20 min | Production | High |
| **GCP GKE** | $70+/month | 20 min | Production | High |
| **Azure AKS** | $70+/month | 20 min | Production | High |
| **Redpanda Cloud** | $100+/month | 10 min | Production | High |
| **Minikube** | FREE | 10 min | Development | Low |

---

## Option 1: Upstash Free Tier (Recommended)

**100% FREE - No Credit Card Required**

### Step 1: Create Upstash Accounts

#### Kafka Setup
1. Go to [Upstash Console](https://console.upstash.com)
2. Sign up (free, no credit card)
3. Create Kafka cluster:
   - Click "Create Cluster"
   - Choose region (closest to you)
   - Free tier selected automatically
4. Copy credentials:
   - Endpoint: `xxx.upstash.io:9092`
   - Username: `xxx`
   - Password: `xxx`

#### Redis Setup
1. In Upstash Console, go to Redis
2. Create Redis database:
   - Click "Create Database"
   - Choose region (same as Kafka)
   - Free tier selected automatically
3. Copy credentials:
   - Endpoint: `redis-xxx.upstash.io:6379`
   - Password: `xxx`

### Step 2: Create Neon Database

1. Go to [Neon Console](https://console.neon.tech)
2. Sign up (free tier)
3. Create project
4. Copy connection string:
   ```
   postgresql://user:pass@ep-xxx.us-east-2.aws.neon.tech/neondb
   ```

### Step 3: Get Anthropic API Key

1. Go to [Anthropic Console](https://console.anthropic.com)
2. Sign up / Login
3. Create API key
4. Copy key: `sk-ant-xxx`

### Step 4: Deploy

#### Windows (PowerShell)
```powershell
# Run deployment script
.\DEPLOY-UPSTASH.ps1
```

#### Linux/Mac (Bash)
```bash
# Make script executable
chmod +x deploy-to-upstash-free.sh

# Run deployment
./deploy-to-upstash-free.sh
```

### Step 5: Verify

```bash
# Check pods
kubectl get pods

# Expected output:
# NAME                                    READY   STATUS    RESTARTS   AGE
# chat-api-xxx                           2/2     Running   0          2m
# notification-service-xxx               2/2     Running   0          2m
# recurring-task-service-xxx             2/2     Running   0          2m
# audit-log-service-xxx                  2/2     Running   0          2m

# Test health endpoint
kubectl port-forward svc/chat-api 8000:8000
curl http://localhost:8000/health/live
```

### Upstash Free Tier Limits

- **Kafka**: 10,000 messages/day
- **Redis**: 10,000 commands/day
- **Storage**: 256 MB
- **Retention**: 7 days

**Perfect for**: Testing, demos, learning, small projects

---

## Option 2: AWS EKS

### Prerequisites

```bash
# Install AWS CLI
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Install eksctl
curl --silent --location "https://github.com/weaveworks/eksctl/releases/latest/download/eksctl_$(uname -s)_amd64.tar.gz" | tar xz -C /tmp
sudo mv /tmp/eksctl /usr/local/bin

# Configure AWS credentials
aws configure
```

### Step 1: Create EKS Cluster

```bash
# Create cluster (takes 15-20 minutes)
eksctl create cluster \
  --name cloud-todo-chatbot \
  --region us-east-1 \
  --nodegroup-name standard-workers \
  --node-type t3.medium \
  --nodes 3 \
  --nodes-min 1 \
  --nodes-max 4 \
  --managed

# Verify cluster
kubectl get nodes
```

### Step 2: Install Dapr

```bash
# Initialize Dapr on EKS
dapr init -k --enable-ha=true

# Wait for Dapr to be ready
kubectl wait --for=condition=ready pod \
  -l app=dapr-operator \
  -n dapr-system \
  --timeout=300s
```

### Step 3: Create Secrets

```bash
# Database credentials
kubectl create secret generic db-credentials \
  --from-literal=database-url="postgresql://user:pass@host/db"

# API keys
kubectl create secret generic api-keys \
  --from-literal=anthropic-api-key="sk-ant-xxx" \
  --from-literal=jwt-secret-key="your-secret-key-32-chars"

# Kafka credentials (if using Upstash or Redpanda Cloud)
kubectl create secret generic kafka-credentials \
  --from-literal=username="xxx" \
  --from-literal=password="xxx"

# Redis credentials (if using Upstash)
kubectl create secret generic redis-credentials \
  --from-literal=password="xxx"
```

### Step 4: Configure Container Registry

```bash
# Create ECR repositories
aws ecr create-repository --repository-name chat-api
aws ecr create-repository --repository-name notification-service
aws ecr create-repository --repository-name recurring-task-service
aws ecr create-repository --repository-name audit-log-service

# Login to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  <account-id>.dkr.ecr.us-east-1.amazonaws.com

# Build and push images
REGISTRY="<account-id>.dkr.ecr.us-east-1.amazonaws.com"

docker build -t $REGISTRY/chat-api:1.0.0 services/chat-api/
docker push $REGISTRY/chat-api:1.0.0

docker build -t $REGISTRY/notification-service:1.0.0 services/notification-service/
docker push $REGISTRY/notification-service:1.0.0

docker build -t $REGISTRY/recurring-task-service:1.0.0 services/recurring-task-service/
docker push $REGISTRY/recurring-task-service:1.0.0

docker build -t $REGISTRY/audit-log-service:1.0.0 services/audit-log-service/
docker push $REGISTRY/audit-log-service:1.0.0
```

### Step 5: Deploy with Helm

```bash
# Deploy application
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

### Step 6: Configure Load Balancer

```bash
# Get load balancer URL
kubectl get svc chat-api

# Expected output:
# NAME       TYPE           CLUSTER-IP      EXTERNAL-IP                                                              PORT(S)
# chat-api   LoadBalancer   10.100.xxx.xxx  xxx.us-east-1.elb.amazonaws.com   8000:30080/TCP

# Test
curl http://<EXTERNAL-IP>:8000/health/live
```

### Cost Estimate (AWS EKS)

- **EKS Control Plane**: $73/month
- **EC2 Instances** (3x t3.medium): ~$75/month
- **Load Balancer**: ~$20/month
- **Data Transfer**: Variable
- **Total**: ~$170/month

---

## Option 3: Google Cloud GKE

### Prerequisites

```bash
# Install gcloud CLI
curl https://sdk.cloud.google.com | bash
exec -l $SHELL

# Initialize gcloud
gcloud init

# Install kubectl
gcloud components install kubectl
```

### Step 1: Create GKE Cluster

```bash
# Set project
gcloud config set project YOUR_PROJECT_ID

# Create cluster (takes 10-15 minutes)
gcloud container clusters create cloud-todo-chatbot \
  --zone us-central1-a \
  --num-nodes 3 \
  --machine-type n1-standard-2 \
  --enable-autoscaling \
  --min-nodes 1 \
  --max-nodes 5

# Get credentials
gcloud container clusters get-credentials cloud-todo-chatbot \
  --zone us-central1-a

# Verify
kubectl get nodes
```

### Step 2: Install Dapr

```bash
dapr init -k --enable-ha=true
kubectl wait --for=condition=ready pod \
  -l app=dapr-operator \
  -n dapr-system \
  --timeout=300s
```

### Step 3: Configure Container Registry

```bash
# Enable Container Registry
gcloud services enable containerregistry.googleapis.com

# Configure Docker
gcloud auth configure-docker

# Build and push images
PROJECT_ID=$(gcloud config get-value project)
REGISTRY="gcr.io/$PROJECT_ID"

docker build -t $REGISTRY/chat-api:1.0.0 services/chat-api/
docker push $REGISTRY/chat-api:1.0.0

docker build -t $REGISTRY/notification-service:1.0.0 services/notification-service/
docker push $REGISTRY/notification-service:1.0.0

docker build -t $REGISTRY/recurring-task-service:1.0.0 services/recurring-task-service/
docker push $REGISTRY/recurring-task-service:1.0.0

docker build -t $REGISTRY/audit-log-service:1.0.0 services/audit-log-service/
docker push $REGISTRY/audit-log-service:1.0.0
```

### Step 4: Create Secrets

```bash
# Same as AWS EKS (Step 3)
kubectl create secret generic db-credentials \
  --from-literal=database-url="postgresql://user:pass@host/db"

kubectl create secret generic api-keys \
  --from-literal=anthropic-api-key="sk-ant-xxx" \
  --from-literal=jwt-secret-key="your-secret-key-32-chars"
```

### Step 5: Deploy with Helm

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

### Cost Estimate (GCP GKE)

- **GKE Cluster**: Free (for zonal clusters)
- **Compute Instances** (3x n1-standard-2): ~$150/month
- **Load Balancer**: ~$20/month
- **Total**: ~$170/month

---

## Option 4: Azure AKS

### Prerequisites

```bash
# Install Azure CLI
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# Login
az login

# Install kubectl
az aks install-cli
```

### Step 1: Create AKS Cluster

```bash
# Create resource group
az group create \
  --name cloud-todo-chatbot-rg \
  --location eastus

# Create AKS cluster (takes 10-15 minutes)
az aks create \
  --resource-group cloud-todo-chatbot-rg \
  --name cloud-todo-chatbot \
  --node-count 3 \
  --node-vm-size Standard_D2s_v3 \
  --enable-managed-identity \
  --generate-ssh-keys

# Get credentials
az aks get-credentials \
  --resource-group cloud-todo-chatbot-rg \
  --name cloud-todo-chatbot

# Verify
kubectl get nodes
```

### Step 2: Install Dapr

```bash
dapr init -k --enable-ha=true
kubectl wait --for=condition=ready pod \
  -l app=dapr-operator \
  -n dapr-system \
  --timeout=300s
```

### Step 3: Configure Container Registry

```bash
# Create Azure Container Registry
az acr create \
  --resource-group cloud-todo-chatbot-rg \
  --name cloudtodochatbot \
  --sku Basic

# Login to ACR
az acr login --name cloudtodochatbot

# Attach ACR to AKS
az aks update \
  --resource-group cloud-todo-chatbot-rg \
  --name cloud-todo-chatbot \
  --attach-acr cloudtodochatbot

# Build and push images
REGISTRY="cloudtodochatbot.azurecr.io"

docker build -t $REGISTRY/chat-api:1.0.0 services/chat-api/
docker push $REGISTRY/chat-api:1.0.0

docker build -t $REGISTRY/notification-service:1.0.0 services/notification-service/
docker push $REGISTRY/notification-service:1.0.0

docker build -t $REGISTRY/recurring-task-service:1.0.0 services/recurring-task-service/
docker push $REGISTRY/recurring-task-service:1.0.0

docker build -t $REGISTRY/audit-log-service:1.0.0 services/audit-log-service/
docker push $REGISTRY/audit-log-service:1.0.0
```

### Step 4: Create Secrets

```bash
# Same as AWS EKS (Step 3)
kubectl create secret generic db-credentials \
  --from-literal=database-url="postgresql://user:pass@host/db"

kubectl create secret generic api-keys \
  --from-literal=anthropic-api-key="sk-ant-xxx" \
  --from-literal=jwt-secret-key="your-secret-key-32-chars"
```

### Step 5: Deploy with Helm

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

### Cost Estimate (Azure AKS)

- **AKS Control Plane**: Free
- **Virtual Machines** (3x Standard_D2s_v3): ~$150/month
- **Load Balancer**: ~$20/month
- **Total**: ~$170/month

---

## Option 5: Redpanda Cloud

**Managed Kafka with 30-day free trial**

### Step 1: Create Redpanda Account

1. Go to [Redpanda Cloud](https://redpanda.com/try-redpanda)
2. Sign up (30-day free trial)
3. Create cluster:
   - Choose cloud provider (AWS/GCP)
   - Select region
   - Choose smallest tier for testing

### Step 2: Get Credentials

1. Go to cluster "Connect" tab
2. Copy:
   - Bootstrap Server: `seed-xxx.cloud.redpanda.com:9092`
   - Username: `xxx`
   - Password: `xxx`

### Step 3: Deploy

#### Windows
```powershell
.\DEPLOY-PHASE-V.ps1
```

#### Linux/Mac
```bash
./deploy-to-redpanda-cloud.sh
```

### Cost Estimate (Redpanda Cloud)

- **Starter Tier**: $100-300/month (after trial)
- **Production Tier**: $500+/month

---

## 📊 Post-Deployment

### Verify Deployment

```bash
# Check all pods are running
kubectl get pods

# Expected: All pods should show 2/2 READY
# NAME                                    READY   STATUS    RESTARTS   AGE
# chat-api-xxx                           2/2     Running   0          2m
# notification-service-xxx               2/2     Running   0          2m
# recurring-task-service-xxx             2/2     Running   0          2m
# audit-log-service-xxx                  2/2     Running   0          2m

# Check services
kubectl get services

# Check Dapr components
kubectl get components
```

### Test Health Endpoints

```bash
# Port forward
kubectl port-forward svc/chat-api 8000:8000

# Test (in new terminal)
curl http://localhost:8000/health/live
# Expected: {"status":"healthy"}

curl http://localhost:8000/health/ready
# Expected: {"status":"ready"}
```

### Test Chat API

```bash
# Create a task
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "message": "Create a task to buy groceries tomorrow at 5pm"
  }'

# Expected: Task created successfully
```

---

## 📈 Monitoring

### Dapr Dashboard

```bash
# Start Dapr dashboard
dapr dashboard -k -p 8080

# Access at http://localhost:8080
```

### Prometheus

```bash
# Port forward Prometheus
kubectl port-forward svc/prometheus 9090:9090

# Access at http://localhost:9090
```

### Grafana

```bash
# Port forward Grafana
kubectl port-forward svc/grafana 3000:80

# Access at http://localhost:3000
# Default credentials: admin / prom-operator
```

### View Logs

```bash
# Chat API logs
kubectl logs -l app=chat-api -c chat-api -f

# Notification service logs
kubectl logs -l app=notification-service -c notification-service -f

# All services
kubectl logs -l app.kubernetes.io/name=cloud-todo-chatbot --all-containers=true -f
```

---

## 🐛 Troubleshooting

### Pods Not Starting

```bash
# Describe pod
kubectl describe pod <pod-name>

# Check events
kubectl get events --sort-by='.lastTimestamp'

# Check logs
kubectl logs <pod-name> -c <container-name>
```

### Database Connection Issues

```bash
# Verify secret
kubectl get secret db-credentials -o yaml

# Test connection from pod
kubectl exec -it <pod-name> -c chat-api -- \
  python -c "import psycopg2; conn = psycopg2.connect('$DATABASE_URL'); print('Connected!')"
```

### Kafka Connection Issues

```bash
# Check Dapr component
kubectl describe component pubsub

# Check Dapr sidecar logs
kubectl logs <pod-name> -c daprd
```

### Image Pull Errors

```bash
# For Minikube
minikube image load <image-name>:latest

# For cloud providers
# Ensure registry credentials are configured
kubectl create secret docker-registry regcred \
  --docker-server=<registry> \
  --docker-username=<username> \
  --docker-password=<password>
```

---

## 🔄 Updates and Rollbacks

### Update Application

```bash
# Build new image
docker build -t $REGISTRY/chat-api:1.1.0 services/chat-api/
docker push $REGISTRY/chat-api:1.1.0

# Update deployment
helm upgrade cloud-todo-chatbot ./helm/cloud-todo-chatbot \
  --set chatApi.image.tag=1.1.0 \
  --reuse-values

# Check rollout status
kubectl rollout status deployment/chat-api
```

### Rollback

```bash
# Rollback to previous version
helm rollback cloud-todo-chatbot

# Or rollback deployment
kubectl rollout undo deployment/chat-api
```

---

## 🧹 Cleanup

### Delete Application

```bash
# Uninstall Helm release
helm uninstall cloud-todo-chatbot

# Delete secrets
kubectl delete secret db-credentials api-keys kafka-credentials redis-credentials

# Delete Dapr components
kubectl delete -f k8s/dapr-components/
```

### Delete Cluster

#### AWS EKS
```bash
eksctl delete cluster --name cloud-todo-chatbot
```

#### GCP GKE
```bash
gcloud container clusters delete cloud-todo-chatbot --zone us-central1-a
```

#### Azure AKS
```bash
az group delete --name cloud-todo-chatbot-rg --yes --no-wait
```

---

## 📚 Additional Resources

- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [Helm Documentation](https://helm.sh/docs/)
- [Dapr Documentation](https://docs.dapr.io/)
- [Upstash Documentation](https://docs.upstash.com/)
- [Redpanda Documentation](https://docs.redpanda.com/)

---

## 🎉 Success!

Your Phase V application is now running in the cloud!

**Next Steps**:
1. Configure custom domain
2. Set up SSL/TLS certificates
3. Configure auto-scaling
4. Set up monitoring alerts
5. Configure backup and disaster recovery

**Happy Cloud Computing! ☁️**

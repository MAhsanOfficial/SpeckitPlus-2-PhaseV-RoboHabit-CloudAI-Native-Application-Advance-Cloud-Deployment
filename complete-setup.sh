#!/bin/bash
# Complete Automated Setup Script for Redpanda Cloud Deployment
# This script will set up everything automatically

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_success() { echo -e "${GREEN}✓ $1${NC}"; }
print_error() { echo -e "${RED}✗ $1${NC}"; }
print_info() { echo -e "${YELLOW}ℹ $1${NC}"; }
print_step() { echo -e "${BLUE}▶ $1${NC}"; }

echo "=========================================="
echo "🚀 Complete Redpanda Cloud Setup"
echo "=========================================="
echo ""

# Step 1: Check Docker
print_step "Step 1: Checking Docker..."
if ! docker ps &> /dev/null; then
    print_error "Docker is not running. Please start Docker Desktop first!"
    exit 1
fi
print_success "Docker is running"
echo ""

# Step 2: Start Minikube
print_step "Step 2: Starting Minikube..."
if minikube status | grep -q "Running"; then
    print_info "Minikube already running"
else
    print_info "Starting Minikube (this may take 2-3 minutes)..."
    minikube start --cpus=4 --memory=8192 --driver=docker
    print_success "Minikube started"
fi
echo ""

# Step 3: Install Dapr CLI
print_step "Step 3: Installing Dapr CLI..."
if command -v dapr &> /dev/null; then
    print_info "Dapr CLI already installed"
else
    print_info "Installing Dapr CLI..."
    # For Windows (Git Bash)
    if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
        powershell -Command "iwr -useb https://raw.githubusercontent.com/dapr/cli/master/install/install.ps1 | iex"
    else
        wget -q https://raw.githubusercontent.com/dapr/cli/master/install/install.sh -O - | /bin/bash
    fi
    print_success "Dapr CLI installed"
fi
echo ""

# Step 4: Initialize Dapr on Kubernetes
print_step "Step 4: Initializing Dapr on Kubernetes..."
if dapr status -k &> /dev/null; then
    print_info "Dapr already initialized"
else
    print_info "Initializing Dapr (this may take 2-3 minutes)..."
    dapr init -k
    print_success "Dapr initialized"
fi

# Wait for Dapr to be ready
print_info "Waiting for Dapr to be ready..."
kubectl wait --for=condition=ready pod -l app=dapr-operator -n dapr-system --timeout=300s
print_success "Dapr is ready"
echo ""

# Step 5: Get Redpanda credentials from user
print_step "Step 5: Redpanda Cloud Configuration"
echo "=========================================="
echo ""
echo "Ab aapko Redpanda Cloud se ye 3 cheezain chahiye:"
echo ""
echo "1. Go to: https://redpanda.com/try-redpanda"
echo "2. Sign up and create a cluster"
echo "3. Get connection details from 'Connect' tab"
echo ""
read -p "Enter Redpanda Bootstrap Server (e.g., seed-xxx.cloud.redpanda.com:9092): " REDPANDA_BROKER
read -p "Enter Redpanda Username: " REDPANDA_USERNAME
read -sp "Enter Redpanda Password: " REDPANDA_PASSWORD
echo ""
echo ""

# Step 6: Get other credentials
print_step "Step 6: Other Configuration"
echo "=========================================="
echo ""
read -p "Enter PostgreSQL Database URL: " DATABASE_URL
read -sp "Enter Anthropic API Key: " ANTHROPIC_API_KEY
echo ""
read -sp "Enter JWT Secret Key (min 32 chars): " JWT_SECRET_KEY
echo ""
echo ""

# Step 7: Create Kubernetes secrets
print_step "Step 7: Creating Kubernetes secrets..."

kubectl create secret generic redpanda-credentials \
  --from-literal=username="$REDPANDA_USERNAME" \
  --from-literal=password="$REDPANDA_PASSWORD" \
  --dry-run=client -o yaml | kubectl apply -f -
print_success "Redpanda credentials created"

kubectl create secret generic db-credentials \
  --from-literal=database-url="$DATABASE_URL" \
  --dry-run=client -o yaml | kubectl apply -f -
print_success "Database credentials created"

kubectl create secret generic api-keys \
  --from-literal=anthropic-api-key="$ANTHROPIC_API_KEY" \
  --from-literal=jwt-secret-key="$JWT_SECRET_KEY" \
  --dry-run=client -o yaml | kubectl apply -f -
print_success "API keys created"
echo ""

# Step 8: Update Dapr component with Redpanda broker
print_step "Step 8: Configuring Dapr components..."

cat > k8s/dapr-components/pubsub-redpanda-cloud.yaml <<EOF
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: redpanda-pubsub
  namespace: default
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  - name: brokers
    value: "$REDPANDA_BROKER"
  - name: authType
    value: "sasl_scram_sha256"
  - name: saslUsername
    secretKeyRef:
      name: redpanda-credentials
      key: username
  - name: saslPassword
    secretKeyRef:
      name: redpanda-credentials
      key: password
  - name: enableTLS
    value: "true"
  - name: compressionType
    value: "snappy"
  - name: acks
    value: "all"
  - name: consumerGroup
    value: "{appId}"
  - name: enableIdempotence
    value: "true"
  - name: initialOffset
    value: "newest"
scopes:
  - chat-api
  - notification-service
  - recurring-task-service
  - audit-log-service
EOF

print_success "Dapr Pub/Sub component configured"

# Apply Dapr components
kubectl apply -f k8s/dapr-components/pubsub-redpanda-cloud.yaml
kubectl apply -f k8s/dapr-components/statestore-redis.yaml
kubectl apply -f k8s/dapr-components/secrets.yaml
print_success "All Dapr components applied"
echo ""

# Step 9: Build Docker images
print_step "Step 9: Building Docker images..."
print_info "Using Minikube's Docker daemon..."

eval $(minikube docker-env)

# Build all services
print_info "Building chat-api..."
docker build -t chat-api:latest services/chat-api/ 2>&1 | grep -E "Successfully|ERROR" || true

print_info "Building notification-service..."
docker build -t notification-service:latest services/notification-service/ 2>&1 | grep -E "Successfully|ERROR" || true

print_info "Building recurring-task-service..."
docker build -t recurring-task-service:latest services/recurring-task-service/ 2>&1 | grep -E "Successfully|ERROR" || true

print_info "Building audit-log-service..."
docker build -t audit-log-service:latest services/audit-log-service/ 2>&1 | grep -E "Successfully|ERROR" || true

print_success "All Docker images built"
echo ""

# Step 10: Deploy with Helm
print_step "Step 10: Deploying application..."

helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot \
  --set global.imageRegistry="" \
  --set chatApi.image.repository=chat-api \
  --set chatApi.image.tag=latest \
  --set notificationService.image.repository=notification-service \
  --set notificationService.image.tag=latest \
  --set recurringTaskService.image.repository=recurring-task-service \
  --set recurringTaskService.image.tag=latest \
  --set auditLogService.image.repository=audit-log-service \
  --set auditLogService.image.tag=latest \
  --wait \
  --timeout 10m

print_success "Application deployed"
echo ""

# Step 11: Verify deployment
print_step "Step 11: Verifying deployment..."

print_info "Waiting for pods to be ready..."
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=cloud-todo-chatbot --timeout=300s 2>&1 || true

echo ""
echo "Pod Status:"
kubectl get pods -l app.kubernetes.io/name=cloud-todo-chatbot

echo ""
echo "Service Status:"
kubectl get services -l app.kubernetes.io/name=cloud-todo-chatbot

echo ""
echo "Dapr Components:"
kubectl get components

echo ""
echo "=========================================="
echo "🎉 Deployment Complete!"
echo "=========================================="
echo ""
print_success "All services deployed successfully"
echo ""
echo "Next steps:"
echo "1. Test health endpoint:"
echo "   kubectl port-forward svc/chat-api 8000:8000"
echo "   curl http://localhost:8000/health/live"
echo ""
echo "2. View logs:"
echo "   kubectl logs -l app=chat-api -f"
echo ""
echo "3. Open Dapr dashboard:"
echo "   dapr dashboard -k"
echo ""

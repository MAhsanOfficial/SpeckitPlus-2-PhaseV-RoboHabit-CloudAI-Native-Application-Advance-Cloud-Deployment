#!/bin/bash
# Redpanda Cloud Deployment Automation Script
# Usage: ./deploy-to-redpanda-cloud.sh

set -e  # Exit on error

echo "=========================================="
echo "Redpanda Cloud Deployment Script"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}ℹ $1${NC}"
}

# Check prerequisites
echo "Step 1: Checking prerequisites..."
echo "-----------------------------------"

# Check kubectl
if ! command -v kubectl &> /dev/null; then
    print_error "kubectl not found. Please install kubectl first."
    exit 1
fi
print_success "kubectl found"

# Check helm
if ! command -v helm &> /dev/null; then
    print_error "helm not found. Please install helm first."
    exit 1
fi
print_success "helm found"

# Check dapr
if ! command -v dapr &> /dev/null; then
    print_error "dapr CLI not found. Please install dapr CLI first."
    exit 1
fi
print_success "dapr CLI found"

# Check docker
if ! command -v docker &> /dev/null; then
    print_error "docker not found. Please install docker first."
    exit 1
fi
print_success "docker found"

echo ""

# Get configuration from user
echo "Step 2: Configuration"
echo "-----------------------------------"

read -p "Enter your Redpanda bootstrap server (e.g., seed-abc123.cloud.redpanda.com:9092): " REDPANDA_BROKER
read -p "Enter your Redpanda SASL username: " REDPANDA_USERNAME
read -sp "Enter your Redpanda SASL password: " REDPANDA_PASSWORD
echo ""
read -p "Enter your PostgreSQL database URL: " DATABASE_URL
read -sp "Enter your Redis password: " REDIS_PASSWORD
echo ""
read -sp "Enter your Anthropic API key: " ANTHROPIC_API_KEY
echo ""
read -sp "Enter your JWT secret key (min 32 chars): " JWT_SECRET_KEY
echo ""
read -p "Enter your GitHub username (for container registry): " GITHUB_USERNAME
read -p "Enter your Docker registry (default: ghcr.io/$GITHUB_USERNAME): " REGISTRY
REGISTRY=${REGISTRY:-ghcr.io/$GITHUB_USERNAME}

echo ""
print_info "Configuration collected successfully"
echo ""

# Create Kubernetes secrets
echo "Step 3: Creating Kubernetes secrets..."
echo "-----------------------------------"

# Redpanda credentials
kubectl create secret generic redpanda-credentials \
  --from-literal=username="$REDPANDA_USERNAME" \
  --from-literal=password="$REDPANDA_PASSWORD" \
  --dry-run=client -o yaml | kubectl apply -f -
print_success "Redpanda credentials secret created"

# Database credentials
kubectl create secret generic db-credentials \
  --from-literal=database-url="$DATABASE_URL" \
  --dry-run=client -o yaml | kubectl apply -f -
print_success "Database credentials secret created"

# Redis credentials
kubectl create secret generic redis-credentials \
  --from-literal=password="$REDIS_PASSWORD" \
  --dry-run=client -o yaml | kubectl apply -f -
print_success "Redis credentials secret created"

# API keys
kubectl create secret generic api-keys \
  --from-literal=anthropic-api-key="$ANTHROPIC_API_KEY" \
  --from-literal=jwt-secret-key="$JWT_SECRET_KEY" \
  --dry-run=client -o yaml | kubectl apply -f -
print_success "API keys secret created"

echo ""

# Update Dapr component with Redpanda broker
echo "Step 4: Updating Dapr component..."
echo "-----------------------------------"

# Create temporary file with updated broker
cat > /tmp/pubsub-redpanda-cloud.yaml <<EOF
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
  - name: maxMessageBytes
    value: "1048576"
scopes:
  - chat-api
  - notification-service
  - recurring-task-service
  - audit-log-service
EOF

cp /tmp/pubsub-redpanda-cloud.yaml k8s/dapr-components/pubsub-redpanda-cloud.yaml
print_success "Dapr component updated with your Redpanda broker"

echo ""

# Install Dapr on Kubernetes
echo "Step 5: Installing Dapr on Kubernetes..."
echo "-----------------------------------"

if dapr status -k &> /dev/null; then
    print_info "Dapr already installed"
else
    dapr init -k --enable-ha=true --enable-mtls=true
    print_success "Dapr installed successfully"
fi

# Wait for Dapr to be ready
echo "Waiting for Dapr to be ready..."
kubectl wait --for=condition=ready pod -l app=dapr-operator -n dapr-system --timeout=300s
print_success "Dapr is ready"

echo ""

# Apply Dapr components
echo "Step 6: Applying Dapr components..."
echo "-----------------------------------"

kubectl apply -f k8s/dapr-components/pubsub-redpanda-cloud.yaml
print_success "Redpanda Pub/Sub component applied"

kubectl apply -f k8s/dapr-components/statestore-redis.yaml
print_success "Redis State Store component applied"

kubectl apply -f k8s/dapr-components/secrets.yaml
print_success "Secrets component applied"

# Wait for components to be ready
sleep 5
print_success "All Dapr components applied"

echo ""

# Build and push Docker images
echo "Step 7: Building and pushing Docker images..."
echo "-----------------------------------"

read -p "Do you want to build and push Docker images? (y/n): " BUILD_IMAGES

if [ "$BUILD_IMAGES" = "y" ] || [ "$BUILD_IMAGES" = "Y" ]; then
    print_info "Building Docker images..."

    # Chat API
    echo "Building chat-api..."
    docker build -t $REGISTRY/chat-api:1.0.0 services/chat-api/
    docker push $REGISTRY/chat-api:1.0.0
    print_success "chat-api image built and pushed"

    # Notification Service
    echo "Building notification-service..."
    docker build -t $REGISTRY/notification-service:1.0.0 services/notification-service/
    docker push $REGISTRY/notification-service:1.0.0
    print_success "notification-service image built and pushed"

    # Recurring Task Service
    echo "Building recurring-task-service..."
    docker build -t $REGISTRY/recurring-task-service:1.0.0 services/recurring-task-service/
    docker push $REGISTRY/recurring-task-service:1.0.0
    print_success "recurring-task-service image built and pushed"

    # Audit Log Service
    echo "Building audit-log-service..."
    docker build -t $REGISTRY/audit-log-service:1.0.0 services/audit-log-service/
    docker push $REGISTRY/audit-log-service:1.0.0
    print_success "audit-log-service image built and pushed"
else
    print_info "Skipping Docker image build"
fi

echo ""

# Deploy with Helm
echo "Step 8: Deploying application with Helm..."
echo "-----------------------------------"

helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot \
  --values ./helm/cloud-todo-chatbot/values-cloud.yaml \
  --set global.imageRegistry=$REGISTRY \
  --set chatApi.image.tag=1.0.0 \
  --set notificationService.image.tag=1.0.0 \
  --set recurringTaskService.image.tag=1.0.0 \
  --set auditLogService.image.tag=1.0.0 \
  --wait \
  --timeout 10m

print_success "Application deployed successfully"

echo ""

# Verify deployment
echo "Step 9: Verifying deployment..."
echo "-----------------------------------"

echo "Waiting for pods to be ready..."
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=cloud-todo-chatbot --timeout=300s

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

# Final instructions
echo "=========================================="
echo "Deployment Complete! 🎉"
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
echo "   kubectl logs -l app=chat-api -c chat-api -f"
echo ""
echo "3. Open Dapr dashboard:"
echo "   dapr dashboard -k"
echo ""
echo "4. Check Redpanda Console for messages"
echo ""
print_info "For troubleshooting, see: docs/TROUBLESHOOTING.md"
echo ""

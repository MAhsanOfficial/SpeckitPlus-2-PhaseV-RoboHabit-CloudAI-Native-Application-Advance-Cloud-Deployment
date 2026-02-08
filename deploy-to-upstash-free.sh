#!/bin/bash
# Upstash Kafka + Redis Free Deployment Script
# 100% Free - No Credit Card Required

set -e

echo "=========================================="
echo "Upstash (Free) Deployment Script"
echo "100% Free - No Credit Card Required"
echo "=========================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}ℹ $1${NC}"
}

echo "Step 1: Upstash Account Setup"
echo "-----------------------------------"
print_info "Please complete these steps first:"
echo ""
echo "1. Go to: https://upstash.com/"
echo "2. Sign up (free, no credit card required)"
echo "3. Create Kafka cluster (free tier)"
echo "4. Create Redis database (free tier)"
echo ""
read -p "Press Enter when you have completed Upstash setup..."
echo ""

# Get Upstash configuration
echo "Step 2: Configuration"
echo "-----------------------------------"

read -p "Enter your Upstash Kafka endpoint (e.g., xxx.upstash.io:9092): " UPSTASH_KAFKA_ENDPOINT
read -p "Enter your Upstash Kafka username: " UPSTASH_KAFKA_USERNAME
read -sp "Enter your Upstash Kafka password: " UPSTASH_KAFKA_PASSWORD
echo ""
read -p "Enter your Upstash Redis endpoint (e.g., redis-xxx.upstash.io:6379): " UPSTASH_REDIS_ENDPOINT
read -sp "Enter your Upstash Redis password: " UPSTASH_REDIS_PASSWORD
echo ""
read -p "Enter your PostgreSQL database URL (Neon free tier): " DATABASE_URL
read -sp "Enter your Anthropic API key: " ANTHROPIC_API_KEY
echo ""
read -sp "Enter your JWT secret key (min 32 chars): " JWT_SECRET_KEY
echo ""
read -p "Enter your GitHub username (for container registry): " GITHUB_USERNAME
REGISTRY="ghcr.io/$GITHUB_USERNAME"

echo ""
print_info "Configuration collected successfully"
echo ""

# Create Kubernetes secrets
echo "Step 3: Creating Kubernetes secrets..."
echo "-----------------------------------"

kubectl create secret generic upstash-credentials \
  --from-literal=username="$UPSTASH_KAFKA_USERNAME" \
  --from-literal=password="$UPSTASH_KAFKA_PASSWORD" \
  --from-literal=redis-password="$UPSTASH_REDIS_PASSWORD" \
  --dry-run=client -o yaml | kubectl apply -f -
print_success "Upstash credentials secret created"

kubectl create secret generic db-credentials \
  --from-literal=database-url="$DATABASE_URL" \
  --dry-run=client -o yaml | kubectl apply -f -
print_success "Database credentials secret created"

kubectl create secret generic api-keys \
  --from-literal=anthropic-api-key="$ANTHROPIC_API_KEY" \
  --from-literal=jwt-secret-key="$JWT_SECRET_KEY" \
  --dry-run=client -o yaml | kubectl apply -f -
print_success "API keys secret created"

echo ""

# Update Dapr components
echo "Step 4: Updating Dapr components..."
echo "-----------------------------------"

# Update Kafka component
cat > /tmp/pubsub-upstash-kafka.yaml <<EOF
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: upstash-kafka-pubsub
  namespace: default
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  - name: brokers
    value: "$UPSTASH_KAFKA_ENDPOINT"
  - name: authType
    value: "sasl_scram_sha256"
  - name: saslUsername
    secretKeyRef:
      name: upstash-credentials
      key: username
  - name: saslPassword
    secretKeyRef:
      name: upstash-credentials
      key: password
  - name: enableTLS
    value: "true"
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

cp /tmp/pubsub-upstash-kafka.yaml k8s/dapr-components/
print_success "Kafka Pub/Sub component updated"

# Update Redis component
cat > /tmp/statestore-upstash-redis.yaml <<EOF
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: default
spec:
  type: state.redis
  version: v1
  metadata:
  - name: redisHost
    value: "$UPSTASH_REDIS_ENDPOINT"
  - name: redisPassword
    secretKeyRef:
      name: upstash-credentials
      key: redis-password
  - name: enableTLS
    value: "true"
  - name: maxRetries
    value: "3"
  - name: poolSize
    value: "20"
scopes:
  - chat-api
  - notification-service
  - recurring-task-service
  - audit-log-service
EOF

cp /tmp/statestore-upstash-redis.yaml k8s/dapr-components/
print_success "Redis State Store component updated"

echo ""

# Install Dapr
echo "Step 5: Installing Dapr on Kubernetes..."
echo "-----------------------------------"

if dapr status -k &> /dev/null; then
    print_info "Dapr already installed"
else
    dapr init -k --enable-ha=true
    print_success "Dapr installed successfully"
fi

kubectl wait --for=condition=ready pod -l app=dapr-operator -n dapr-system --timeout=300s
print_success "Dapr is ready"

echo ""

# Apply Dapr components
echo "Step 6: Applying Dapr components..."
echo "-----------------------------------"

kubectl apply -f k8s/dapr-components/pubsub-upstash-kafka.yaml
print_success "Upstash Kafka Pub/Sub component applied"

kubectl apply -f k8s/dapr-components/statestore-upstash-redis.yaml
print_success "Upstash Redis State Store component applied"

kubectl apply -f k8s/dapr-components/secrets.yaml
print_success "Secrets component applied"

sleep 5
print_success "All Dapr components applied"

echo ""

# Build and push images
echo "Step 7: Building and pushing Docker images..."
echo "-----------------------------------"

read -p "Do you want to build and push Docker images? (y/n): " BUILD_IMAGES

if [ "$BUILD_IMAGES" = "y" ] || [ "$BUILD_IMAGES" = "Y" ]; then
    print_info "Building Docker images..."

    docker build -t $REGISTRY/chat-api:1.0.0 services/chat-api/
    docker push $REGISTRY/chat-api:1.0.0
    print_success "chat-api image built and pushed"

    docker build -t $REGISTRY/notification-service:1.0.0 services/notification-service/
    docker push $REGISTRY/notification-service:1.0.0
    print_success "notification-service image built and pushed"

    docker build -t $REGISTRY/recurring-task-service:1.0.0 services/recurring-task-service/
    docker push $REGISTRY/recurring-task-service:1.0.0
    print_success "recurring-task-service image built and pushed"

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

kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=cloud-todo-chatbot --timeout=300s

echo ""
echo "Pod Status:"
kubectl get pods -l app.kubernetes.io/name=cloud-todo-chatbot

echo ""
echo "Service Status:"
kubectl get services -l app.kubernetes.io/name=cloud-todo-chatbot

echo ""

# Final instructions
echo "=========================================="
echo "Deployment Complete! 🎉"
echo "=========================================="
echo ""
print_success "All services deployed successfully with Upstash (FREE)"
echo ""
echo "Upstash Free Tier Limits:"
echo "  - Kafka: 10,000 messages/day"
echo "  - Redis: 10,000 commands/day"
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
echo "4. Check Upstash Console for messages"
echo ""
print_info "This deployment is 100% FREE! No credit card required."
echo ""

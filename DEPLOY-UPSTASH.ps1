# ============================================
# Upstash Free Tier Deployment Script
# 100% FREE - No Credit Card Required
# ============================================

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "☁️  Upstash Free Tier Deployment" -ForegroundColor Cyan
Write-Host "100% FREE - No Credit Card Required" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Function to print colored messages
function Print-Success { param($msg) Write-Host "✓ $msg" -ForegroundColor Green }
function Print-Error { param($msg) Write-Host "✗ $msg" -ForegroundColor Red }
function Print-Info { param($msg) Write-Host "ℹ $msg" -ForegroundColor Yellow }
function Print-Step { param($msg) Write-Host "▶ $msg" -ForegroundColor Blue }

# Step 1: Check Docker
Print-Step "Step 1: Checking Docker..."
try {
    docker ps | Out-Null
    Print-Success "Docker is running"
} catch {
    Print-Error "Docker is not running!"
    Print-Info "Please start Docker Desktop first, then run this script again."
    Write-Host ""
    Write-Host "To start Docker Desktop:" -ForegroundColor Yellow
    Write-Host "1. Press Windows key" -ForegroundColor Yellow
    Write-Host "2. Type 'Docker Desktop'" -ForegroundColor Yellow
    Write-Host "3. Open Docker Desktop" -ForegroundColor Yellow
    Write-Host "4. Wait 2-3 minutes until it's running" -ForegroundColor Yellow
    Write-Host "5. Run this script again" -ForegroundColor Yellow
    exit 1
}
Write-Host ""

# Step 2: Check/Start Minikube
Print-Step "Step 2: Setting up Kubernetes (Minikube)..."
$minikubeStatus = minikube status 2>&1
if ($minikubeStatus -match "Running") {
    Print-Info "Minikube already running"
} else {
    Print-Info "Starting Minikube (this will take 2-3 minutes)..."
    minikube start --cpus=4 --memory=8192 --driver=docker
    Print-Success "Minikube started"
}
Write-Host ""

# Step 3: Install Dapr CLI (if not installed)
Print-Step "Step 3: Installing Dapr CLI..."
if (Get-Command dapr -ErrorAction SilentlyContinue) {
    Print-Info "Dapr CLI already installed"
} else {
    Print-Info "Installing Dapr CLI..."
    powershell -Command "iwr -useb https://raw.githubusercontent.com/dapr/cli/master/install/install.ps1 | iex"
    Print-Success "Dapr CLI installed"
    # Refresh PATH
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
}
Write-Host ""

# Step 4: Initialize Dapr on Kubernetes
Print-Step "Step 4: Initializing Dapr on Kubernetes..."
$daprStatus = dapr status -k 2>&1
if ($daprStatus -match "dapr-operator") {
    Print-Info "Dapr already initialized"
} else {
    Print-Info "Initializing Dapr (this will take 2-3 minutes)..."
    dapr init -k
    Print-Success "Dapr initialized"
}

# Wait for Dapr to be ready
Print-Info "Waiting for Dapr to be ready..."
kubectl wait --for=condition=ready pod -l app=dapr-operator -n dapr-system --timeout=300s
Print-Success "Dapr is ready"
Write-Host ""

# Step 5: Upstash Account Setup
Print-Step "Step 5: Upstash Account Setup"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Please complete these steps first:" -ForegroundColor Yellow
Write-Host ""
Write-Host "1. Go to: https://upstash.com/" -ForegroundColor White
Write-Host "2. Sign up (free, no credit card required)" -ForegroundColor White
Write-Host "3. Create Kafka cluster (free tier)" -ForegroundColor White
Write-Host "4. Create Redis database (free tier)" -ForegroundColor White
Write-Host ""
Write-Host "Press Enter when you have completed Upstash setup..." -ForegroundColor Yellow
$null = Read-Host
Write-Host ""

# Step 6: Get Upstash Configuration
Print-Step "Step 6: Upstash Configuration"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Kafka Configuration:" -ForegroundColor Yellow
$UPSTASH_KAFKA_ENDPOINT = Read-Host "Enter Upstash Kafka endpoint (e.g., xxx.upstash.io:9092)"
$UPSTASH_KAFKA_USERNAME = Read-Host "Enter Upstash Kafka username"
$UPSTASH_KAFKA_PASSWORD_SECURE = Read-Host "Enter Upstash Kafka password" -AsSecureString
$UPSTASH_KAFKA_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($UPSTASH_KAFKA_PASSWORD_SECURE))

Write-Host ""
Write-Host "Redis Configuration:" -ForegroundColor Yellow
$UPSTASH_REDIS_ENDPOINT = Read-Host "Enter Upstash Redis endpoint (e.g., redis-xxx.upstash.io:6379)"
$UPSTASH_REDIS_PASSWORD_SECURE = Read-Host "Enter Upstash Redis password" -AsSecureString
$UPSTASH_REDIS_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($UPSTASH_REDIS_PASSWORD_SECURE))

Write-Host ""

# Step 7: Get Other Credentials
Print-Step "Step 7: Other Configuration"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

$DATABASE_URL = Read-Host "Enter PostgreSQL Database URL (Neon free tier: postgresql://user:pass@host.neon.tech:5432/db)"
$ANTHROPIC_API_KEY_SECURE = Read-Host "Enter Anthropic API Key" -AsSecureString
$ANTHROPIC_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($ANTHROPIC_API_KEY_SECURE))
$JWT_SECRET_KEY_SECURE = Read-Host "Enter JWT Secret Key (min 32 chars)" -AsSecureString
$JWT_SECRET_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($JWT_SECRET_KEY_SECURE))

Write-Host ""

# Step 8: Create Kubernetes Secrets
Print-Step "Step 8: Creating Kubernetes secrets..."

# Upstash credentials
kubectl create secret generic upstash-credentials `
  --from-literal=kafka-username="$UPSTASH_KAFKA_USERNAME" `
  --from-literal=kafka-password="$UPSTASH_KAFKA_PASSWORD" `
  --from-literal=redis-password="$UPSTASH_REDIS_PASSWORD" `
  --dry-run=client -o yaml | kubectl apply -f -
Print-Success "Upstash credentials created"

# Database credentials
kubectl create secret generic db-credentials `
  --from-literal=database-url="$DATABASE_URL" `
  --dry-run=client -o yaml | kubectl apply -f -
Print-Success "Database credentials created"

# API keys
kubectl create secret generic api-keys `
  --from-literal=anthropic-api-key="$ANTHROPIC_API_KEY" `
  --from-literal=jwt-secret-key="$JWT_SECRET_KEY" `
  --dry-run=client -o yaml | kubectl apply -f -
Print-Success "API keys created"

Write-Host ""

# Step 9: Configure Dapr Components
Print-Step "Step 9: Configuring Dapr components..."

# Kafka Pub/Sub Component
$kafkaComponent = @"
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: pubsub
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
      key: kafka-username
  - name: saslPassword
    secretKeyRef:
      name: upstash-credentials
      key: kafka-password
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
"@

$kafkaComponent | Out-File -FilePath "k8s/dapr-components/pubsub-upstash-kafka.yaml" -Encoding UTF8
Print-Success "Kafka Pub/Sub component configured"

# Redis State Store Component
$redisComponent = @"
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
"@

$redisComponent | Out-File -FilePath "k8s/dapr-components/statestore-upstash-redis.yaml" -Encoding UTF8
Print-Success "Redis State Store component configured"

# Apply Dapr components
kubectl apply -f k8s/dapr-components/pubsub-upstash-kafka.yaml
kubectl apply -f k8s/dapr-components/statestore-upstash-redis.yaml
kubectl apply -f k8s/dapr-components/secrets.yaml
Print-Success "All Dapr components applied"

Write-Host ""

# Step 10: Build Docker Images
Print-Step "Step 10: Building Docker images..."
Print-Info "Using Minikube's Docker daemon..."

# Set Minikube Docker environment
& minikube -p minikube docker-env --shell powershell | Invoke-Expression

# Build all services
Print-Info "Building chat-api..."
docker build -t chat-api:latest services/chat-api/
Print-Success "chat-api built"

Print-Info "Building notification-service..."
docker build -t notification-service:latest services/notification-service/
Print-Success "notification-service built"

Print-Info "Building recurring-task-service..."
docker build -t recurring-task-service:latest services/recurring-task-service/
Print-Success "recurring-task-service built"

Print-Info "Building audit-log-service..."
docker build -t audit-log-service:latest services/audit-log-service/
Print-Success "audit-log-service built"

Write-Host ""

# Step 11: Deploy with Helm
Print-Step "Step 11: Deploying application..."

helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot `
  --set global.imageRegistry="" `
  --set chatApi.image.repository=chat-api `
  --set chatApi.image.tag=latest `
  --set chatApi.image.pullPolicy=Never `
  --set notificationService.image.repository=notification-service `
  --set notificationService.image.tag=latest `
  --set notificationService.image.pullPolicy=Never `
  --set recurringTaskService.image.repository=recurring-task-service `
  --set recurringTaskService.image.tag=latest `
  --set recurringTaskService.image.pullPolicy=Never `
  --set auditLogService.image.repository=audit-log-service `
  --set auditLogService.image.tag=latest `
  --set auditLogService.image.pullPolicy=Never `
  --wait `
  --timeout 10m

Print-Success "Application deployed"
Write-Host ""

# Step 12: Verify Deployment
Print-Step "Step 12: Verifying deployment..."

Print-Info "Waiting for pods to be ready..."
Start-Sleep -Seconds 10

Write-Host ""
Write-Host "Pod Status:" -ForegroundColor Cyan
kubectl get pods

Write-Host ""
Write-Host "Service Status:" -ForegroundColor Cyan
kubectl get services

Write-Host ""
Write-Host "Dapr Components:" -ForegroundColor Cyan
kubectl get components

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "🎉 Upstash Deployment Complete!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Print-Success "All services deployed successfully with Upstash (FREE)"
Write-Host ""
Write-Host "Upstash Free Tier Limits:" -ForegroundColor Yellow
Write-Host "  - Kafka: 10,000 messages/day" -ForegroundColor White
Write-Host "  - Redis: 10,000 commands/day" -ForegroundColor White
Write-Host "  - Storage: 256 MB" -ForegroundColor White
Write-Host "  - Retention: 7 days" -ForegroundColor White
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Test health endpoint:" -ForegroundColor White
Write-Host "   kubectl port-forward svc/chat-api 8000:8000" -ForegroundColor Gray
Write-Host "   curl http://localhost:8000/health/live" -ForegroundColor Gray
Write-Host ""
Write-Host "2. View logs:" -ForegroundColor White
Write-Host "   kubectl logs -l app=chat-api -c chat-api -f" -ForegroundColor Gray
Write-Host ""
Write-Host "3. Open Dapr dashboard:" -ForegroundColor White
Write-Host "   dapr dashboard -k" -ForegroundColor Gray
Write-Host ""
Write-Host "4. Check Upstash Console for messages" -ForegroundColor White
Write-Host "   https://console.upstash.com" -ForegroundColor Gray
Write-Host ""
Print-Info "This deployment is 100% FREE! No credit card required."
Write-Host ""

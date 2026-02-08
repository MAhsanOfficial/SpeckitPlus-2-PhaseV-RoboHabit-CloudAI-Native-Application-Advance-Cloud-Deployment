# ============================================
# Phase V Complete Deployment Script
# ============================================
# Ye script sab kuch automatically setup kar degi
# Bas Redpanda credentials chahiye honge

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "🚀 Phase V - Redpanda Cloud Deployment" -ForegroundColor Cyan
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

# Step 5: Get Redpanda Credentials
Print-Step "Step 5: Redpanda Cloud Configuration"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Redpanda Cloud se ye 3 cheezain chahiye:" -ForegroundColor Yellow
Write-Host ""
Write-Host "1. Go to: https://redpanda.com/try-redpanda" -ForegroundColor White
Write-Host "2. Sign up and create a cluster" -ForegroundColor White
Write-Host "3. Go to 'Connect' tab and copy:" -ForegroundColor White
Write-Host "   - Bootstrap Server (e.g., seed-xxx.cloud.redpanda.com:9092)" -ForegroundColor White
Write-Host "   - Username" -ForegroundColor White
Write-Host "   - Password" -ForegroundColor White
Write-Host ""

$REDPANDA_BROKER = Read-Host "Enter Redpanda Bootstrap Server"
$REDPANDA_USERNAME = Read-Host "Enter Redpanda Username"
$REDPANDA_PASSWORD = Read-Host "Enter Redpanda Password" -AsSecureString
$REDPANDA_PASSWORD_PLAIN = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($REDPANDA_PASSWORD))

Write-Host ""

# Step 6: Get other credentials
Print-Step "Step 6: Other Configuration"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

$DATABASE_URL = Read-Host "Enter PostgreSQL Database URL (e.g., postgresql://user:pass@host.neon.tech:5432/db)"
$ANTHROPIC_API_KEY_SECURE = Read-Host "Enter Anthropic API Key" -AsSecureString
$ANTHROPIC_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($ANTHROPIC_API_KEY_SECURE))
$JWT_SECRET_KEY_SECURE = Read-Host "Enter JWT Secret Key (min 32 chars)" -AsSecureString
$JWT_SECRET_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($JWT_SECRET_KEY_SECURE))

Write-Host ""

# Step 7: Create Kubernetes secrets
Print-Step "Step 7: Creating Kubernetes secrets..."

# Redpanda credentials
kubectl create secret generic redpanda-credentials `
  --from-literal=username="$REDPANDA_USERNAME" `
  --from-literal=password="$REDPANDA_PASSWORD_PLAIN" `
  --dry-run=client -o yaml | kubectl apply -f -
Print-Success "Redpanda credentials created"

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

# Step 8: Update Dapr component with Redpanda broker
Print-Step "Step 8: Configuring Dapr components..."

$daprComponent = @"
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
"@

$daprComponent | Out-File -FilePath "k8s/dapr-components/pubsub-redpanda-cloud.yaml" -Encoding UTF8
Print-Success "Dapr Pub/Sub component configured"

# Apply Dapr components
kubectl apply -f k8s/dapr-components/pubsub-redpanda-cloud.yaml
kubectl apply -f k8s/dapr-components/statestore-redis.yaml
kubectl apply -f k8s/dapr-components/secrets.yaml
Print-Success "All Dapr components applied"

Write-Host ""

# Step 9: Build Docker images
Print-Step "Step 9: Building Docker images..."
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

# Step 10: Deploy with Helm
Print-Step "Step 10: Deploying application..."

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

# Step 11: Verify deployment
Print-Step "Step 11: Verifying deployment..."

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
Write-Host "🎉 Phase V Deployment Complete!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Print-Success "All services deployed successfully"
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Test health endpoint:" -ForegroundColor White
Write-Host "   kubectl port-forward svc/chat-api 8000:8000" -ForegroundColor Gray
Write-Host "   curl http://localhost:8000/health/live" -ForegroundColor Gray
Write-Host ""
Write-Host "2. View logs:" -ForegroundColor White
Write-Host "   kubectl logs -l app=chat-api -f" -ForegroundColor Gray
Write-Host ""
Write-Host "3. Open Dapr dashboard:" -ForegroundColor White
Write-Host "   dapr dashboard -k" -ForegroundColor Gray
Write-Host ""
Write-Host "4. Check Redpanda Console for messages" -ForegroundColor White
Write-Host ""

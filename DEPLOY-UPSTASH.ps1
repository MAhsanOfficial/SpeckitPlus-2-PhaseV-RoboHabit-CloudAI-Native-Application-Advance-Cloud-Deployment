# ========================================
# Upstash Deployment Script (Interactive)
# 100% FREE - No Credit Card Required
# ========================================

$ErrorActionPreference = "Stop"

# Colors
function Write-Success { Write-Host "✓ $args" -ForegroundColor Green }
function Write-Error { Write-Host "✗ $args" -ForegroundColor Red }
function Write-Info { Write-Host "ℹ $args" -ForegroundColor Yellow }
function Write-Step { Write-Host "`n=== $args ===" -ForegroundColor Cyan }

Write-Host @"
========================================
Upstash Deployment Script
100% FREE - No Credit Card Required
========================================

"@ -ForegroundColor Cyan

# Step 1: Prerequisites Check
Write-Step "Step 1: Checking Prerequisites"

# Check Docker
try {
    docker --version | Out-Null
    Write-Success "Docker is installed"
} catch {
    Write-Error "Docker is not installed or not running"
    Write-Info "Please install Docker Desktop and start it"
    exit 1
}

# Check Minikube
try {
    $minikubeStatus = minikube status 2>&1
    if ($minikubeStatus -match "Running") {
        Write-Success "Minikube is running"
    } else {
        Write-Info "Minikube is not running. Starting..."
        minikube start --cpus=2 --memory=3072 --driver=docker
        Write-Success "Minikube started"
    }
} catch {
    Write-Error "Minikube is not installed"
    exit 1
}

# Check Dapr
try {
    C:\dapr\dapr.exe version | Out-Null
    Write-Success "Dapr CLI is installed"
    
    # Check if Dapr is initialized in Kubernetes
    $daprPods = kubectl get pods -n dapr-system 2>&1
    if ($daprPods -match "dapr-") {
        Write-Success "Dapr is initialized in Kubernetes"
    } else {
        Write-Info "Initializing Dapr in Kubernetes..."
        C:\dapr\dapr.exe init -k
        Start-Sleep -Seconds 30
        Write-Success "Dapr initialized"
    }
} catch {
    Write-Error "Dapr is not installed"
    Write-Info "Installing Dapr..."
    powershell -Command "iwr -useb https://raw.githubusercontent.com/dapr/cli/master/install/install.ps1 | iex"
    C:\dapr\dapr.exe init -k
    Start-Sleep -Seconds 30
    Write-Success "Dapr installed and initialized"
}

# Step 2: Upstash Account Setup
Write-Step "Step 2: Upstash Account Setup"

Write-Host @"

Please complete these steps:

1. Go to: https://upstash.com/
2. Sign up (FREE, no credit card required)
3. Create Kafka cluster:
   - Click "Kafka" → "Create Cluster"
   - Name: todo-chatbot-kafka
   - Region: Choose nearest
   - Type: FREE
   - Click "Create"
   
4. Create Redis database:
   - Click "Redis" → "Create Database"
   - Name: todo-chatbot-redis
   - Region: Same as Kafka
   - Type: FREE
   - Click "Create"

5. Create Kafka Topics (in Kafka cluster):
   - Go to "Topics" tab
   - Create these topics:
     * task-events
     * reminder-events
     * recurring-task-events

"@ -ForegroundColor Yellow

Read-Host "`nPress Enter when you have completed Upstash setup"

# Step 3: Collect Configuration
Write-Step "Step 3: Configuration"

Write-Host "`nPlease provide the following information:" -ForegroundColor Yellow

$UPSTASH_KAFKA_ENDPOINT = Read-Host "Enter Upstash Kafka endpoint (e.g., xxx.upstash.io:9092)"
$UPSTASH_KAFKA_USERNAME = Read-Host "Enter Upstash Kafka username"
$UPSTASH_KAFKA_PASSWORD = Read-Host "Enter Upstash Kafka password" -AsSecureString
$UPSTASH_KAFKA_PASSWORD_TEXT = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($UPSTASH_KAFKA_PASSWORD))

$UPSTASH_REDIS_ENDPOINT = Read-Host "Enter Upstash Redis endpoint (e.g., redis-xxx.upstash.io:6379)"
$UPSTASH_REDIS_PASSWORD = Read-Host "Enter Upstash Redis password" -AsSecureString
$UPSTASH_REDIS_PASSWORD_TEXT = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($UPSTASH_REDIS_PASSWORD))

Write-Host "`nOptional: Database and API Keys (press Enter to skip for now)" -ForegroundColor Yellow
$DATABASE_URL = Read-Host "Enter PostgreSQL database URL (or press Enter to skip)"
if ([string]::IsNullOrWhiteSpace($DATABASE_URL)) {
    $DATABASE_URL = "postgresql://user:pass@localhost:5432/db"
    Write-Info "Using placeholder database URL"
}

$ANTHROPIC_API_KEY = Read-Host "Enter Anthropic API key (or press Enter to skip)"
if ([string]::IsNullOrWhiteSpace($ANTHROPIC_API_KEY)) {
    $ANTHROPIC_API_KEY = "sk-ant-placeholder"
    Write-Info "Using placeholder API key"
}

$JWT_SECRET = Read-Host "Enter JWT secret key (min 32 chars, or press Enter to generate)"
if ([string]::IsNullOrWhiteSpace($JWT_SECRET)) {
    $JWT_SECRET = -join ((65..90) + (97..122) + (48..57) | Get-Random -Count 32 | ForEach-Object {[char]$_})
    Write-Info "Generated JWT secret: $JWT_SECRET"
}

Write-Success "Configuration collected"

# Step 4: Create Kubernetes Secrets
Write-Step "Step 4: Creating Kubernetes Secrets"

# Delete existing secrets if they exist
kubectl delete secret upstash-credentials --ignore-not-found=true 2>&1 | Out-Null
kubectl delete secret db-credentials --ignore-not-found=true 2>&1 | Out-Null
kubectl delete secret api-keys --ignore-not-found=true 2>&1 | Out-Null

# Create secrets
kubectl create secret generic upstash-credentials `
    --from-literal=username="$UPSTASH_KAFKA_USERNAME" `
    --from-literal=password="$UPSTASH_KAFKA_PASSWORD_TEXT" `
    --from-literal=redis-password="$UPSTASH_REDIS_PASSWORD_TEXT"
Write-Success "Upstash credentials secret created"

kubectl create secret generic db-credentials `
    --from-literal=database-url="$DATABASE_URL"
Write-Success "Database credentials secret created"

kubectl create secret generic api-keys `
    --from-literal=anthropic-api-key="$ANTHROPIC_API_KEY" `
    --from-literal=jwt-secret-key="$JWT_SECRET"
Write-Success "API keys secret created"

# Step 5: Update Dapr Components
Write-Step "Step 5: Updating Dapr Components"

# Update Kafka component
$kafkaComponent = @"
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
"@

$kafkaComponent | Out-File -FilePath "k8s/dapr-components/pubsub-upstash-kafka.yaml" -Encoding UTF8
Write-Success "Kafka Pub/Sub component updated"

# Update Redis component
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
Write-Success "Redis State Store component updated"

# Step 6: Apply Dapr Components
Write-Step "Step 6: Applying Dapr Components"

kubectl apply -f k8s/dapr-components/pubsub-upstash-kafka.yaml
Write-Success "Upstash Kafka Pub/Sub component applied"

kubectl apply -f k8s/dapr-components/statestore-upstash-redis.yaml
Write-Success "Upstash Redis State Store component applied"

if (Test-Path "k8s/dapr-components/secrets.yaml") {
    kubectl apply -f k8s/dapr-components/secrets.yaml
    Write-Success "Secrets component applied"
}

Start-Sleep -Seconds 5

# Verify components
$components = kubectl get components 2>&1
if ($components -match "upstash-kafka-pubsub" -and $components -match "statestore") {
    Write-Success "All Dapr components applied successfully"
} else {
    Write-Error "Some Dapr components failed to apply"
}

# Step 7: Build Docker Images
Write-Step "Step 7: Building Docker Images"

Write-Host "`nDo you want to build Docker images? (y/n)" -ForegroundColor Yellow
$buildImages = Read-Host

if ($buildImages -eq "y" -or $buildImages -eq "Y") {
    # Use Minikube's Docker daemon
    Write-Info "Configuring Docker to use Minikube's daemon..."
    & minikube -p minikube docker-env --shell powershell | Invoke-Expression
    
    Write-Info "Building chat-api..."
    docker build -t chat-api:latest services/chat-api/
    Write-Success "chat-api image built"
    
    Write-Info "Building notification-service..."
    docker build -t notification-service:latest services/notification-service/
    Write-Success "notification-service image built"
    
    Write-Info "Building recurring-task-service..."
    docker build -t recurring-task-service:latest services/recurring-task-service/
    Write-Success "recurring-task-service image built"
    
    Write-Info "Building audit-log-service..."
    docker build -t audit-log-service:latest services/audit-log-service/
    Write-Success "audit-log-service image built"
} else {
    Write-Info "Skipping Docker image build"
}

# Step 8: Deploy with Helm
Write-Step "Step 8: Deploying with Helm"

Write-Host "`nDo you want to deploy the application now? (y/n)" -ForegroundColor Yellow
$deploy = Read-Host

if ($deploy -eq "y" -or $deploy -eq "Y") {
    helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot `
        --values ./helm/cloud-todo-chatbot/values-cloud.yaml `
        --set chatApi.image.tag=latest `
        --set notificationService.image.tag=latest `
        --set recurringTaskService.image.tag=latest `
        --set auditLogService.image.tag=latest `
        --wait `
        --timeout 10m
    
    Write-Success "Application deployed successfully"
    
    # Step 9: Verify Deployment
    Write-Step "Step 9: Verifying Deployment"
    
    Start-Sleep -Seconds 10
    
    Write-Host "`nPod Status:" -ForegroundColor Cyan
    kubectl get pods
    
    Write-Host "`nService Status:" -ForegroundColor Cyan
    kubectl get services
    
    Write-Host "`nDapr Components:" -ForegroundColor Cyan
    kubectl get components
    
} else {
    Write-Info "Skipping deployment"
}

# Final Instructions
Write-Step "Deployment Complete!"

Write-Host @"

========================================
✓ Deployment Complete! 🎉
========================================

Next Steps:

1. Test Health Endpoint:
   kubectl port-forward svc/chat-api 8000:8000
   curl http://localhost:8000/health/live

2. View Logs:
   kubectl logs -l app=chat-api -c chat-api -f

3. Open Dapr Dashboard:
   C:\dapr\dapr.exe dashboard -k
   (Opens at http://localhost:8080)

4. Check Upstash Console:
   - Go to https://console.upstash.com/
   - Check Kafka messages
   - Check Redis keys

5. Verify All Pods Running:
   kubectl get pods

Upstash Free Tier Limits:
  - Kafka: 10,000 messages/day
  - Redis: 10,000 commands/day

This deployment is 100% FREE! 🆓

"@ -ForegroundColor Green

Write-Host "Press Enter to exit..." -ForegroundColor Yellow
Read-Host

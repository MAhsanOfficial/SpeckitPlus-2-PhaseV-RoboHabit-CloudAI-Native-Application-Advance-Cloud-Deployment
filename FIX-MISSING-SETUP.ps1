# ============================================
# Fix Missing Upstash Setup
# ============================================

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "🔧 Fix Missing Upstash Setup" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Function to print colored messages
function Print-Success { param($msg) Write-Host "✓ $msg" -ForegroundColor Green }
function Print-Error { param($msg) Write-Host "✗ $msg" -ForegroundColor Red }
function Print-Info { param($msg) Write-Host "ℹ $msg" -ForegroundColor Yellow }
function Print-Step { param($msg) Write-Host "▶ $msg" -ForegroundColor Blue }

# ============================================
# PART 1: Upstash Kafka Setup
# ============================================

Print-Step "Part 1: Upstash Kafka Configuration"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

Print-Info "Pehle Upstash Kafka cluster create karo (agar nahi hai):"
Write-Host ""
Write-Host "1. Browser mein jao: https://console.upstash.com" -ForegroundColor White
Write-Host "2. Left sidebar mein 'Kafka' pe click karo" -ForegroundColor White
Write-Host "3. 'Create Cluster' button pe click karo" -ForegroundColor White
Write-Host "4. Name: phase-v-kafka" -ForegroundColor White
Write-Host "5. Region: Apne paas wala (e.g., us-east-1)" -ForegroundColor White
Write-Host "6. Type: Free (automatic)" -ForegroundColor White
Write-Host "7. Create button pe click karo" -ForegroundColor White
Write-Host "8. Wait karo (1-2 minutes)" -ForegroundColor White
Write-Host ""
Write-Host "Jab ready ho jaye, credentials copy karo:" -ForegroundColor Yellow
Write-Host "- Cluster pe click karo" -ForegroundColor White
Write-Host "- 'Details' tab mein jao" -ForegroundColor White
Write-Host "- Bootstrap Endpoint, Username, Password copy karo" -ForegroundColor White
Write-Host ""

$ready = Read-Host "Kafka cluster ready hai aur credentials copy kar liye? (y/n)"
if ($ready -ne "y" -and $ready -ne "Y") {
    Print-Error "Pehle Kafka cluster create karo, phir script dobara run karo"
    exit 1
}

Write-Host ""
Print-Info "Ab credentials enter karo:"
Write-Host ""

$KAFKA_ENDPOINT = Read-Host "Kafka Bootstrap Endpoint (e.g., xxxxx-us1-kafka.upstash.io:9092)"
$KAFKA_USERNAME = Read-Host "Kafka Username"
$KAFKA_PASSWORD_SECURE = Read-Host "Kafka Password" -AsSecureString
$KAFKA_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($KAFKA_PASSWORD_SECURE))

Write-Host ""
Print-Success "Kafka credentials received"
Write-Host ""

# Get Redis password
Print-Info "Redis password bhi chahiye (jo pehle se hai)"
$REDIS_PASSWORD_SECURE = Read-Host "Redis Password" -AsSecureString
$REDIS_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($REDIS_PASSWORD_SECURE))

Write-Host ""

# ============================================
# PART 2: Update Kubernetes Secret
# ============================================

Print-Step "Part 2: Updating Kubernetes Secret"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Delete old secret
Print-Info "Deleting old secret..."
kubectl delete secret upstash-credentials 2>&1 | Out-Null

# Create new secret with all credentials
Print-Info "Creating new secret with Kafka credentials..."
kubectl create secret generic upstash-credentials `
  --from-literal=redis-password="$REDIS_PASSWORD" `
  --from-literal=kafka-username="$KAFKA_USERNAME" `
  --from-literal=kafka-password="$KAFKA_PASSWORD"

if ($LASTEXITCODE -eq 0) {
    Print-Success "Secret updated successfully"
} else {
    Print-Error "Failed to update secret"
    exit 1
}

Write-Host ""

# ============================================
# PART 3: Update Kafka Component
# ============================================

Print-Step "Part 3: Configuring Kafka Component"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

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
    value: "$KAFKA_ENDPOINT"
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

Print-Info "Writing Kafka component file..."
$kafkaComponent | Out-File -FilePath "k8s/dapr-components/pubsub-upstash-kafka.yaml" -Encoding UTF8
Print-Success "Kafka component file updated"

Print-Info "Applying Kafka component..."
kubectl apply -f k8s/dapr-components/pubsub-upstash-kafka.yaml

if ($LASTEXITCODE -eq 0) {
    Print-Success "Kafka component applied successfully"
} else {
    Print-Error "Failed to apply Kafka component"
    exit 1
}

Write-Host ""

# ============================================
# PART 4: Check Other Secrets
# ============================================

Print-Step "Part 4: Checking Other Required Secrets"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Check database credentials
$dbSecret = kubectl get secret db-credentials 2>&1
if ($LASTEXITCODE -ne 0) {
    Print-Info "Database credentials not found"
    $DATABASE_URL = Read-Host "Enter PostgreSQL Database URL (e.g., postgresql://user:pass@host.neon.tech:5432/db)"
    kubectl create secret generic db-credentials `
      --from-literal=database-url="$DATABASE_URL"
    Print-Success "Database credentials created"
} else {
    Print-Success "Database credentials already exist"
}

# Check API keys
$apiSecret = kubectl get secret api-keys 2>&1
if ($LASTEXITCODE -ne 0) {
    Print-Info "API keys not found"
    $ANTHROPIC_API_KEY_SECURE = Read-Host "Enter Anthropic API Key (sk-ant-...)" -AsSecureString
    $ANTHROPIC_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($ANTHROPIC_API_KEY_SECURE))
    $JWT_SECRET_KEY_SECURE = Read-Host "Enter JWT Secret Key (min 32 chars)" -AsSecureString
    $JWT_SECRET_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($JWT_SECRET_KEY_SECURE))
    
    kubectl create secret generic api-keys `
      --from-literal=anthropic-api-key="$ANTHROPIC_API_KEY" `
      --from-literal=jwt-secret-key="$JWT_SECRET_KEY"
    Print-Success "API keys created"
} else {
    Print-Success "API keys already exist"
}

Write-Host ""

# ============================================
# PART 5: Build Docker Images
# ============================================

Print-Step "Part 5: Building Docker Images"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

Print-Info "Setting Minikube Docker environment..."
& minikube -p minikube docker-env --shell powershell | Invoke-Expression

if ($LASTEXITCODE -ne 0) {
    Print-Error "Failed to set Minikube Docker environment"
    Print-Info "Make sure Minikube is running: minikube status"
    exit 1
}

Print-Success "Minikube Docker environment set"
Write-Host ""

# Build chat-api
Print-Info "Building chat-api... (this may take 2-3 minutes)"
docker build -t chat-api:latest services/chat-api/ 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) {
    Print-Success "chat-api built successfully"
} else {
    Print-Error "Failed to build chat-api"
    exit 1
}

# Build notification-service
Print-Info "Building notification-service..."
docker build -t notification-service:latest services/notification-service/ 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) {
    Print-Success "notification-service built successfully"
} else {
    Print-Error "Failed to build notification-service"
    exit 1
}

# Build recurring-task-service
Print-Info "Building recurring-task-service..."
docker build -t recurring-task-service:latest services/recurring-task-service/ 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) {
    Print-Success "recurring-task-service built successfully"
} else {
    Print-Error "Failed to build recurring-task-service"
    exit 1
}

# Build audit-log-service
Print-Info "Building audit-log-service..."
docker build -t audit-log-service:latest services/audit-log-service/ 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) {
    Print-Success "audit-log-service built successfully"
} else {
    Print-Error "Failed to build audit-log-service"
    exit 1
}

Write-Host ""
Print-Success "All Docker images built successfully"
Write-Host ""

# ============================================
# PART 6: Deploy Phase V Services
# ============================================

Print-Step "Part 6: Deploying Phase V Services with Helm"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

Print-Info "Deploying services... (this may take 5-10 minutes)"
Write-Host ""

helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot `
  --values ./helm/cloud-todo-chatbot/values-local-upstash.yaml `
  --set global.imageRegistry="" `
  --set chatApi.image.pullPolicy=Never `
  --set notificationService.image.pullPolicy=Never `
  --set recurringTaskService.image.pullPolicy=Never `
  --set auditLogService.image.pullPolicy=Never `
  --wait `
  --timeout 10m

if ($LASTEXITCODE -eq 0) {
    Print-Success "Phase V services deployed successfully"
} else {
    Print-Error "Failed to deploy services"
    Print-Info "Check logs with: kubectl get pods"
    exit 1
}

Write-Host ""

# ============================================
# PART 7: Verify Deployment
# ============================================

Print-Step "Part 7: Verifying Deployment"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

Print-Info "Waiting for pods to be ready..."
Start-Sleep -Seconds 15

Write-Host ""
Write-Host "Pod Status:" -ForegroundColor Yellow
kubectl get pods

Write-Host ""
Write-Host "Services:" -ForegroundColor Yellow
kubectl get services

Write-Host ""
Write-Host "Dapr Components:" -ForegroundColor Yellow
kubectl get components

Write-Host ""
Write-Host "Secrets:" -ForegroundColor Yellow
kubectl get secrets | Select-String -Pattern "upstash|db-credentials|api-keys"

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "🎉 Setup Complete!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""

# Check if all pods are running
$pods = kubectl get pods -o json | ConvertFrom-Json
$phaseVPods = $pods.items | Where-Object { $_.metadata.name -match "chat-api|notification-service|recurring-task-service|audit-log-service" }

if ($phaseVPods.Count -eq 4) {
    Print-Success "All 4 Phase V services are deployed"
    
    $allReady = $true
    foreach ($pod in $phaseVPods) {
        $ready = $pod.status.containerStatuses | Where-Object { $_.ready -eq $true }
        if ($ready.Count -ne 2) {
            $allReady = $false
            Print-Error "$($pod.metadata.name) is not fully ready"
        }
    }
    
    if ($allReady) {
        Print-Success "All pods are ready (2/2)"
    } else {
        Print-Info "Some pods are still starting up. Wait a few minutes."
    }
} else {
    Print-Info "Found $($phaseVPods.Count) Phase V pods (expected 4)"
}

Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host ""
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
Write-Host "4. Check Upstash Console:" -ForegroundColor White
Write-Host "   https://console.upstash.com" -ForegroundColor Gray
Write-Host ""
Write-Host "5. Run verification:" -ForegroundColor White
Write-Host "   .\VERIFY-CLOUD-DEPLOYMENT.ps1" -ForegroundColor Gray
Write-Host ""
Print-Info "Upstash Free Tier: 10K messages/day, 10K commands/day"
Write-Host ""

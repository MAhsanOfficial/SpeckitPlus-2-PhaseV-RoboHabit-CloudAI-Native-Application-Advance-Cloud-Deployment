# ============================================
# Complete Upstash Setup Script
# (For existing partial setup)
# ============================================

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "🔧 Complete Upstash Setup" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Function to print colored messages
function Print-Success { param($msg) Write-Host "✓ $msg" -ForegroundColor Green }
function Print-Error { param($msg) Write-Host "✗ $msg" -ForegroundColor Red }
function Print-Info { param($msg) Write-Host "ℹ $msg" -ForegroundColor Yellow }
function Print-Step { param($msg) Write-Host "▶ $msg" -ForegroundColor Blue }

# Check existing setup
Print-Step "Checking existing setup..."
Write-Host ""

# Check if secret exists
$secretExists = kubectl get secret upstash-credentials 2>&1
if ($LASTEXITCODE -eq 0) {
    Print-Success "Upstash credentials secret found"
    
    # Check what's in the secret
    $secretData = kubectl get secret upstash-credentials -o jsonpath='{.data}' 2>&1 | ConvertFrom-Json
    
    if ($secretData.'redis-password') {
        Print-Success "Redis password found in secret"
    } else {
        Print-Error "Redis password missing in secret"
    }
    
    if ($secretData.'kafka-username' -and $secretData.'kafka-password') {
        Print-Success "Kafka credentials found in secret"
        $kafkaConfigured = $true
    } else {
        Print-Info "Kafka credentials missing in secret (will add now)"
        $kafkaConfigured = $false
    }
} else {
    Print-Error "Upstash credentials secret not found"
    Print-Info "Will create new secret"
    $kafkaConfigured = $false
}
Write-Host ""

# Check Redis component
$redisComponent = kubectl get component statestore 2>&1
if ($LASTEXITCODE -eq 0) {
    Print-Success "Redis state store component found"
} else {
    Print-Info "Redis state store component not found"
}
Write-Host ""

# Get Upstash Kafka credentials
if (-not $kafkaConfigured) {
    Print-Step "Upstash Kafka Configuration"
    Write-Host "============================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Please provide your Upstash Kafka credentials:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "If you don't have Kafka cluster yet:" -ForegroundColor Yellow
    Write-Host "1. Go to: https://console.upstash.com" -ForegroundColor White
    Write-Host "2. Click on 'Kafka' tab" -ForegroundColor White
    Write-Host "3. Create new cluster (free tier)" -ForegroundColor White
    Write-Host "4. Copy credentials from 'Connect' tab" -ForegroundColor White
    Write-Host ""
    
    $KAFKA_ENDPOINT = Read-Host "Enter Kafka Endpoint (e.g., xxx-xxx.upstash.io:9092)"
    $KAFKA_USERNAME = Read-Host "Enter Kafka Username"
    $KAFKA_PASSWORD_SECURE = Read-Host "Enter Kafka Password" -AsSecureString
    $KAFKA_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($KAFKA_PASSWORD_SECURE))
    
    Write-Host ""
    
    # Get Redis password (if needed)
    Print-Info "Redis password is already in secret, but we need it to recreate the secret"
    $REDIS_PASSWORD_SECURE = Read-Host "Enter Redis Password (same as before)" -AsSecureString
    $REDIS_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($REDIS_PASSWORD_SECURE))
    
    Write-Host ""
    
    # Update secret
    Print-Step "Updating Kubernetes secret..."
    
    # Delete old secret
    kubectl delete secret upstash-credentials 2>&1 | Out-Null
    
    # Create new secret with all credentials
    kubectl create secret generic upstash-credentials `
      --from-literal=redis-password="$REDIS_PASSWORD" `
      --from-literal=kafka-username="$KAFKA_USERNAME" `
      --from-literal=kafka-password="$KAFKA_PASSWORD" `
      --dry-run=client -o yaml | kubectl apply -f -
    
    Print-Success "Secret updated with Kafka credentials"
    Write-Host ""
    
    # Update Kafka component file
    Print-Step "Updating Kafka component configuration..."
    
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
    
    $kafkaComponent | Out-File -FilePath "k8s/dapr-components/pubsub-upstash-kafka.yaml" -Encoding UTF8
    Print-Success "Kafka component file updated"
    
    # Apply component
    kubectl apply -f k8s/dapr-components/pubsub-upstash-kafka.yaml
    Print-Success "Kafka component applied"
    Write-Host ""
}

# Check if other secrets exist
Print-Step "Checking other required secrets..."

$dbSecret = kubectl get secret db-credentials 2>&1
if ($LASTEXITCODE -ne 0) {
    Print-Info "Database credentials not found"
    $DATABASE_URL = Read-Host "Enter PostgreSQL Database URL (Neon: postgresql://user:pass@host.neon.tech:5432/db)"
    kubectl create secret generic db-credentials `
      --from-literal=database-url="$DATABASE_URL" `
      --dry-run=client -o yaml | kubectl apply -f -
    Print-Success "Database credentials created"
} else {
    Print-Success "Database credentials found"
}

$apiSecret = kubectl get secret api-keys 2>&1
if ($LASTEXITCODE -ne 0) {
    Print-Info "API keys not found"
    $ANTHROPIC_API_KEY_SECURE = Read-Host "Enter Anthropic API Key" -AsSecureString
    $ANTHROPIC_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($ANTHROPIC_API_KEY_SECURE))
    $JWT_SECRET_KEY_SECURE = Read-Host "Enter JWT Secret Key (min 32 chars)" -AsSecureString
    $JWT_SECRET_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($JWT_SECRET_KEY_SECURE))
    
    kubectl create secret generic api-keys `
      --from-literal=anthropic-api-key="$ANTHROPIC_API_KEY" `
      --from-literal=jwt-secret-key="$JWT_SECRET_KEY" `
      --dry-run=client -o yaml | kubectl apply -f -
    Print-Success "API keys created"
} else {
    Print-Success "API keys found"
}
Write-Host ""

# Build Docker images
Print-Step "Building Docker images..."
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

# Deploy with Helm
Print-Step "Deploying Phase V services..."

helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot `
  --values ./helm/cloud-todo-chatbot/values-local-upstash.yaml `
  --set global.imageRegistry="" `
  --set chatApi.image.pullPolicy=Never `
  --set notificationService.image.pullPolicy=Never `
  --set recurringTaskService.image.pullPolicy=Never `
  --set auditLogService.image.pullPolicy=Never `
  --wait `
  --timeout 10m

Print-Success "Phase V services deployed"
Write-Host ""

# Verify deployment
Print-Step "Verifying deployment..."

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
Write-Host "Secrets:" -ForegroundColor Cyan
kubectl get secrets | Select-String -Pattern "upstash|db-credentials|api-keys"

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "🎉 Upstash Setup Complete!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Print-Success "All Phase V services deployed with Upstash"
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
Write-Host "4. Check Upstash Console:" -ForegroundColor White
Write-Host "   https://console.upstash.com" -ForegroundColor Gray
Write-Host ""
Print-Info "This deployment is 100% FREE! No credit card required."
Write-Host ""

# ============================================
# Deploy Phase V with Local Kafka
# (No Upstash Kafka needed - 100% Local)
# ============================================

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "🚀 Deploy Phase V with Local Kafka" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Function to print colored messages
function Print-Success { param($msg) Write-Host "✓ $msg" -ForegroundColor Green }
function Print-Error { param($msg) Write-Host "✗ $msg" -ForegroundColor Red }
function Print-Info { param($msg) Write-Host "ℹ $msg" -ForegroundColor Yellow }
function Print-Step { param($msg) Write-Host "▶ $msg" -ForegroundColor Blue }

Print-Info "Upstash Kafka available nahi hai, toh local Kafka use karenge"
Print-Info "Yeh completely free hai aur Minikube mein run hoga"
Write-Host ""

# ============================================
# PART 1: Deploy Local Kafka
# ============================================

Print-Step "Part 1: Deploying Local Kafka (Redpanda)"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

Print-Info "Installing Redpanda (Kafka-compatible) in Kubernetes..."

# Create Redpanda deployment
$redpandaDeployment = @"
apiVersion: apps/v1
kind: Deployment
metadata:
  name: redpanda
  namespace: default
spec:
  replicas: 1
  selector:
    matchLabels:
      app: redpanda
  template:
    metadata:
      labels:
        app: redpanda
    spec:
      containers:
      - name: redpanda
        image: docker.redpanda.com/redpandadata/redpanda:v23.3.3
        command:
        - /usr/bin/rpk
        - redpanda
        - start
        - --smp=1
        - --memory=1G
        - --reserve-memory=0M
        - --overprovisioned
        - --node-id=0
        - --check=false
        - --kafka-addr=PLAINTEXT://0.0.0.0:9092
        - --advertise-kafka-addr=PLAINTEXT://redpanda:9092
        ports:
        - containerPort: 9092
          name: kafka
        - containerPort: 8081
          name: schema-registry
        - containerPort: 8082
          name: rest-proxy
---
apiVersion: v1
kind: Service
metadata:
  name: redpanda
  namespace: default
spec:
  selector:
    app: redpanda
  ports:
  - name: kafka
    port: 9092
    targetPort: 9092
  - name: schema-registry
    port: 8081
    targetPort: 8081
  - name: rest-proxy
    port: 8082
    targetPort: 8082
  type: ClusterIP
"@

$redpandaDeployment | Out-File -FilePath "k8s/local-kafka-deployment.yaml" -Encoding UTF8
Print-Success "Redpanda deployment file created"

Print-Info "Applying Redpanda deployment..."
kubectl apply -f k8s/local-kafka-deployment.yaml

if ($LASTEXITCODE -eq 0) {
    Print-Success "Redpanda deployed successfully"
} else {
    Print-Error "Failed to deploy Redpanda"
    exit 1
}

Print-Info "Waiting for Redpanda to be ready (30 seconds)..."
Start-Sleep -Seconds 30

Write-Host ""

# ============================================
# PART 2: Configure Dapr for Local Kafka
# ============================================

Print-Step "Part 2: Configuring Dapr for Local Kafka"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

$localKafkaComponent = @"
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
    value: "redpanda:9092"
  - name: authType
    value: "none"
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

$localKafkaComponent | Out-File -FilePath "k8s/dapr-components/pubsub-local-kafka.yaml" -Encoding UTF8
Print-Success "Local Kafka component file created"

Print-Info "Applying Kafka component..."
kubectl apply -f k8s/dapr-components/pubsub-local-kafka.yaml

if ($LASTEXITCODE -eq 0) {
    Print-Success "Kafka component applied successfully"
} else {
    Print-Error "Failed to apply Kafka component"
    exit 1
}

Write-Host ""

# ============================================
# PART 3: Configure Redis (Upstash)
# ============================================

Print-Step "Part 3: Configuring Redis (Upstash)"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

Print-Info "Redis component already configured with Upstash"
Print-Success "Using existing Upstash Redis: in-llama-21579.upstash.io:6379"

# Apply Redis component
kubectl apply -f k8s/dapr-components/statestore-upstash-redis.yaml

Write-Host ""

# ============================================
# PART 4: Check Other Secrets
# ============================================

Print-Step "Part 4: Checking Required Secrets"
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
docker build -t chat-api:latest services/chat-api/
if ($LASTEXITCODE -eq 0) {
    Print-Success "chat-api built successfully"
} else {
    Print-Error "Failed to build chat-api"
    exit 1
}

# Build notification-service
Print-Info "Building notification-service..."
docker build -t notification-service:latest services/notification-service/
if ($LASTEXITCODE -eq 0) {
    Print-Success "notification-service built successfully"
} else {
    Print-Error "Failed to build notification-service"
    exit 1
}

# Build recurring-task-service
Print-Info "Building recurring-task-service..."
docker build -t recurring-task-service:latest services/recurring-task-service/
if ($LASTEXITCODE -eq 0) {
    Print-Success "recurring-task-service built successfully"
} else {
    Print-Error "Failed to build recurring-task-service"
    exit 1
}

# Build audit-log-service
Print-Info "Building audit-log-service..."
docker build -t audit-log-service:latest services/audit-log-service/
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
  --values ./helm/cloud-todo-chatbot/values.yaml `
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
Write-Host "============================================" -ForegroundColor Green
Write-Host "🎉 Deployment Complete!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Print-Success "Phase V deployed with Local Kafka + Upstash Redis"
Write-Host ""
Write-Host "Infrastructure:" -ForegroundColor Yellow
Write-Host "  ✅ Kafka: Local Redpanda (in Minikube)" -ForegroundColor White
Write-Host "  ✅ Redis: Upstash (in-llama-21579.upstash.io)" -ForegroundColor White
Write-Host "  ✅ Database: PostgreSQL (Neon)" -ForegroundColor White
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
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
Write-Host "4. Check Redpanda (Kafka):" -ForegroundColor White
Write-Host "   kubectl port-forward svc/redpanda 9092:9092" -ForegroundColor Gray
Write-Host ""
Print-Info "100% FREE - No external Kafka service needed!"
Write-Host ""

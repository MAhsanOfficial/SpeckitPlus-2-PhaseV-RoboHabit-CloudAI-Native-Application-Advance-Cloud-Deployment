# 🚀 Upstash Setup Guide - Complete Karne Ke Liye

Aap ne pehle se kuch setup kar rakha hai. Ab remaining steps complete karte hain.

---

## ✅ Already Done (Aap ne kar rakha hai)

1. ✅ Upstash Redis setup
   - Endpoint: `in-llama-21579.upstash.io:6379`
   - Password: Secret mein save hai

2. ✅ Kubernetes secret created
   - Name: `upstash-credentials`
   - Contains: `redis-password`

3. ✅ Dapr components configured
   - Redis state store ready

---

## ❌ Missing Steps (Abhi karna hai)

### Step 1: Upstash Kafka Setup

1. **Upstash Console mein jao**: https://console.upstash.com
2. **Kafka tab pe click karo**
3. **Create Cluster** (agar nahi hai toh):
   - Region: Apne paas wala (e.g., us-east-1)
   - Free tier automatically select hoga
4. **Credentials copy karo**:
   - Endpoint: `xxx-xxx.upstash.io:9092`
   - Username: `xxx`
   - Password: `xxx`

### Step 2: Update Kubernetes Secret

```powershell
# Current secret mein sirf redis-password hai
# Ab Kafka credentials bhi add karte hain

# Pehle current secret delete karo
kubectl delete secret upstash-credentials

# Naya secret create karo with all credentials
kubectl create secret generic upstash-credentials `
  --from-literal=redis-password="YOUR_REDIS_PASSWORD" `
  --from-literal=kafka-username="YOUR_KAFKA_USERNAME" `
  --from-literal=kafka-password="YOUR_KAFKA_PASSWORD"
```

### Step 3: Update Kafka Component

File: `k8s/dapr-components/pubsub-upstash-kafka.yaml`

```yaml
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
    value: "YOUR-KAFKA-ENDPOINT.upstash.io:9092"  # Update this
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
```

### Step 4: Apply Updated Component

```powershell
kubectl apply -f k8s/dapr-components/pubsub-upstash-kafka.yaml
```

### Step 5: Build Docker Images

```powershell
# Minikube Docker environment use karo
& minikube -p minikube docker-env --shell powershell | Invoke-Expression

# Build all services
docker build -t chat-api:latest services/chat-api/
docker build -t notification-service:latest services/notification-service/
docker build -t recurring-task-service:latest services/recurring-task-service/
docker build -t audit-log-service:latest services/audit-log-service/
```

### Step 6: Deploy Phase V Services

```powershell
# Deploy with Helm
helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot `
  --values ./helm/cloud-todo-chatbot/values-local-upstash.yaml `
  --set global.imageRegistry="" `
  --set chatApi.image.pullPolicy=Never `
  --set notificationService.image.pullPolicy=Never `
  --set recurringTaskService.image.pullPolicy=Never `
  --set auditLogService.image.pullPolicy=Never `
  --wait `
  --timeout 10m
```

### Step 7: Verify Deployment

```powershell
# Check pods (should show 2/2 READY)
kubectl get pods

# Expected output:
# NAME                                    READY   STATUS    RESTARTS   AGE
# chat-api-xxx                           2/2     Running   0          2m
# notification-service-xxx               2/2     Running   0          2m
# recurring-task-service-xxx             2/2     Running   0          2m
# audit-log-service-xxx                  2/2     Running   0          2m

# Test health endpoint
kubectl port-forward svc/chat-api 8000:8000

# In new terminal
curl http://localhost:8000/health/live
```

---

## 🎯 Quick Complete Script

Agar aap sab kuch ek saath karna chahte hain:

```powershell
# 1. Get your Upstash Kafka credentials first
Write-Host "Enter Upstash Kafka credentials:" -ForegroundColor Yellow
$KAFKA_ENDPOINT = Read-Host "Kafka Endpoint (e.g., xxx.upstash.io:9092)"
$KAFKA_USERNAME = Read-Host "Kafka Username"
$KAFKA_PASSWORD = Read-Host "Kafka Password" -AsSecureString
$KAFKA_PASSWORD_PLAIN = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($KAFKA_PASSWORD))

# Get Redis password (you already have it)
$REDIS_PASSWORD = Read-Host "Redis Password" -AsSecureString
$REDIS_PASSWORD_PLAIN = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($REDIS_PASSWORD))

# 2. Update secret
kubectl delete secret upstash-credentials
kubectl create secret generic upstash-credentials `
  --from-literal=redis-password="$REDIS_PASSWORD_PLAIN" `
  --from-literal=kafka-username="$KAFKA_USERNAME" `
  --from-literal=kafka-password="$KAFKA_PASSWORD_PLAIN"

# 3. Update Kafka component file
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

# 4. Apply component
kubectl apply -f k8s/dapr-components/pubsub-upstash-kafka.yaml

# 5. Build images
& minikube -p minikube docker-env --shell powershell | Invoke-Expression
docker build -t chat-api:latest services/chat-api/
docker build -t notification-service:latest services/notification-service/
docker build -t recurring-task-service:latest services/recurring-task-service/
docker build -t audit-log-service:latest services/audit-log-service/

# 6. Deploy
helm upgrade --install cloud-todo-chatbot ./helm/cloud-todo-chatbot `
  --values ./helm/cloud-todo-chatbot/values-local-upstash.yaml `
  --set global.imageRegistry="" `
  --set chatApi.image.pullPolicy=Never `
  --set notificationService.image.pullPolicy=Never `
  --set recurringTaskService.image.pullPolicy=Never `
  --set auditLogService.image.pullPolicy=Never `
  --wait `
  --timeout 10m

# 7. Verify
kubectl get pods
```

---

## 📋 Checklist

- [ ] Upstash Kafka cluster created
- [ ] Kafka credentials copied
- [ ] Kubernetes secret updated with Kafka credentials
- [ ] Kafka component file updated with endpoint
- [ ] Kafka component applied
- [ ] Docker images built
- [ ] Phase V services deployed with Helm
- [ ] All pods showing 2/2 READY
- [ ] Health check passing

---

## 🐛 Troubleshooting

### Agar pods start nahi ho rahe:

```powershell
# Check pod status
kubectl get pods

# Describe pod
kubectl describe pod <pod-name>

# Check logs
kubectl logs <pod-name> -c chat-api
kubectl logs <pod-name> -c daprd
```

### Agar Kafka connection issue hai:

```powershell
# Check component
kubectl describe component pubsub

# Check Dapr logs
kubectl logs <pod-name> -c daprd
```

---

## ✅ Success Criteria

Jab yeh sab ho jaye toh success:

1. ✅ 4 pods running (chat-api, notification, recurring-task, audit-log)
2. ✅ Each pod showing 2/2 READY (app + dapr sidecar)
3. ✅ Health endpoint responding: `curl http://localhost:8000/health/live`
4. ✅ No errors in logs

---

**Chalo shuru karte hain! 🚀**

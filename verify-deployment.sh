#!/bin/bash
# Health Check and Verification Script for Redpanda Cloud Deployment
# Usage: ./verify-deployment.sh

set -e

echo "=========================================="
echo "Deployment Verification Script"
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

ERRORS=0

# Check 1: Kubernetes cluster connectivity
echo "1. Checking Kubernetes cluster connectivity..."
if kubectl cluster-info &> /dev/null; then
    print_success "Kubernetes cluster is accessible"
else
    print_error "Cannot connect to Kubernetes cluster"
    ERRORS=$((ERRORS + 1))
fi
echo ""

# Check 2: Dapr installation
echo "2. Checking Dapr installation..."
if dapr status -k &> /dev/null; then
    print_success "Dapr is installed and running"
    dapr status -k
else
    print_error "Dapr is not installed or not running"
    ERRORS=$((ERRORS + 1))
fi
echo ""

# Check 3: Secrets
echo "3. Checking Kubernetes secrets..."
REQUIRED_SECRETS=("redpanda-credentials" "db-credentials" "redis-credentials" "api-keys")
for secret in "${REQUIRED_SECRETS[@]}"; do
    if kubectl get secret $secret &> /dev/null; then
        print_success "Secret '$secret' exists"
    else
        print_error "Secret '$secret' not found"
        ERRORS=$((ERRORS + 1))
    fi
done
echo ""

# Check 4: Dapr components
echo "4. Checking Dapr components..."
REQUIRED_COMPONENTS=("redpanda-pubsub" "statestore" "kubernetes-secrets")
for component in "${REQUIRED_COMPONENTS[@]}"; do
    if kubectl get component $component &> /dev/null; then
        print_success "Component '$component' exists"
    else
        print_error "Component '$component' not found"
        ERRORS=$((ERRORS + 1))
    fi
done
echo ""

# Check 5: Pods
echo "5. Checking pod status..."
SERVICES=("chat-api" "notification-service" "recurring-task-service" "audit-log-service")
for service in "${SERVICES[@]}"; do
    POD_STATUS=$(kubectl get pods -l app=$service -o jsonpath='{.items[0].status.phase}' 2>/dev/null)
    if [ "$POD_STATUS" = "Running" ]; then
        print_success "$service pod is Running"

        # Check if both containers are ready
        READY=$(kubectl get pods -l app=$service -o jsonpath='{.items[0].status.containerStatuses[*].ready}' 2>/dev/null)
        if [[ "$READY" == *"false"* ]]; then
            print_error "$service pod containers not all ready"
            ERRORS=$((ERRORS + 1))
        fi
    else
        print_error "$service pod is not Running (Status: $POD_STATUS)"
        ERRORS=$((ERRORS + 1))
    fi
done
echo ""

# Check 6: Services
echo "6. Checking Kubernetes services..."
for service in "${SERVICES[@]}"; do
    if kubectl get service $service &> /dev/null; then
        print_success "Service '$service' exists"
    else
        print_error "Service '$service' not found"
        ERRORS=$((ERRORS + 1))
    fi
done
echo ""

# Check 7: Health endpoints
echo "7. Checking health endpoints..."
for service in "${SERVICES[@]}"; do
    POD_NAME=$(kubectl get pods -l app=$service -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
    if [ -n "$POD_NAME" ]; then
        HEALTH_CHECK=$(kubectl exec $POD_NAME -c $service -- curl -s http://localhost:8000/health/live 2>/dev/null || echo "failed")
        if [[ "$HEALTH_CHECK" == *"healthy"* ]]; then
            print_success "$service health check passed"
        else
            print_error "$service health check failed"
            ERRORS=$((ERRORS + 1))
        fi
    fi
done
echo ""

# Check 8: Dapr sidecars
echo "8. Checking Dapr sidecars..."
for service in "${SERVICES[@]}"; do
    POD_NAME=$(kubectl get pods -l app=$service -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
    if [ -n "$POD_NAME" ]; then
        DAPRD_STATUS=$(kubectl get pod $POD_NAME -o jsonpath='{.status.containerStatuses[?(@.name=="daprd")].ready}' 2>/dev/null)
        if [ "$DAPRD_STATUS" = "true" ]; then
            print_success "$service Dapr sidecar is ready"
        else
            print_error "$service Dapr sidecar is not ready"
            ERRORS=$((ERRORS + 1))
        fi
    fi
done
echo ""

# Check 9: Recent logs for errors
echo "9. Checking recent logs for errors..."
for service in "${SERVICES[@]}"; do
    POD_NAME=$(kubectl get pods -l app=$service -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
    if [ -n "$POD_NAME" ]; then
        ERROR_COUNT=$(kubectl logs $POD_NAME -c $service --tail=100 2>/dev/null | grep -i "error" | wc -l)
        if [ "$ERROR_COUNT" -eq 0 ]; then
            print_success "$service: No errors in recent logs"
        else
            print_error "$service: Found $ERROR_COUNT errors in recent logs"
            ERRORS=$((ERRORS + 1))
        fi
    fi
done
echo ""

# Check 10: Resource usage
echo "10. Checking resource usage..."
if kubectl top pods &> /dev/null; then
    kubectl top pods -l app.kubernetes.io/name=cloud-todo-chatbot
    print_success "Resource usage retrieved"
else
    print_info "Metrics server not available (optional)"
fi
echo ""

# Summary
echo "=========================================="
echo "Verification Summary"
echo "=========================================="
echo ""

if [ $ERRORS -eq 0 ]; then
    print_success "All checks passed! Deployment is healthy. 🎉"
    echo ""
    echo "Your application is ready to use!"
    echo ""
    echo "Quick commands:"
    echo "  - Port forward: kubectl port-forward svc/chat-api 8000:8000"
    echo "  - View logs: kubectl logs -l app=chat-api -f"
    echo "  - Dapr dashboard: dapr dashboard -k"
    exit 0
else
    print_error "Found $ERRORS issue(s) with the deployment"
    echo ""
    echo "Troubleshooting steps:"
    echo "  1. Check pod logs: kubectl logs POD_NAME -c CONTAINER_NAME"
    echo "  2. Describe pod: kubectl describe pod POD_NAME"
    echo "  3. Check events: kubectl get events --sort-by='.lastTimestamp'"
    echo "  4. See troubleshooting guide: docs/TROUBLESHOOTING.md"
    exit 1
fi

# ============================================
# Phase V Verification Script
# ============================================
# This script verifies that Phase V is deployed correctly

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "🔍 Phase V Deployment Verification" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

function Print-Success { param($msg) Write-Host "✓ $msg" -ForegroundColor Green }
function Print-Error { param($msg) Write-Host "✗ $msg" -ForegroundColor Red }
function Print-Info { param($msg) Write-Host "ℹ $msg" -ForegroundColor Yellow }
function Print-Step { param($msg) Write-Host "▶ $msg" -ForegroundColor Blue }

$allPassed = $true

# Check 1: Docker
Print-Step "Check 1: Docker Status"
try {
    docker ps | Out-Null
    Print-Success "Docker is running"
} catch {
    Print-Error "Docker is not running"
    $allPassed = $false
}
Write-Host ""

# Check 2: Minikube
Print-Step "Check 2: Minikube Status"
$minikubeStatus = minikube status 2>&1
if ($minikubeStatus -match "Running") {
    Print-Success "Minikube is running"
} else {
    Print-Error "Minikube is not running"
    $allPassed = $false
}
Write-Host ""

# Check 3: Dapr
Print-Step "Check 3: Dapr Status"
$daprStatus = dapr status -k 2>&1
if ($daprStatus -match "dapr-operator") {
    Print-Success "Dapr is installed and running"

    # Check Dapr components
    $daprOperator = kubectl get pods -n dapr-system -l app=dapr-operator -o jsonpath='{.items[0].status.phase}' 2>&1
    if ($daprOperator -eq "Running") {
        Print-Success "Dapr operator is healthy"
    } else {
        Print-Error "Dapr operator is not healthy"
        $allPassed = $false
    }
} else {
    Print-Error "Dapr is not installed"
    $allPassed = $false
}
Write-Host ""

# Check 4: Kubernetes Secrets
Print-Step "Check 4: Kubernetes Secrets"
$secrets = @("redpanda-credentials", "db-credentials", "api-keys")
foreach ($secret in $secrets) {
    $exists = kubectl get secret $secret 2>&1
    if ($LASTEXITCODE -eq 0) {
        Print-Success "Secret '$secret' exists"
    } else {
        Print-Error "Secret '$secret' is missing"
        $allPassed = $false
    }
}
Write-Host ""

# Check 5: Dapr Components
Print-Step "Check 5: Dapr Components"
$components = @("redpanda-pubsub", "statestore")
foreach ($component in $components) {
    $exists = kubectl get component $component 2>&1
    if ($LASTEXITCODE -eq 0) {
        Print-Success "Component '$component' exists"
    } else {
        Print-Error "Component '$component' is missing"
        $allPassed = $false
    }
}
Write-Host ""

# Check 6: Pods
Print-Step "Check 6: Application Pods"
Write-Host ""
kubectl get pods
Write-Host ""

$pods = kubectl get pods -o jsonpath='{.items[*].metadata.name}' 2>&1
if ($pods) {
    $podArray = $pods -split ' '
    $runningCount = 0
    foreach ($pod in $podArray) {
        $status = kubectl get pod $pod -o jsonpath='{.status.phase}' 2>&1
        if ($status -eq "Running") {
            $runningCount++
        }
    }

    if ($runningCount -eq $podArray.Count) {
        Print-Success "All $runningCount pods are running"
    } else {
        Print-Error "Only $runningCount out of $($podArray.Count) pods are running"
        $allPassed = $false
    }
} else {
    Print-Error "No pods found"
    $allPassed = $false
}
Write-Host ""

# Check 7: Services
Print-Step "Check 7: Kubernetes Services"
Write-Host ""
kubectl get services
Write-Host ""

$services = kubectl get services -o jsonpath='{.items[*].metadata.name}' 2>&1
if ($services) {
    Print-Success "Services are deployed"
} else {
    Print-Error "No services found"
    $allPassed = $false
}
Write-Host ""

# Check 8: Health Endpoint (if pods are running)
Print-Step "Check 8: Application Health"
$chatApiPod = kubectl get pods -l app=chat-api -o jsonpath='{.items[0].metadata.name}' 2>&1
if ($chatApiPod) {
    Print-Info "Testing health endpoint..."

    # Port forward in background
    $job = Start-Job -ScriptBlock {
        kubectl port-forward svc/chat-api 8000:8000
    }

    Start-Sleep -Seconds 5

    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/health/live" -TimeoutSec 5 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            Print-Success "Health endpoint is responding"
        } else {
            Print-Error "Health endpoint returned status: $($response.StatusCode)"
            $allPassed = $false
        }
    } catch {
        Print-Error "Health endpoint is not accessible"
        $allPassed = $false
    }

    # Stop port forward
    Stop-Job -Job $job
    Remove-Job -Job $job
} else {
    Print-Info "Chat API pod not found, skipping health check"
}
Write-Host ""

# Final Summary
Write-Host "============================================" -ForegroundColor Cyan
if ($allPassed) {
    Write-Host "🎉 All Checks Passed!" -ForegroundColor Green
    Write-Host "============================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Phase V is deployed and running successfully!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Yellow
    Write-Host "1. Access the application:" -ForegroundColor White
    Write-Host "   kubectl port-forward svc/chat-api 8000:8000" -ForegroundColor Gray
    Write-Host "   Open: http://localhost:8000" -ForegroundColor Gray
    Write-Host ""
    Write-Host "2. View logs:" -ForegroundColor White
    Write-Host "   kubectl logs -l app=chat-api -f" -ForegroundColor Gray
    Write-Host ""
    Write-Host "3. Open Dapr dashboard:" -ForegroundColor White
    Write-Host "   dapr dashboard -k" -ForegroundColor Gray
} else {
    Write-Host "⚠️  Some Checks Failed" -ForegroundColor Red
    Write-Host "============================================" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please review the errors above and:" -ForegroundColor Yellow
    Write-Host "1. Check Docker Desktop is running" -ForegroundColor White
    Write-Host "2. Verify Redpanda credentials are correct" -ForegroundColor White
    Write-Host "3. Check pod logs: kubectl logs POD_NAME" -ForegroundColor White
    Write-Host "4. Run deployment again: .\DEPLOY-PHASE-V.ps1" -ForegroundColor White
}
Write-Host ""

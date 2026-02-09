# ============================================
# Cloud Deployment Verification Script
# ============================================

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "☁️  Cloud Deployment Verification" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Function to print colored messages
function Print-Success { param($msg) Write-Host "✓ $msg" -ForegroundColor Green }
function Print-Error { param($msg) Write-Host "✗ $msg" -ForegroundColor Red }
function Print-Info { param($msg) Write-Host "ℹ $msg" -ForegroundColor Yellow }
function Print-Step { param($msg) Write-Host "▶ $msg" -ForegroundColor Blue }

$allChecksPassed = $true

# Check 1: Kubernetes Connection
Print-Step "Check 1: Kubernetes Connection"
try {
    $nodes = kubectl get nodes 2>&1
    if ($LASTEXITCODE -eq 0) {
        Print-Success "Kubernetes cluster is accessible"
        Write-Host $nodes
    } else {
        Print-Error "Cannot connect to Kubernetes cluster"
        $allChecksPassed = $false
    }
} catch {
    Print-Error "Kubernetes CLI not working"
    $allChecksPassed = $false
}
Write-Host ""

# Check 2: Dapr Installation
Print-Step "Check 2: Dapr Installation"
try {
    $daprStatus = dapr status -k 2>&1
    if ($daprStatus -match "dapr-operator") {
        Print-Success "Dapr is installed and running"
        
        # Check all Dapr components
        $daprPods = kubectl get pods -n dapr-system 2>&1
        $runningCount = ($daprPods | Select-String "Running").Count
        
        if ($runningCount -ge 4) {
            Print-Success "All Dapr components are running ($runningCount/4)"
        } else {
            Print-Error "Some Dapr components are not running ($runningCount/4)"
            $allChecksPassed = $false
        }
    } else {
        Print-Error "Dapr is not installed"
        $allChecksPassed = $false
    }
} catch {
    Print-Error "Dapr CLI not working"
    $allChecksPassed = $false
}
Write-Host ""

# Check 3: Kubernetes Secrets
Print-Step "Check 3: Kubernetes Secrets"
$requiredSecrets = @("db-credentials", "api-keys")
$optionalSecrets = @("upstash-credentials", "kafka-credentials", "redis-credentials", "redpanda-credentials")

foreach ($secret in $requiredSecrets) {
    $secretExists = kubectl get secret $secret 2>&1
    if ($LASTEXITCODE -eq 0) {
        Print-Success "Secret '$secret' exists"
    } else {
        Print-Error "Secret '$secret' is missing (REQUIRED)"
        $allChecksPassed = $false
    }
}

foreach ($secret in $optionalSecrets) {
    $secretExists = kubectl get secret $secret 2>&1
    if ($LASTEXITCODE -eq 0) {
        Print-Success "Secret '$secret' exists"
    } else {
        Print-Info "Secret '$secret' not found (optional)"
    }
}
Write-Host ""

# Check 4: Dapr Components
Print-Step "Check 4: Dapr Components"
$requiredComponents = @("pubsub", "statestore")

foreach ($component in $requiredComponents) {
    $componentExists = kubectl get component $component 2>&1
    if ($LASTEXITCODE -eq 0) {
        Print-Success "Dapr component '$component' exists"
    } else {
        Print-Error "Dapr component '$component' is missing"
        $allChecksPassed = $false
    }
}
Write-Host ""

# Check 5: Application Pods
Print-Step "Check 5: Application Pods"
$services = @("chat-api", "notification-service", "recurring-task-service", "audit-log-service")

foreach ($service in $services) {
    $pods = kubectl get pods -l app=$service 2>&1
    if ($LASTEXITCODE -eq 0 -and $pods -match "Running") {
        # Check if pod is 2/2 ready (app + dapr sidecar)
        if ($pods -match "2/2") {
            Print-Success "$service is running (2/2 ready)"
        } else {
            Print-Error "$service is not fully ready"
            $allChecksPassed = $false
        }
    } else {
        Print-Error "$service is not running"
        $allChecksPassed = $false
    }
}
Write-Host ""

# Check 6: Services
Print-Step "Check 6: Kubernetes Services"
foreach ($service in $services) {
    $svcExists = kubectl get service $service 2>&1
    if ($LASTEXITCODE -eq 0) {
        Print-Success "Service '$service' exists"
    } else {
        Print-Error "Service '$service' is missing"
        $allChecksPassed = $false
    }
}
Write-Host ""

# Check 7: Health Endpoints
Print-Step "Check 7: Health Endpoints"
Print-Info "Testing health endpoints (this may take a moment)..."

foreach ($service in $services) {
    $port = switch ($service) {
        "chat-api" { 8000 }
        "notification-service" { 8001 }
        "recurring-task-service" { 8002 }
        "audit-log-service" { 8003 }
    }
    
    # Start port-forward in background
    $job = Start-Job -ScriptBlock {
        param($svc, $p)
        kubectl port-forward "svc/$svc" "${p}:${p}" 2>&1 | Out-Null
    } -ArgumentList $service, $port
    
    Start-Sleep -Seconds 3
    
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$port/health/live" -TimeoutSec 5 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            Print-Success "$service health check passed"
        } else {
            Print-Error "$service health check failed (Status: $($response.StatusCode))"
            $allChecksPassed = $false
        }
    } catch {
        Print-Error "$service health check failed (Cannot connect)"
        $allChecksPassed = $false
    }
    
    # Stop port-forward
    Stop-Job -Job $job
    Remove-Job -Job $job
}
Write-Host ""

# Check 8: Pod Logs (Check for errors)
Print-Step "Check 8: Recent Pod Logs"
Print-Info "Checking for errors in recent logs..."

foreach ($service in $services) {
    $logs = kubectl logs -l app=$service -c $service --tail=50 2>&1
    $errorCount = ($logs | Select-String -Pattern "ERROR|CRITICAL|Exception" -CaseSensitive:$false).Count
    
    if ($errorCount -eq 0) {
        Print-Success "$service has no recent errors"
    } else {
        Print-Error "$service has $errorCount error(s) in recent logs"
        Print-Info "Check logs with: kubectl logs -l app=$service -c $service --tail=100"
        $allChecksPassed = $false
    }
}
Write-Host ""

# Check 9: Dapr Sidecar Logs
Print-Step "Check 9: Dapr Sidecar Logs"
Print-Info "Checking Dapr sidecar logs..."

foreach ($service in $services) {
    $daprLogs = kubectl logs -l app=$service -c daprd --tail=50 2>&1
    $errorCount = ($daprLogs | Select-String -Pattern "ERROR|CRITICAL|fatal" -CaseSensitive:$false).Count
    
    if ($errorCount -eq 0) {
        Print-Success "$service Dapr sidecar has no recent errors"
    } else {
        Print-Error "$service Dapr sidecar has $errorCount error(s)"
        Print-Info "Check logs with: kubectl logs -l app=$service -c daprd --tail=100"
        $allChecksPassed = $false
    }
}
Write-Host ""

# Check 10: Resource Usage
Print-Step "Check 10: Resource Usage"
Print-Info "Checking pod resource usage..."

$topPods = kubectl top pods 2>&1
if ($LASTEXITCODE -eq 0) {
    Print-Success "Resource metrics available"
    Write-Host $topPods
} else {
    Print-Info "Metrics server not available (optional)"
}
Write-Host ""

# Summary
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "Verification Summary" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

if ($allChecksPassed) {
    Write-Host "🎉 All Checks Passed!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Your cloud deployment is healthy and ready to use!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Yellow
    Write-Host "1. Test the chat API:" -ForegroundColor White
    Write-Host "   kubectl port-forward svc/chat-api 8000:8000" -ForegroundColor Gray
    Write-Host "   curl http://localhost:8000/api/chat -X POST -H 'Content-Type: application/json' -d '{\"message\":\"test\"}'" -ForegroundColor Gray
    Write-Host ""
    Write-Host "2. Open Dapr dashboard:" -ForegroundColor White
    Write-Host "   dapr dashboard -k" -ForegroundColor Gray
    Write-Host ""
    Write-Host "3. Monitor with Prometheus (if enabled):" -ForegroundColor White
    Write-Host "   kubectl port-forward svc/prometheus 9090:9090" -ForegroundColor Gray
    Write-Host ""
} else {
    Write-Host "⚠️  Some Checks Failed" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please review the errors above and fix them." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Common fixes:" -ForegroundColor Yellow
    Write-Host "1. Check pod status:" -ForegroundColor White
    Write-Host "   kubectl get pods" -ForegroundColor Gray
    Write-Host ""
    Write-Host "2. Describe failing pod:" -ForegroundColor White
    Write-Host "   kubectl describe pod <pod-name>" -ForegroundColor Gray
    Write-Host ""
    Write-Host "3. Check logs:" -ForegroundColor White
    Write-Host "   kubectl logs <pod-name> -c <container-name>" -ForegroundColor Gray
    Write-Host ""
    Write-Host "4. Check events:" -ForegroundColor White
    Write-Host "   kubectl get events --sort-by='.lastTimestamp'" -ForegroundColor Gray
    Write-Host ""
    Write-Host "For more help, see:" -ForegroundColor Yellow
    Write-Host "- docs/TROUBLESHOOTING.md" -ForegroundColor Gray
    Write-Host "- docs/CLOUD-DEPLOYMENT-GUIDE.md" -ForegroundColor Gray
    Write-Host ""
}

# Detailed Status
Write-Host "Detailed Status:" -ForegroundColor Cyan
Write-Host ""

Write-Host "Pods:" -ForegroundColor Yellow
kubectl get pods
Write-Host ""

Write-Host "Services:" -ForegroundColor Yellow
kubectl get services
Write-Host ""

Write-Host "Dapr Components:" -ForegroundColor Yellow
kubectl get components
Write-Host ""

Write-Host "Secrets:" -ForegroundColor Yellow
kubectl get secrets | Select-String -Pattern "db-credentials|api-keys|upstash|kafka|redis|redpanda"
Write-Host ""

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "Verification Complete" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

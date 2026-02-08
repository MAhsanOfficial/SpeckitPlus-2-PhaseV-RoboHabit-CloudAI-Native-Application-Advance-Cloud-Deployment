# Skill: Security Hardening

**Domain**: Security & Compliance
**Complexity**: Expert
**Prerequisites**: Kubernetes security, Network security, Cryptography fundamentals
**Related Skills**: CloudDeployment, InfrastructureAsCode, ObservabilitySetup

## Description

Security Hardening is the discipline of implementing defense-in-depth security measures for cloud-native applications. This skill encompasses container security, network policies, secrets management, RBAC, security scanning, compliance, and incident response for production Kubernetes environments.

## Core Capabilities

### 1. Container Security

**Objective**: Secure container images and runtime environments.

**Dockerfile Security Best Practices**:

```dockerfile
# BAD: Insecure Dockerfile
FROM ubuntu:latest
RUN apt-get update && apt-get install -y python3
COPY . /app
WORKDIR /app
RUN pip install -r requirements.txt
CMD ["python3", "app.py"]

# GOOD: Secure Dockerfile
# Use specific version (not latest)
FROM python:3.11.7-slim-bookworm

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Set working directory
WORKDIR /app

# Copy only requirements first (layer caching)
COPY requirements.txt .

# Install dependencies as root
RUN pip install --no-cache-dir -r requirements.txt && \
    # Remove unnecessary packages
    apt-get purge -y --auto-remove && \
    # Clean up
    rm -rf /var/lib/apt/lists/*

# Copy application code
COPY --chown=appuser:appuser . .

# Switch to non-root user
USER appuser

# Use exec form for CMD (proper signal handling)
CMD ["python3", "-u", "app.py"]

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python3 -c "import requests; requests.get('http://localhost:8000/health')"

# Metadata
LABEL maintainer="devops@example.com" \
      version="1.0.0" \
      description="Habit Tracker Service"
```

**Multi-Stage Build for Minimal Attack Surface**:

```dockerfile
# Stage 1: Build
FROM python:3.11.7-slim-bookworm AS builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy and install dependencies
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Stage 2: Runtime
FROM python:3.11.7-slim-bookworm

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

# Copy only runtime dependencies from builder
COPY --from=builder /root/.local /home/appuser/.local

# Copy application code
COPY --chown=appuser:appuser . .

# Update PATH
ENV PATH=/home/appuser/.local/bin:$PATH

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Image Scanning**:

```yaml
# .github/workflows/security-scan.yml
name: Security Scan

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  trivy-scan:
    name: Trivy Container Scan
    runs-on: ubuntu-latest

    steps:
    - name: Checkout code
      uses: actions/checkout@v4

    - name: Build image
      run: docker build -t habit-service:${{ github.sha }} .

    - name: Run Trivy vulnerability scanner
      uses: aquasecurity/trivy-action@master
      with:
        image-ref: habit-service:${{ github.sha }}
        format: 'sarif'
        output: 'trivy-results.sarif'
        severity: 'CRITICAL,HIGH'
        exit-code: '1'  # Fail on critical/high vulnerabilities

    - name: Upload Trivy results to GitHub Security
      uses: github/codeql-action/upload-sarif@v2
      if: always()
      with:
        sarif_file: 'trivy-results.sarif'

  snyk-scan:
    name: Snyk Container Scan
    runs-on: ubuntu-latest

    steps:
    - name: Checkout code
      uses: actions/checkout@v4

    - name: Run Snyk to check for vulnerabilities
      uses: snyk/actions/docker@master
      env:
        SNYK_TOKEN: ${{ secrets.SNYK_TOKEN }}
      with:
        image: habit-service:${{ github.sha }}
        args: --severity-threshold=high
```

### 2. Kubernetes Security Context

**Objective**: Configure secure pod and container security contexts.

**Pod Security Standards**:

```yaml
# k8s/habit-service-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: habit-service
  namespace: production
spec:
  replicas: 3
  selector:
    matchLabels:
      app: habit-service
  template:
    metadata:
      labels:
        app: habit-service
    spec:
      # Service account with minimal permissions
      serviceAccountName: habit-service

      # Pod security context
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        runAsGroup: 1000
        fsGroup: 1000
        seccompProfile:
          type: RuntimeDefault

      containers:
      - name: habit-service
        image: habit-service:1.0.0

        # Container security context
        securityContext:
          allowPrivilegeEscalation: false
          readOnlyRootFilesystem: true
          runAsNonRoot: true
          runAsUser: 1000
          capabilities:
            drop:
            - ALL
          seccompProfile:
            type: RuntimeDefault

        # Resource limits (prevent resource exhaustion attacks)
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 512Mi

        # Volume mounts for writable directories
        volumeMounts:
        - name: tmp
          mountPath: /tmp
        - name: cache
          mountPath: /app/.cache

      volumes:
      - name: tmp
        emptyDir: {}
      - name: cache
        emptyDir: {}
```

**Pod Security Policy (PSP) / Pod Security Admission**:

```yaml
# k8s/pod-security-policy.yaml
apiVersion: policy/v1beta1
kind: PodSecurityPolicy
metadata:
  name: restricted
  annotations:
    seccomp.security.alpha.kubernetes.io/allowedProfileNames: 'runtime/default'
    apparmor.security.beta.kubernetes.io/allowedProfileNames: 'runtime/default'
spec:
  privileged: false
  allowPrivilegeEscalation: false

  # Required to prevent escalations to root
  requiredDropCapabilities:
  - ALL

  # Allow core volume types
  volumes:
  - 'configMap'
  - 'emptyDir'
  - 'projected'
  - 'secret'
  - 'downwardAPI'
  - 'persistentVolumeClaim'

  hostNetwork: false
  hostIPC: false
  hostPID: false

  runAsUser:
    rule: 'MustRunAsNonRoot'

  seLinux:
    rule: 'RunAsAny'

  supplementalGroups:
    rule: 'RunAsAny'

  fsGroup:
    rule: 'RunAsAny'

  readOnlyRootFilesystem: true
```

### 3. Network Policies

**Objective**: Implement zero-trust network segmentation.

**Default Deny All Policy**:

```yaml
# k8s/network-policies/default-deny-all.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: production
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
```

**Service-Specific Network Policies**:

```yaml
# k8s/network-policies/habit-service-policy.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: habit-service-policy
  namespace: production
spec:
  podSelector:
    matchLabels:
      app: habit-service

  policyTypes:
  - Ingress
  - Egress

  # Ingress rules
  ingress:
  # Allow from ingress controller
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
    ports:
    - protocol: TCP
      port: 8000

  # Allow from other services (Dapr sidecar communication)
  - from:
    - podSelector:
        matchLabels:
          app: analytics-service
    - podSelector:
        matchLabels:
          app: notification-service
    ports:
    - protocol: TCP
      port: 8000

  # Egress rules
  egress:
  # Allow DNS
  - to:
    - namespaceSelector:
        matchLabels:
          name: kube-system
    ports:
    - protocol: UDP
      port: 53

  # Allow to database
  - to:
    - podSelector:
        matchLabels:
          app: postgresql
    ports:
    - protocol: TCP
      port: 5432

  # Allow to Redis
  - to:
    - podSelector:
        matchLabels:
          app: redis
    ports:
    - protocol: TCP
      port: 6379

  # Allow to Kafka
  - to:
    - podSelector:
        matchLabels:
          app: kafka
    ports:
    - protocol: TCP
      port: 9092

  # Allow to Dapr control plane
  - to:
    - namespaceSelector:
        matchLabels:
          name: dapr-system
    ports:
    - protocol: TCP
      port: 80
    - protocol: TCP
      port: 443

  # Allow HTTPS to external services (API calls)
  - to:
    - namespaceSelector: {}
    ports:
    - protocol: TCP
      port: 443
```

### 4. RBAC (Role-Based Access Control)

**Objective**: Implement least-privilege access control.

**Service Account with Minimal Permissions**:

```yaml
# k8s/rbac/habit-service-rbac.yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: habit-service
  namespace: production

---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: habit-service-role
  namespace: production
rules:
# Allow reading ConfigMaps
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list", "watch"]

# Allow reading Secrets (for Dapr)
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get"]

# Allow reading Services (for service discovery)
- apiGroups: [""]
  resources: ["services"]
  verbs: ["get", "list"]

---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: habit-service-rolebinding
  namespace: production
subjects:
- kind: ServiceAccount
  name: habit-service
  namespace: production
roleRef:
  kind: Role
  name: habit-service-role
  apiGroup: rbac.authorization.k8s.io
```

**Dapr Operator RBAC**:

```yaml
# k8s/rbac/dapr-operator-rbac.yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: dapr-operator
  namespace: dapr-system

---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: dapr-operator
rules:
# Dapr components
- apiGroups: ["dapr.io"]
  resources: ["components", "configurations", "subscriptions"]
  verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]

# Deployments (for sidecar injection)
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get", "list", "watch", "update", "patch"]

# Services
- apiGroups: [""]
  resources: ["services"]
  verbs: ["get", "list", "watch"]

# Secrets (for component configuration)
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get", "list", "watch"]

---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: dapr-operator
subjects:
- kind: ServiceAccount
  name: dapr-operator
  namespace: dapr-system
roleRef:
  kind: ClusterRole
  name: dapr-operator
  apiGroup: rbac.authorization.k8s.io
```

### 5. Secrets Management

**Objective**: Secure secrets storage and access.

**Kubernetes Secrets with Encryption at Rest**:

```yaml
# k8s/encryption-config.yaml
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
- resources:
  - secrets
  providers:
  - aescbc:
      keys:
      - name: key1
        secret: <BASE64_ENCODED_SECRET>
  - identity: {}
```

**External Secrets Operator**:

```yaml
# k8s/external-secrets/secret-store.yaml
apiVersion: external-secrets.io/v1beta1
kind: SecretStore
metadata:
  name: aws-secrets-manager
  namespace: production
spec:
  provider:
    aws:
      service: SecretsManager
      region: us-west-2
      auth:
        jwt:
          serviceAccountRef:
            name: external-secrets

---
# k8s/external-secrets/external-secret.yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: database-credentials
  namespace: production
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: SecretStore

  target:
    name: database-credentials
    creationPolicy: Owner

  data:
  - secretKey: username
    remoteRef:
      key: production/database
      property: username

  - secretKey: password
    remoteRef:
      key: production/database
      property: password

  - secretKey: url
    remoteRef:
      key: production/database
      property: url
```

**Sealed Secrets**:

```bash
# Install Sealed Secrets controller
kubectl apply -f https://github.com/bitnami-labs/sealed-secrets/releases/download/v0.24.0/controller.yaml

# Install kubeseal CLI
wget https://github.com/bitnami-labs/sealed-secrets/releases/download/v0.24.0/kubeseal-0.24.0-linux-amd64.tar.gz
tar -xvzf kubeseal-0.24.0-linux-amd64.tar.gz
sudo install -m 755 kubeseal /usr/local/bin/kubeseal

# Create sealed secret
kubectl create secret generic database-credentials \
  --from-literal=username=admin \
  --from-literal=password=secret123 \
  --dry-run=client -o yaml | \
  kubeseal -o yaml > sealed-secret.yaml

# Apply sealed secret (safe to commit to git)
kubectl apply -f sealed-secret.yaml
```

### 6. TLS/mTLS Configuration

**Objective**: Encrypt all network communication.

**Cert-Manager for TLS Certificates**:

```yaml
# k8s/cert-manager/cluster-issuer.yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: devops@example.com
    privateKeySecretRef:
      name: letsencrypt-prod
    solvers:
    - http01:
        ingress:
          class: nginx

---
# k8s/ingress/habit-tracker-ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: habit-tracker-ingress
  namespace: production
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - api.habit-tracker.com
    secretName: habit-tracker-tls
  rules:
  - host: api.habit-tracker.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: habit-service
            port:
              number: 8000
```

**Dapr mTLS Configuration**:

```yaml
# dapr/config/mtls.yaml
apiVersion: dapr.io/v1alpha1
kind: Configuration
metadata:
  name: dapr-config
  namespace: dapr-system
spec:
  mtls:
    enabled: true
    workloadCertTTL: "24h"
    allowedClockSkew: "15m"
```

### 7. Security Scanning & Compliance

**Objective**: Continuously scan for vulnerabilities and ensure compliance.

**Falco Runtime Security**:

```yaml
# k8s/falco/falco-config.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: falco-config
  namespace: falco
data:
  falco.yaml: |
    rules_file:
      - /etc/falco/falco_rules.yaml
      - /etc/falco/falco_rules.local.yaml
      - /etc/falco/k8s_audit_rules.yaml

    json_output: true
    json_include_output_property: true

    priority: warning

    outputs:
      rate: 1
      max_burst: 1000

    syslog_output:
      enabled: false

    file_output:
      enabled: true
      keep_alive: false
      filename: /var/log/falco/events.txt

    stdout_output:
      enabled: true

    webserver:
      enabled: true
      listen_port: 8765
      k8s_healthz_endpoint: /healthz
      ssl_enabled: false

    grpc:
      enabled: false

    grpc_output:
      enabled: false

---
# Custom Falco rules
apiVersion: v1
kind: ConfigMap
metadata:
  name: falco-rules
  namespace: falco
data:
  custom_rules.yaml: |
    - rule: Unauthorized Process in Container
      desc: Detect unauthorized process execution in containers
      condition: >
        spawned_process and
        container and
        not proc.name in (python3, uvicorn, node, npm)
      output: >
        Unauthorized process started in container
        (user=%user.name command=%proc.cmdline container=%container.name)
      priority: WARNING

    - rule: Write to Non-Temp Directory
      desc: Detect writes to non-temporary directories
      condition: >
        open_write and
        container and
        not fd.name startswith /tmp and
        not fd.name startswith /app/.cache
      output: >
        Write to non-temp directory
        (file=%fd.name container=%container.name)
      priority: WARNING

    - rule: Sensitive File Access
      desc: Detect access to sensitive files
      condition: >
        open_read and
        container and
        fd.name in (/etc/shadow, /etc/passwd, /root/.ssh/id_rsa)
      output: >
        Sensitive file accessed
        (file=%fd.name user=%user.name container=%container.name)
      priority: CRITICAL
```

**Kube-bench CIS Benchmark**:

```bash
# Run kube-bench as a job
kubectl apply -f https://raw.githubusercontent.com/aquasecurity/kube-bench/main/job.yaml

# View results
kubectl logs -f job/kube-bench

# Example output:
# [INFO] 1 Master Node Security Configuration
# [PASS] 1.1.1 Ensure that the API server pod specification file permissions are set to 644 or more restrictive
# [FAIL] 1.1.2 Ensure that the API server pod specification file ownership is set to root:root
# [WARN] 1.1.3 Ensure that the controller manager pod specification file permissions are set to 644 or more restrictive
```

### 8. Audit Logging

**Objective**: Track all API server activity for security auditing.

**Audit Policy**:

```yaml
# k8s/audit-policy.yaml
apiVersion: audit.k8s.io/v1
kind: Policy
rules:
# Log all requests at Metadata level
- level: Metadata
  omitStages:
  - RequestReceived

# Log pod changes at Request level
- level: Request
  resources:
  - group: ""
    resources: ["pods"]
  verbs: ["create", "update", "patch", "delete"]

# Log secret access at Metadata level (don't log secret data)
- level: Metadata
  resources:
  - group: ""
    resources: ["secrets"]

# Log authentication failures at RequestResponse level
- level: RequestResponse
  verbs: ["create"]
  resources:
  - group: ""
    resources: ["serviceaccounts/token"]

# Don't log read-only requests
- level: None
  verbs: ["get", "list", "watch"]
```

### 9. Incident Response

**Objective**: Prepare for and respond to security incidents.

**Incident Response Playbook**:

```yaml
# Security Incident Response Playbook

## Phase 1: Detection
- Monitor Falco alerts
- Review audit logs
- Check security scanning results
- Monitor anomalous network traffic

## Phase 2: Containment
- Isolate affected pods:
  kubectl label pod <pod-name> quarantine=true
  kubectl apply -f network-policy-quarantine.yaml

- Scale down affected deployments:
  kubectl scale deployment <deployment-name> --replicas=0

- Preserve evidence:
  kubectl logs <pod-name> > incident-logs.txt
  kubectl describe pod <pod-name> > incident-pod-details.txt

## Phase 3: Investigation
- Analyze logs and metrics
- Review recent deployments
- Check for unauthorized access
- Identify root cause

## Phase 4: Eradication
- Remove malicious code/containers
- Patch vulnerabilities
- Update security policies
- Rotate compromised credentials

## Phase 5: Recovery
- Deploy patched versions
- Restore from backups if needed
- Verify system integrity
- Monitor for recurrence

## Phase 6: Post-Incident
- Document incident
- Update runbooks
- Improve detection rules
- Conduct post-mortem
```

## Validation Criteria

### Container Security
- [ ] Images use specific versions (no `latest`)
- [ ] Images run as non-root user
- [ ] Multi-stage builds minimize attack surface
- [ ] Images scanned for vulnerabilities
- [ ] No secrets in images

### Kubernetes Security
- [ ] Security contexts configured on all pods
- [ ] Read-only root filesystem enabled
- [ ] Capabilities dropped
- [ ] Resource limits defined
- [ ] Pod Security Standards enforced

### Network Security
- [ ] Default deny network policies applied
- [ ] Service-specific network policies defined
- [ ] Zero-trust network segmentation
- [ ] TLS/mTLS enabled for all communication

### Access Control
- [ ] RBAC configured with least privilege
- [ ] Service accounts for all workloads
- [ ] No use of default service account
- [ ] Regular RBAC audits

### Secrets Management
- [ ] Secrets encrypted at rest
- [ ] External secrets management (Vault/AWS Secrets Manager)
- [ ] Secrets rotation automated
- [ ] No secrets in code or config files

### Compliance
- [ ] CIS Kubernetes Benchmark compliance
- [ ] Regular security scans (Trivy, Snyk)
- [ ] Runtime security monitoring (Falco)
- [ ] Audit logging enabled
- [ ] Incident response plan documented

## Anti-Patterns to Avoid

### ❌ Running as Root
```yaml
# BAD: Running as root
spec:
  containers:
  - name: app
    image: app:1.0.0

# GOOD: Running as non-root
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 1000
  containers:
  - name: app
    image: app:1.0.0
```

### ❌ No Network Policies
```yaml
# BAD: No network policies (all traffic allowed)

# GOOD: Default deny + specific allow
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
```

### ❌ Secrets in ConfigMaps
```yaml
# BAD: Secrets in ConfigMap
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  database_password: "secret123"

# GOOD: Secrets in Secret
apiVersion: v1
kind: Secret
metadata:
  name: app-secrets
type: Opaque
data:
  database_password: c2VjcmV0MTIz  # base64 encoded
```

## References

- [Kubernetes Security Best Practices](https://kubernetes.io/docs/concepts/security/)
- [CIS Kubernetes Benchmark](https://www.cisecurity.org/benchmark/kubernetes)
- [OWASP Kubernetes Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Kubernetes_Security_Cheat_Sheet.html)
- [Falco Documentation](https://falco.org/docs/)
- [Cert-Manager Documentation](https://cert-manager.io/docs/)

## Related Skills

- **CloudDeployment**: Deploying secure applications to cloud
- **InfrastructureAsCode**: Provisioning secure infrastructure
- **ObservabilitySetup**: Monitoring security events
- **IncidentResponse**: Responding to security incidents

# Security & Compliance

## Capabilities
- Container security hardening
- Kubernetes RBAC configuration
- Network policies and segmentation
- Secret management best practices
- Image vulnerability scanning
- Pod security standards
- Admission controllers
- Security auditing and compliance
- Zero-trust networking

## Analysis
Security is foundational to production cloud-native systems. This skill ensures defense-in-depth through multiple security layers: container hardening prevents privilege escalation and reduces attack surface; RBAC enforces least-privilege access control; network policies provide microsegmentation; secret management prevents credential exposure; vulnerability scanning identifies known CVEs before deployment; pod security standards enforce baseline security configurations; admission controllers validate and mutate resources at creation time; auditing provides forensic capabilities for incident response. Zero-trust principles assume breach and verify every request, eliminating implicit trust.

## Implementation Guidelines

### Container Security Hardening

#### Dockerfile Best Practices
```dockerfile
# Use minimal base images
FROM alpine:3.19 AS base

# Run as non-root user
RUN addgroup -g 1000 appuser && \
    adduser -D -u 1000 -G appuser appuser

# Install only required packages
RUN apk add --no-cache nodejs npm

# Copy application files
WORKDIR /app
COPY --chown=appuser:appuser package*.json ./
RUN npm ci --only=production

COPY --chown=appuser:appuser . .

# Drop privileges
USER appuser

# Expose port (non-privileged)
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=3s \
  CMD wget --no-verbose --tries=1 --spider http://localhost:8080/health || exit 1

# Start application
CMD ["node", "server.js"]
```

#### Pod Security Context
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: secure-app
spec:
  template:
    spec:
      # Pod-level security context
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        runAsGroup: 1000
        fsGroup: 1000
        seccompProfile:
          type: RuntimeDefault

      containers:
      - name: app
        image: myapp:1.0.0
        # Container-level security context
        securityContext:
          allowPrivilegeEscalation: false
          readOnlyRootFilesystem: true
          capabilities:
            drop:
              - ALL
            add:
              - NET_BIND_SERVICE  # Only if needed

        # Volume mounts for writable directories
        volumeMounts:
        - name: tmp
          mountPath: /tmp
        - name: cache
          mountPath: /app/cache

      volumes:
      - name: tmp
        emptyDir: {}
      - name: cache
        emptyDir: {}
```

### Kubernetes RBAC

#### Service Account with Minimal Permissions
```yaml
# Service Account
apiVersion: v1
kind: ServiceAccount
metadata:
  name: order-service-sa
  namespace: production

---
# Role (namespace-scoped)
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: order-service-role
  namespace: production
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list"]
- apiGroups: [""]
  resources: ["secrets"]
  resourceNames: ["order-service-secrets"]
  verbs: ["get"]

---
# RoleBinding
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: order-service-binding
  namespace: production
subjects:
- kind: ServiceAccount
  name: order-service-sa
  namespace: production
roleRef:
  kind: Role
  name: order-service-role
  apiGroup: rbac.authorization.k8s.io
```

### Network Policies

#### Default Deny All Traffic
```yaml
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

#### Allow Specific Service Communication
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: order-service-policy
  namespace: production
spec:
  podSelector:
    matchLabels:
      app: order-service
  policyTypes:
  - Ingress
  - Egress
  ingress:
  # Allow from API gateway
  - from:
    - podSelector:
        matchLabels:
          app: api-gateway
    ports:
    - protocol: TCP
      port: 8080
  # Allow from Prometheus
  - from:
    - namespaceSelector:
        matchLabels:
          name: monitoring
      podSelector:
        matchLabels:
          app: prometheus
    ports:
    - protocol: TCP
      port: 9090
  egress:
  # Allow DNS
  - to:
    - namespaceSelector:
        matchLabels:
          name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
  # Allow to database
  - to:
    - podSelector:
        matchLabels:
          app: postgres
    ports:
    - protocol: TCP
      port: 5432
  # Allow to Kafka
  - to:
    - podSelector:
        matchLabels:
          app: kafka
    ports:
    - protocol: TCP
      port: 9092
```

### Secret Management

#### External Secrets Operator
```yaml
# SecretStore (connects to external secret manager)
apiVersion: external-secrets.io/v1beta1
kind: SecretStore
metadata:
  name: vault-backend
  namespace: production
spec:
  provider:
    vault:
      server: "https://vault.example.com"
      path: "secret"
      version: "v2"
      auth:
        kubernetes:
          mountPath: "kubernetes"
          role: "order-service"

---
# ExternalSecret (syncs from external store)
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: order-service-secrets
  namespace: production
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: vault-backend
    kind: SecretStore
  target:
    name: order-service-secrets
    creationPolicy: Owner
  data:
  - secretKey: database-password
    remoteRef:
      key: production/order-service
      property: db_password
  - secretKey: api-key
    remoteRef:
      key: production/order-service
      property: api_key
```

#### Sealed Secrets (GitOps-friendly)
```yaml
# Encrypt secret
kubeseal --format yaml < secret.yaml > sealed-secret.yaml

# SealedSecret (safe to commit to Git)
apiVersion: bitnami.com/v1alpha1
kind: SealedSecret
metadata:
  name: order-service-secrets
  namespace: production
spec:
  encryptedData:
    database-password: AgBx8F7k...encrypted...
    api-key: AgCy9G8m...encrypted...
```

### Image Vulnerability Scanning

#### Trivy Scan in CI/CD
```yaml
- name: Run Trivy vulnerability scanner
  uses: aquasecurity/trivy-action@master
  with:
    image-ref: 'myregistry.azurecr.io/myapp:${{ github.sha }}'
    format: 'sarif'
    output: 'trivy-results.sarif'
    severity: 'CRITICAL,HIGH'
    exit-code: '1'  # Fail build on vulnerabilities

- name: Upload Trivy results
  uses: github/codeql-action/upload-sarif@v2
  with:
    sarif_file: 'trivy-results.sarif'
```

### Pod Security Standards

#### Pod Security Admission
```yaml
# Namespace labels for Pod Security Standards
apiVersion: v1
kind: Namespace
metadata:
  name: production
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

### Admission Controllers

#### OPA Gatekeeper Policy
```yaml
# Constraint Template
apiVersion: templates.gatekeeper.sh/v1
kind: ConstraintTemplate
metadata:
  name: k8srequiredlabels
spec:
  crd:
    spec:
      names:
        kind: K8sRequiredLabels
      validation:
        openAPIV3Schema:
          properties:
            labels:
              type: array
              items:
                type: string
  targets:
    - target: admission.k8s.gatekeeper.sh
      rego: |
        package k8srequiredlabels
        violation[{"msg": msg, "details": {"missing_labels": missing}}] {
          provided := {label | input.review.object.metadata.labels[label]}
          required := {label | label := input.parameters.labels[_]}
          missing := required - provided
          count(missing) > 0
          msg := sprintf("Missing required labels: %v", [missing])
        }

---
# Constraint
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sRequiredLabels
metadata:
  name: require-app-labels
spec:
  match:
    kinds:
      - apiGroups: ["apps"]
        kinds: ["Deployment"]
    namespaces:
      - production
  parameters:
    labels:
      - "app"
      - "version"
      - "owner"
```

## Production Checklist
- [ ] Containers run as non-root user
- [ ] Read-only root filesystem enabled
- [ ] Capabilities dropped (ALL) and only required added
- [ ] RBAC configured with least privilege
- [ ] Network policies enforce microsegmentation
- [ ] Secrets stored in external secret manager
- [ ] Image vulnerability scanning in CI/CD
- [ ] Pod Security Standards enforced
- [ ] Admission controllers validate resources
- [ ] Security auditing enabled
- [ ] TLS/mTLS for service-to-service communication
- [ ] Regular security audits and penetration testing
- [ ] Incident response plan documented

## Anti-Patterns to Avoid
- ❌ Running containers as root
- ❌ Privileged containers in production
- ❌ Secrets in environment variables or ConfigMaps
- ❌ No network policies (flat network)
- ❌ Overly permissive RBAC (cluster-admin everywhere)
- ❌ Ignoring vulnerability scan results
- ❌ No image signing or verification
- ❌ Hardcoded credentials in code
- ❌ No security auditing or logging
- ❌ Disabling security features for convenience

## Integration with Project Architecture

### Dapr Security
```yaml
# Enable mTLS for Dapr
apiVersion: dapr.io/v1alpha1
kind: Configuration
metadata:
  name: dapr-config
spec:
  mtls:
    enabled: true
    workloadCertTTL: "24h"
    allowedClockSkew: "15m"
```

### Zero-Trust Networking
```
All service-to-service communication:
1. Authenticated (mTLS via Dapr)
2. Authorized (RBAC + Network Policies)
3. Encrypted (TLS 1.3)
4. Audited (access logs)
```

## Compliance Frameworks
- **PCI-DSS**: Payment card data protection
- **HIPAA**: Healthcare data privacy
- **GDPR**: EU data protection
- **SOC 2**: Security and availability controls
- **ISO 27001**: Information security management

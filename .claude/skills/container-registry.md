# Container Registry Management

## Capabilities
- Image registry setup and configuration
- Image tagging and versioning strategies
- Vulnerability scanning automation
- Image signing and verification
- Registry access control
- Image retention policies
- Multi-region replication
- Cache optimization

## Analysis
Container registries are the central artifact repository for cloud-native applications, storing and distributing container images across environments. This skill establishes production-grade registry operations that ensure image security, availability, and efficient distribution. Proper tagging strategies enable version tracking and rollback capabilities. Automated vulnerability scanning identifies security issues before deployment. Image signing provides supply chain security through cryptographic verification. Access control prevents unauthorized image pulls and pushes. Retention policies manage storage costs by removing unused images. Multi-region replication reduces pull latency and provides geographic redundancy.

## Implementation Guidelines

### Registry Options

#### Cloud Provider Registries
```yaml
# AWS ECR
registry: 123456789012.dkr.ecr.us-east-1.amazonaws.com
authentication: IAM roles

# Azure ACR
registry: myregistry.azurecr.io
authentication: Service principal or managed identity

# Google GCR/Artifact Registry
registry: us-docker.pkg.dev/project-id/repo-name
authentication: Service account

# GitHub Container Registry
registry: ghcr.io
authentication: GitHub token
```

#### Self-Hosted Harbor
```yaml
# Harbor installation via Helm
helm repo add harbor https://helm.gke.io/harbor
helm install harbor harbor/harbor \
  --namespace harbor \
  --create-namespace \
  --set expose.type=ingress \
  --set expose.ingress.hosts.core=harbor.example.com \
  --set externalURL=https://harbor.example.com \
  --set persistence.enabled=true \
  --set persistence.persistentVolumeClaim.registry.size=500Gi
```

### Image Tagging Strategy

#### Semantic Versioning
```bash
# Production images
myregistry.azurecr.io/order-service:1.2.3
myregistry.azurecr.io/order-service:1.2
myregistry.azurecr.io/order-service:1
myregistry.azurecr.io/order-service:latest

# Development images
myregistry.azurecr.io/order-service:dev-abc123
myregistry.azurecr.io/order-service:pr-456
myregistry.azurecr.io/order-service:main-abc123

# Tagging strategy:
# - Use semantic versioning for releases (v1.2.3)
# - Include git commit SHA for traceability
# - Use branch name for development builds
# - Avoid using 'latest' in production
```

#### Multi-Tag Strategy
```bash
# Tag with multiple identifiers
docker tag order-service:build \
  myregistry.azurecr.io/order-service:1.2.3

docker tag order-service:build \
  myregistry.azurecr.io/order-service:1.2

docker tag order-service:build \
  myregistry.azurecr.io/order-service:sha-abc123

# Push all tags
docker push myregistry.azurecr.io/order-service --all-tags
```

### Vulnerability Scanning

#### Trivy Integration
```yaml
# GitHub Actions workflow
- name: Build image
  run: docker build -t myapp:${{ github.sha }} .

- name: Run Trivy vulnerability scanner
  uses: aquasecurity/trivy-action@master
  with:
    image-ref: 'myapp:${{ github.sha }}'
    format: 'sarif'
    output: 'trivy-results.sarif'
    severity: 'CRITICAL,HIGH'
    exit-code: '1'  # Fail build on vulnerabilities

- name: Upload Trivy results to GitHub Security
  uses: github/codeql-action/upload-sarif@v2
  if: always()
  with:
    sarif_file: 'trivy-results.sarif'
```

#### Harbor Automated Scanning
```yaml
# Harbor project configuration
apiVersion: v1
kind: ConfigMap
metadata:
  name: harbor-config
data:
  scan_on_push: "true"
  prevent_vulnerable_images: "true"
  severity_threshold: "high"
  auto_scan_schedule: "0 2 * * *"  # Daily at 2 AM
```

### Image Signing and Verification

#### Cosign (Sigstore)
```bash
# Generate key pair
cosign generate-key-pair

# Sign image
cosign sign --key cosign.key \
  myregistry.azurecr.io/order-service:1.2.3

# Verify signature
cosign verify --key cosign.pub \
  myregistry.azurecr.io/order-service:1.2.3
```

#### Kubernetes Admission Controller
```yaml
# Enforce signed images with Kyverno
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verify-image-signatures
spec:
  validationFailureAction: enforce
  rules:
  - name: verify-signature
    match:
      any:
      - resources:
          kinds:
          - Pod
    verifyImages:
    - imageReferences:
      - "myregistry.azurecr.io/*"
      attestors:
      - count: 1
        entries:
        - keys:
            publicKeys: |-
              -----BEGIN PUBLIC KEY-----
              MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE...
              -----END PUBLIC KEY-----
```

### Access Control

#### Registry Authentication
```yaml
# Kubernetes ImagePullSecret
apiVersion: v1
kind: Secret
metadata:
  name: registry-credentials
  namespace: production
type: kubernetes.io/dockerconfigjson
data:
  .dockerconfigjson: <base64-encoded-docker-config>

---
# Use in deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: order-service
spec:
  template:
    spec:
      imagePullSecrets:
      - name: registry-credentials
      containers:
      - name: order-service
        image: myregistry.azurecr.io/order-service:1.2.3
```

#### RBAC for Registry
```yaml
# Harbor RBAC
Projects:
  production:
    Members:
      - user: ci-bot
        role: developer  # Can push/pull
      - user: k8s-cluster
        role: guest      # Can only pull
    Policies:
      - prevent_vulnerable: true
      - auto_scan: true
      - content_trust: true
```

### Image Retention Policies

#### Automated Cleanup
```yaml
# Harbor retention policy
apiVersion: v1
kind: ConfigMap
metadata:
  name: harbor-retention-policy
data:
  policy: |
    # Keep last 10 tags for production images
    - selector:
        repository: "production/*"
        tag: "v*"
      action: retain
      count: 10

    # Keep images from last 30 days for dev
    - selector:
        repository: "dev/*"
      action: retain
      days: 30

    # Remove untagged images after 7 days
    - selector:
        untagged: true
      action: delete
      days: 7
```

#### Azure ACR Retention
```bash
# Set retention policy
az acr config retention update \
  --registry myregistry \
  --status enabled \
  --days 30 \
  --type UntaggedManifests
```

### Multi-Region Replication

#### Harbor Replication
```yaml
# Replicate to multiple regions
apiVersion: v1
kind: ConfigMap
metadata:
  name: harbor-replication
data:
  rules: |
    - name: replicate-to-eu
      source:
        registry: harbor-us
        namespace: production
      destination:
        registry: harbor-eu
        namespace: production
      trigger:
        type: event_based
      filters:
        - type: tag
          value: "v*"
```

#### AWS ECR Cross-Region Replication
```hcl
# Terraform configuration
resource "aws_ecr_replication_configuration" "example" {
  replication_configuration {
    rule {
      destination {
        region      = "eu-west-1"
        registry_id = aws_caller_identity.current.account_id
      }
      repository_filter {
        filter      = "production/*"
        filter_type = "PREFIX_MATCH"
      }
    }
  }
}
```

### Cache Optimization

#### Pull-Through Cache
```yaml
# Harbor pull-through cache for Docker Hub
apiVersion: v1
kind: ConfigMap
metadata:
  name: harbor-proxy-cache
data:
  registries: |
    - name: dockerhub
      url: https://registry-1.docker.io
      type: docker-hub
      credential:
        access_key: <username>
        access_secret: <password>

# Use cached images
# Instead of: docker.io/library/nginx:latest
# Use: harbor.example.com/dockerhub-proxy/library/nginx:latest
```

### CI/CD Integration

#### Build and Push Workflow
```yaml
name: Build and Push Image

on:
  push:
    branches: [main]
    tags: ['v*']

env:
  REGISTRY: myregistry.azurecr.io
  IMAGE_NAME: order-service

jobs:
  build-push:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
      security-events: write

    steps:
    - uses: actions/checkout@v4

    - name: Set up Docker Buildx
      uses: docker/setup-buildx-action@v3

    - name: Log in to registry
      uses: docker/login-action@v3
      with:
        registry: ${{ env.REGISTRY }}
        username: ${{ secrets.REGISTRY_USERNAME }}
        password: ${{ secrets.REGISTRY_PASSWORD }}

    - name: Extract metadata
      id: meta
      uses: docker/metadata-action@v5
      with:
        images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
        tags: |
          type=ref,event=branch
          type=semver,pattern={{version}}
          type=semver,pattern={{major}}.{{minor}}
          type=sha,prefix={{branch}}-

    - name: Build and push
      uses: docker/build-push-action@v5
      with:
        context: .
        push: true
        tags: ${{ steps.meta.outputs.tags }}
        labels: ${{ steps.meta.outputs.labels }}
        cache-from: type=gha
        cache-to: type=gha,mode=max

    - name: Sign image
      run: |
        cosign sign --key env://COSIGN_KEY \
          ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}@${{ steps.build.outputs.digest }}
      env:
        COSIGN_KEY: ${{ secrets.COSIGN_PRIVATE_KEY }}
        COSIGN_PASSWORD: ${{ secrets.COSIGN_PASSWORD }}

    - name: Scan image
      uses: aquasecurity/trivy-action@master
      with:
        image-ref: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}@${{ steps.build.outputs.digest }}
        format: 'sarif'
        output: 'trivy-results.sarif'

    - name: Upload scan results
      uses: github/codeql-action/upload-sarif@v2
      with:
        sarif_file: 'trivy-results.sarif'
```

## Production Checklist
- [ ] Container registry deployed and accessible
- [ ] Image tagging strategy defined and documented
- [ ] Automated vulnerability scanning configured
- [ ] Image signing implemented for production images
- [ ] Registry access control configured (RBAC)
- [ ] ImagePullSecrets created for Kubernetes
- [ ] Retention policies configured to manage storage costs
- [ ] Multi-region replication enabled for HA
- [ ] Pull-through cache configured for external registries
- [ ] CI/CD pipeline integrated with registry
- [ ] Monitoring and alerting for registry health
- [ ] Backup strategy for registry data

## Anti-Patterns to Avoid
- ❌ Using 'latest' tag in production (unpredictable)
- ❌ No vulnerability scanning (security risk)
- ❌ Unsigned images (supply chain risk)
- ❌ Public registry access (security risk)
- ❌ No retention policy (storage costs spiral)
- ❌ Single-region registry (availability risk)
- ❌ Hardcoded credentials in code (security risk)
- ❌ No image verification in Kubernetes (untrusted images)
- ❌ Ignoring scan results (deploying vulnerable images)
- ❌ No registry backup (data loss risk)

## Integration with Project Architecture

### Registry Structure
```
myregistry.azurecr.io/
├── production/
│   ├── order-service:1.2.3
│   ├── user-service:2.1.0
│   └── payment-service:1.5.2
├── staging/
│   ├── order-service:1.2.3-rc1
│   └── user-service:2.1.0-beta
└── dev/
    ├── order-service:main-abc123
    └── user-service:feature-xyz-def456
```

### Kubernetes Integration
```yaml
# Deployment references specific image version
apiVersion: apps/v1
kind: Deployment
metadata:
  name: order-service
spec:
  template:
    spec:
      imagePullSecrets:
      - name: registry-credentials
      containers:
      - name: order-service
        image: myregistry.azurecr.io/production/order-service:1.2.3
        imagePullPolicy: IfNotPresent  # Use cached image if available
```

### Cost Optimization
- **Storage**: Use retention policies, compress layers
- **Bandwidth**: Multi-region replication, pull-through cache
- **Scanning**: Scan on push, not on every pull
- **Cleanup**: Automated removal of old/unused images

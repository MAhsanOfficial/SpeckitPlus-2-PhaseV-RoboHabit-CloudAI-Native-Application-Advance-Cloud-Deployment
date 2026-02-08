# CI/CD Pipeline Automation

## Capabilities
- GitHub Actions workflow design
- Multi-stage build pipelines
- Automated testing integration
- Container image building and scanning
- Helm chart deployment automation
- Environment promotion strategies
- Rollback mechanisms
- Secret management in pipelines
- Performance and security testing

## Analysis
CI/CD automation ensures consistent, reliable, and rapid software delivery from code commit to production deployment. This skill establishes automated pipelines that build, test, scan, and deploy applications with minimal manual intervention. Multi-stage pipelines separate concerns (build, test, deploy) enabling parallel execution and faster feedback. Automated testing catches regressions early, reducing production incidents. Container scanning identifies vulnerabilities before deployment. Helm-based deployments provide declarative, version-controlled infrastructure changes. Environment promotion (dev → staging → production) with automated gates ensures quality. Rollback capabilities enable rapid recovery from failed deployments. Proper secret management prevents credential exposure in pipeline logs or code.

## Implementation Guidelines

### GitHub Actions Workflow Structure

#### Complete CI/CD Pipeline
```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  # Stage 1: Build and Test
  build-and-test:
    runs-on: ubuntu-latest
    steps:
    - name: Checkout code
      uses: actions/checkout@v4

    - name: Set up Node.js
      uses: actions/setup-node@v4
      with:
        node-version: '20'
        cache: 'npm'

    - name: Install dependencies
      run: npm ci

    - name: Run linter
      run: npm run lint

    - name: Run unit tests
      run: npm test -- --coverage

    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        files: ./coverage/lcov.info

  # Stage 2: Build Docker Image
  build-image:
    needs: build-and-test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    outputs:
      image-tag: ${{ steps.meta.outputs.tags }}
    steps:
    - name: Checkout code
      uses: actions/checkout@v4

    - name: Set up Docker Buildx
      uses: docker/setup-buildx-action@v3

    - name: Log in to Container Registry
      uses: docker/login-action@v3
      with:
        registry: ${{ env.REGISTRY }}
        username: ${{ github.actor }}
        password: ${{ secrets.GITHUB_TOKEN }}

    - name: Extract metadata
      id: meta
      uses: docker/metadata-action@v5
      with:
        images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
        tags: |
          type=ref,event=branch
          type=ref,event=pr
          type=semver,pattern={{version}}
          type=sha,prefix={{branch}}-

    - name: Build and push image
      uses: docker/build-push-action@v5
      with:
        context: .
        push: true
        tags: ${{ steps.meta.outputs.tags }}
        labels: ${{ steps.meta.outputs.labels }}
        cache-from: type=gha
        cache-to: type=gha,mode=max

  # Stage 3: Security Scanning
  security-scan:
    needs: build-image
    runs-on: ubuntu-latest
    steps:
    - name: Run Trivy vulnerability scanner
      uses: aquasecurity/trivy-action@master
      with:
        image-ref: ${{ needs.build-image.outputs.image-tag }}
        format: 'sarif'
        output: 'trivy-results.sarif'

    - name: Upload Trivy results to GitHub Security
      uses: github/codeql-action/upload-sarif@v2
      with:
        sarif_file: 'trivy-results.sarif'

  # Stage 4: Deploy to Staging
  deploy-staging:
    needs: [build-image, security-scan]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/develop'
    environment:
      name: staging
      url: https://staging.example.com
    steps:
    - name: Checkout code
      uses: actions/checkout@v4

    - name: Set up kubectl
      uses: azure/setup-kubectl@v3

    - name: Set up Helm
      uses: azure/setup-helm@v3

    - name: Configure kubeconfig
      run: |
        echo "${{ secrets.KUBECONFIG_STAGING }}" | base64 -d > kubeconfig
        export KUBECONFIG=./kubeconfig

    - name: Deploy with Helm
      run: |
        helm upgrade --install myapp ./charts/myapp \
          -f ./charts/myapp/values-staging.yaml \
          --set image.tag=${{ needs.build-image.outputs.image-tag }} \
          --namespace staging \
          --create-namespace \
          --atomic \
          --timeout 5m

    - name: Run smoke tests
      run: |
        kubectl wait --for=condition=ready pod -l app=myapp -n staging --timeout=300s
        curl -f https://staging.example.com/health || exit 1

  # Stage 5: Deploy to Production
  deploy-production:
    needs: [build-image, deploy-staging]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    environment:
      name: production
      url: https://example.com
    steps:
    - name: Checkout code
      uses: actions/checkout@v4

    - name: Set up kubectl
      uses: azure/setup-kubectl@v3

    - name: Set up Helm
      uses: azure/setup-helm@v3

    - name: Configure kubeconfig
      run: |
        echo "${{ secrets.KUBECONFIG_PRODUCTION }}" | base64 -d > kubeconfig
        export KUBECONFIG=./kubeconfig

    - name: Deploy with Helm
      run: |
        helm upgrade --install myapp ./charts/myapp \
          -f ./charts/myapp/values-prod.yaml \
          --set image.tag=${{ needs.build-image.outputs.image-tag }} \
          --namespace production \
          --create-namespace \
          --atomic \
          --timeout 10m

    - name: Run smoke tests
      run: |
        kubectl wait --for=condition=ready pod -l app=myapp -n production --timeout=600s
        curl -f https://example.com/health || exit 1

    - name: Notify deployment
      uses: 8398a7/action-slack@v3
      with:
        status: ${{ job.status }}
        text: 'Production deployment completed'
        webhook_url: ${{ secrets.SLACK_WEBHOOK }}
```

### Multi-Service Monorepo Pipeline

```yaml
name: Monorepo CI/CD

on:
  push:
    branches: [main]

jobs:
  detect-changes:
    runs-on: ubuntu-latest
    outputs:
      frontend: ${{ steps.filter.outputs.frontend }}
      backend: ${{ steps.filter.outputs.backend }}
    steps:
    - uses: actions/checkout@v4
    - uses: dorny/paths-filter@v2
      id: filter
      with:
        filters: |
          frontend:
            - 'frontend/**'
          backend:
            - 'backend/**'

  build-frontend:
    needs: detect-changes
    if: needs.detect-changes.outputs.frontend == 'true'
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    - name: Build frontend
      run: |
        cd frontend
        npm ci
        npm run build
        docker build -t frontend:${{ github.sha }} .

  build-backend:
    needs: detect-changes
    if: needs.detect-changes.outputs.backend == 'true'
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    - name: Build backend
      run: |
        cd backend
        pip install -r requirements.txt
        pytest
        docker build -t backend:${{ github.sha }} .
```

### Rollback Workflow

```yaml
name: Rollback Deployment

on:
  workflow_dispatch:
    inputs:
      environment:
        description: 'Environment to rollback'
        required: true
        type: choice
        options:
          - staging
          - production
      revision:
        description: 'Helm revision to rollback to (leave empty for previous)'
        required: false

jobs:
  rollback:
    runs-on: ubuntu-latest
    environment: ${{ inputs.environment }}
    steps:
    - name: Set up Helm
      uses: azure/setup-helm@v3

    - name: Configure kubeconfig
      run: |
        echo "${{ secrets.KUBECONFIG }}" | base64 -d > kubeconfig
        export KUBECONFIG=./kubeconfig

    - name: Rollback deployment
      run: |
        if [ -z "${{ inputs.revision }}" ]; then
          helm rollback myapp -n ${{ inputs.environment }}
        else
          helm rollback myapp ${{ inputs.revision }} -n ${{ inputs.environment }}
        fi

    - name: Verify rollback
      run: |
        kubectl wait --for=condition=ready pod -l app=myapp \
          -n ${{ inputs.environment }} --timeout=300s
```

## Production Checklist
- [ ] CI pipeline runs on every commit
- [ ] Automated tests (unit, integration, e2e)
- [ ] Code coverage reporting
- [ ] Linting and code quality checks
- [ ] Container image vulnerability scanning
- [ ] Multi-stage builds for optimization
- [ ] Helm chart linting and validation
- [ ] Staging deployment automated
- [ ] Production deployment requires approval
- [ ] Smoke tests after deployment
- [ ] Rollback workflow available
- [ ] Secrets stored in GitHub Secrets
- [ ] Notifications on deployment success/failure
- [ ] Deployment metrics tracked

## Anti-Patterns to Avoid
- ❌ No automated testing (manual QA bottleneck)
- ❌ Secrets in code or logs (security risk)
- ❌ Direct production deployment (no staging validation)
- ❌ No rollback capability (risky deployments)
- ❌ Manual deployment steps (inconsistency)
- ❌ No vulnerability scanning (security debt)
- ❌ Ignoring failed tests (quality degradation)
- ❌ No deployment notifications (poor visibility)
- ❌ Long-running pipelines (slow feedback)
- ❌ No caching (wasted resources)

## Integration with Project Architecture

### Pipeline Flow
```
Code Push → GitHub Actions
    ↓
Build & Test (parallel)
    ↓
Build Docker Images
    ↓
Security Scan (Trivy)
    ↓
Deploy to Staging (auto)
    ↓
Smoke Tests
    ↓
Deploy to Production (manual approval)
    ↓
Smoke Tests
    ↓
Notify Team
```

### Secret Management
```yaml
# GitHub Secrets (encrypted)
KUBECONFIG_STAGING
KUBECONFIG_PRODUCTION
REGISTRY_USERNAME
REGISTRY_PASSWORD
SLACK_WEBHOOK
DATABASE_PASSWORD
```

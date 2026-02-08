# Skill: Cloud Deployment

**Domain**: Cloud Infrastructure & DevOps
**Complexity**: Expert
**Prerequisites**: Kubernetes, Helm, CI/CD, Cloud platforms (AWS/GCP/Azure)
**Related Skills**: HelmChartDesign, ObservabilitySetup, InfrastructureAsCode

## Description

Cloud Deployment is the discipline of deploying containerized applications to managed Kubernetes services in cloud environments. This skill encompasses cloud provider selection, managed service configuration, CI/CD pipeline design, GitOps workflows, and production deployment best practices.

## Core Capabilities

### 1. Cloud Provider Selection

**Objective**: Choose the right cloud provider and managed Kubernetes service.

**Provider Comparison Matrix**:

| Feature | AWS EKS | GCP GKE | Azure AKS | DigitalOcean DOKS |
|---------|---------|---------|-----------|-------------------|
| **Kubernetes Version** | Latest - 2 | Latest | Latest - 1 | Latest - 1 |
| **Auto-scaling** | Cluster Autoscaler | GKE Autopilot | Cluster Autoscaler | Cluster Autoscaler |
| **Networking** | VPC CNI | GKE Native | Azure CNI | Cilium |
| **Load Balancer** | ALB/NLB | Cloud Load Balancing | Azure Load Balancer | DigitalOcean LB |
| **Storage** | EBS, EFS | Persistent Disk | Azure Disk | Block Storage |
| **Monitoring** | CloudWatch | Cloud Monitoring | Azure Monitor | Built-in |
| **Cost** | $$$ | $$$ | $$ | $ |
| **Ease of Use** | Medium | High | Medium | High |

**Decision Criteria**:

```yaml
# Cloud Provider Decision Matrix
criteria:
  cost:
    weight: 30%
    factors:
      - Compute costs
      - Storage costs
      - Network egress costs
      - Support costs

  features:
    weight: 25%
    factors:
      - Managed services availability
      - Kubernetes version support
      - Auto-scaling capabilities
      - Networking features

  ease_of_use:
    weight: 20%
    factors:
      - Setup complexity
      - Management overhead
      - Documentation quality
      - Community support

  performance:
    weight: 15%
    factors:
      - Network latency
      - Storage performance
      - Compute performance
      - Global availability

  compliance:
    weight: 10%
    factors:
      - Certifications (SOC2, HIPAA, etc.)
      - Data residency
      - Security features
      - Audit capabilities
```

### 2. Managed Kubernetes Setup

**Objective**: Provision and configure managed Kubernetes clusters.

**AWS EKS Setup**:

```bash
# Install eksctl
curl --silent --location "https://github.com/weaveworks/eksctl/releases/latest/download/eksctl_$(uname -s)_amd64.tar.gz" | tar xz -C /tmp
sudo mv /tmp/eksctl /usr/local/bin

# Create EKS cluster
eksctl create cluster \
  --name habit-tracker-prod \
  --region us-west-2 \
  --version 1.28 \
  --nodegroup-name standard-workers \
  --node-type t3.medium \
  --nodes 3 \
  --nodes-min 2 \
  --nodes-max 10 \
  --managed \
  --with-oidc \
  --ssh-access \
  --ssh-public-key my-key \
  --enable-ssm

# Configure kubectl
aws eks update-kubeconfig --region us-west-2 --name habit-tracker-prod

# Verify cluster
kubectl get nodes
kubectl get pods --all-namespaces
```

**EKS Cluster Configuration** (eksctl YAML):

```yaml
# eks-cluster.yaml
apiVersion: eksctl.io/v1alpha5
kind: ClusterConfig

metadata:
  name: habit-tracker-prod
  region: us-west-2
  version: "1.28"

iam:
  withOIDC: true
  serviceAccounts:
  - metadata:
      name: dapr-operator
      namespace: dapr-system
    attachPolicyARNs:
    - arn:aws:iam::aws:policy/AmazonEKSWorkerNodePolicy
    - arn:aws:iam::aws:policy/AmazonEKS_CNI_Policy

vpc:
  cidr: 10.0.0.0/16
  nat:
    gateway: Single
  clusterEndpoints:
    publicAccess: true
    privateAccess: true

managedNodeGroups:
- name: standard-workers
  instanceType: t3.medium
  desiredCapacity: 3
  minSize: 2
  maxSize: 10
  volumeSize: 50
  volumeType: gp3
  labels:
    role: worker
    environment: production
  tags:
    nodegroup-role: worker
  iam:
    withAddonPolicies:
      autoScaler: true
      cloudWatch: true
      ebs: true
      efs: true
      albIngress: true

- name: high-memory-workers
  instanceType: r5.large
  desiredCapacity: 2
  minSize: 1
  maxSize: 5
  volumeSize: 100
  labels:
    role: analytics
    environment: production
  taints:
  - key: workload
    value: analytics
    effect: NoSchedule

addons:
- name: vpc-cni
  version: latest
- name: coredns
  version: latest
- name: kube-proxy
  version: latest
- name: aws-ebs-csi-driver
  version: latest

cloudWatch:
  clusterLogging:
    enableTypes:
    - api
    - audit
    - authenticator
    - controllerManager
    - scheduler
```

**GCP GKE Setup**:

```bash
# Install gcloud CLI
curl https://sdk.cloud.google.com | bash
exec -l $SHELL
gcloud init

# Create GKE cluster
gcloud container clusters create habit-tracker-prod \
  --region us-central1 \
  --cluster-version 1.28 \
  --machine-type n1-standard-2 \
  --num-nodes 3 \
  --min-nodes 2 \
  --max-nodes 10 \
  --enable-autoscaling \
  --enable-autorepair \
  --enable-autoupgrade \
  --enable-stackdriver-kubernetes \
  --enable-ip-alias \
  --network "default" \
  --subnetwork "default" \
  --addons HorizontalPodAutoscaling,HttpLoadBalancing,GcePersistentDiskCsiDriver

# Configure kubectl
gcloud container clusters get-credentials habit-tracker-prod --region us-central1

# Verify cluster
kubectl get nodes
```

**Azure AKS Setup**:

```bash
# Install Azure CLI
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash
az login

# Create resource group
az group create --name habit-tracker-rg --location eastus

# Create AKS cluster
az aks create \
  --resource-group habit-tracker-rg \
  --name habit-tracker-prod \
  --kubernetes-version 1.28 \
  --node-count 3 \
  --min-count 2 \
  --max-count 10 \
  --enable-cluster-autoscaler \
  --node-vm-size Standard_D2s_v3 \
  --enable-addons monitoring \
  --generate-ssh-keys

# Configure kubectl
az aks get-credentials --resource-group habit-tracker-rg --name habit-tracker-prod

# Verify cluster
kubectl get nodes
```

### 3. CI/CD Pipeline Design

**Objective**: Automate build, test, and deployment workflows.

**GitHub Actions Workflow**:

```yaml
# .github/workflows/deploy-production.yml
name: Deploy to Production

on:
  push:
    branches:
      - main
    tags:
      - 'v*'

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  build-and-push:
    name: Build and Push Docker Images
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write

    strategy:
      matrix:
        service:
          - habit-service
          - analytics-service
          - notification-service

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
        images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}/${{ matrix.service }}
        tags: |
          type=ref,event=branch
          type=ref,event=pr
          type=semver,pattern={{version}}
          type=semver,pattern={{major}}.{{minor}}
          type=sha,prefix={{branch}}-

    - name: Build and push
      uses: docker/build-push-action@v5
      with:
        context: ./services/${{ matrix.service }}
        push: true
        tags: ${{ steps.meta.outputs.tags }}
        labels: ${{ steps.meta.outputs.labels }}
        cache-from: type=gha
        cache-to: type=gha,mode=max

  test:
    name: Run Tests
    runs-on: ubuntu-latest
    needs: build-and-push

    steps:
    - name: Checkout code
      uses: actions/checkout@v4

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Install dependencies
      run: |
        pip install -r requirements-test.txt

    - name: Run unit tests
      run: |
        pytest tests/unit --cov --cov-report=xml

    - name: Run integration tests
      run: |
        pytest tests/integration

    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        files: ./coverage.xml

  deploy:
    name: Deploy to Production
    runs-on: ubuntu-latest
    needs: test
    if: github.ref == 'refs/heads/main' || startsWith(github.ref, 'refs/tags/v')

    steps:
    - name: Checkout code
      uses: actions/checkout@v4

    - name: Configure AWS credentials
      uses: aws-actions/configure-aws-credentials@v4
      with:
        aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
        aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
        aws-region: us-west-2

    - name: Update kubeconfig
      run: |
        aws eks update-kubeconfig --region us-west-2 --name habit-tracker-prod

    - name: Install Helm
      uses: azure/setup-helm@v3
      with:
        version: '3.12.0'

    - name: Deploy with Helm
      run: |
        helm upgrade --install habit-tracker ./helm/habit-tracker \
          --namespace production \
          --create-namespace \
          --values helm/habit-tracker/values-production.yaml \
          --set habitService.image.tag=${{ github.sha }} \
          --set analyticsService.image.tag=${{ github.sha }} \
          --set notificationService.image.tag=${{ github.sha }} \
          --wait \
          --timeout 10m

    - name: Verify deployment
      run: |
        kubectl rollout status deployment/habit-service -n production
        kubectl rollout status deployment/analytics-service -n production
        kubectl rollout status deployment/notification-service -n production

    - name: Run smoke tests
      run: |
        kubectl run smoke-test \
          --image=curlimages/curl:latest \
          --restart=Never \
          --rm -i \
          --namespace production \
          -- curl -f http://habit-service:8000/health

  notify:
    name: Notify Deployment
    runs-on: ubuntu-latest
    needs: deploy
    if: always()

    steps:
    - name: Slack notification
      uses: 8398a7/action-slack@v3
      with:
        status: ${{ job.status }}
        text: |
          Deployment to production: ${{ job.status }}
          Commit: ${{ github.sha }}
          Author: ${{ github.actor }}
        webhook_url: ${{ secrets.SLACK_WEBHOOK }}
```

### 4. GitOps with ArgoCD

**Objective**: Implement declarative, Git-based deployment workflows.

**ArgoCD Installation**:

```bash
# Install ArgoCD
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# Expose ArgoCD server
kubectl patch svc argocd-server -n argocd -p '{"spec": {"type": "LoadBalancer"}}'

# Get admin password
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d

# Login to ArgoCD
argocd login <ARGOCD_SERVER>
argocd account update-password
```

**ArgoCD Application**:

```yaml
# argocd/habit-tracker-app.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: habit-tracker-production
  namespace: argocd
spec:
  project: default

  source:
    repoURL: https://github.com/your-org/habit-tracker
    targetRevision: main
    path: helm/habit-tracker
    helm:
      valueFiles:
      - values-production.yaml
      parameters:
      - name: habitService.image.tag
        value: "1.0.0"
      - name: analyticsService.image.tag
        value: "1.0.0"

  destination:
    server: https://kubernetes.default.svc
    namespace: production

  syncPolicy:
    automated:
      prune: true
      selfHeal: true
      allowEmpty: false
    syncOptions:
    - CreateNamespace=true
    - PruneLast=true
    retry:
      limit: 5
      backoff:
        duration: 5s
        factor: 2
        maxDuration: 3m

  ignoreDifferences:
  - group: apps
    kind: Deployment
    jsonPointers:
    - /spec/replicas  # Ignore HPA-managed replicas
```

### 5. Production Deployment Checklist

**Objective**: Ensure production-ready deployments.

**Pre-Deployment Checklist**:

```yaml
# Pre-Deployment Checklist
infrastructure:
  - [ ] Kubernetes cluster provisioned
  - [ ] Node pools configured with appropriate sizes
  - [ ] Auto-scaling enabled
  - [ ] Persistent volumes configured
  - [ ] Load balancers configured
  - [ ] DNS records created
  - [ ] SSL certificates provisioned

security:
  - [ ] RBAC policies configured
  - [ ] Network policies applied
  - [ ] Pod security policies enabled
  - [ ] Secrets encrypted at rest
  - [ ] Image scanning enabled
  - [ ] Vulnerability scanning configured

observability:
  - [ ] Prometheus installed and configured
  - [ ] Grafana dashboards created
  - [ ] Alerting rules configured
  - [ ] Log aggregation setup (ELK/Loki)
  - [ ] Distributed tracing enabled (Jaeger)
  - [ ] APM configured (if applicable)

application:
  - [ ] Resource limits defined
  - [ ] Health checks configured
  - [ ] Readiness probes configured
  - [ ] Liveness probes configured
  - [ ] HPA configured
  - [ ] PDB configured
  - [ ] ConfigMaps created
  - [ ] Secrets created

dapr:
  - [ ] Dapr installed on cluster
  - [ ] Dapr components configured
  - [ ] Pub/Sub component tested
  - [ ] State store component tested
  - [ ] Service invocation tested
  - [ ] Dapr dashboard accessible

data:
  - [ ] Database provisioned
  - [ ] Database backups configured
  - [ ] Redis/cache provisioned
  - [ ] Kafka/Redpanda provisioned
  - [ ] Data migration scripts tested

ci_cd:
  - [ ] CI/CD pipeline configured
  - [ ] Automated tests passing
  - [ ] Docker images built and pushed
  - [ ] Helm charts validated
  - [ ] Deployment automation tested

disaster_recovery:
  - [ ] Backup strategy defined
  - [ ] Restore procedures documented
  - [ ] Disaster recovery plan created
  - [ ] Failover tested
  - [ ] RTO/RPO defined
```

**Post-Deployment Validation**:

```bash
#!/bin/bash
# post-deployment-validation.sh

set -e

echo "=== Post-Deployment Validation ==="

# 1. Check pod status
echo "Checking pod status..."
kubectl get pods -n production
kubectl wait --for=condition=ready pod -l app=habit-service -n production --timeout=300s

# 2. Check service endpoints
echo "Checking service endpoints..."
kubectl get svc -n production

# 3. Check ingress
echo "Checking ingress..."
kubectl get ingress -n production

# 4. Health checks
echo "Running health checks..."
HABIT_SERVICE_URL=$(kubectl get svc habit-service -n production -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
curl -f http://${HABIT_SERVICE_URL}:8000/health || exit 1

# 5. Check Dapr sidecars
echo "Checking Dapr sidecars..."
kubectl get pods -n production -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.spec.containers[*].name}{"\n"}{end}' | grep daprd

# 6. Check metrics
echo "Checking Prometheus metrics..."
kubectl port-forward -n monitoring svc/prometheus 9090:9090 &
sleep 5
curl -f http://localhost:9090/-/healthy || exit 1
pkill -f "port-forward.*prometheus"

# 7. Check logs
echo "Checking application logs..."
kubectl logs -n production -l app=habit-service --tail=50

# 8. Run smoke tests
echo "Running smoke tests..."
kubectl run smoke-test \
  --image=curlimages/curl:latest \
  --restart=Never \
  --rm -i \
  --namespace production \
  -- curl -f http://habit-service:8000/api/health

echo "=== Validation Complete ==="
```

### 6. Blue-Green Deployment

**Objective**: Zero-downtime deployments with instant rollback capability.

**Blue-Green Deployment Strategy**:

```yaml
# Blue deployment (current production)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: habit-service-blue
  namespace: production
  labels:
    app: habit-service
    version: blue
spec:
  replicas: 3
  selector:
    matchLabels:
      app: habit-service
      version: blue
  template:
    metadata:
      labels:
        app: habit-service
        version: blue
    spec:
      containers:
      - name: habit-service
        image: habit-service:1.0.0
        ports:
        - containerPort: 8000

---
# Green deployment (new version)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: habit-service-green
  namespace: production
  labels:
    app: habit-service
    version: green
spec:
  replicas: 3
  selector:
    matchLabels:
      app: habit-service
      version: green
  template:
    metadata:
      labels:
        app: habit-service
        version: green
    spec:
      containers:
      - name: habit-service
        image: habit-service:1.1.0  # New version
        ports:
        - containerPort: 8000

---
# Service (initially points to blue)
apiVersion: v1
kind: Service
metadata:
  name: habit-service
  namespace: production
spec:
  selector:
    app: habit-service
    version: blue  # Switch to green after validation
  ports:
  - port: 8000
    targetPort: 8000
```

**Blue-Green Deployment Script**:

```bash
#!/bin/bash
# blue-green-deploy.sh

set -e

NAMESPACE="production"
SERVICE="habit-service"
NEW_VERSION="1.1.0"

echo "=== Blue-Green Deployment ==="

# 1. Deploy green (new version)
echo "Deploying green version..."
kubectl apply -f k8s/habit-service-green.yaml

# 2. Wait for green to be ready
echo "Waiting for green deployment..."
kubectl wait --for=condition=available deployment/${SERVICE}-green -n ${NAMESPACE} --timeout=300s

# 3. Run smoke tests on green
echo "Running smoke tests on green..."
GREEN_POD=$(kubectl get pod -n ${NAMESPACE} -l app=${SERVICE},version=green -o jsonpath='{.items[0].metadata.name}')
kubectl exec -n ${NAMESPACE} ${GREEN_POD} -- curl -f http://localhost:8000/health

# 4. Switch traffic to green
echo "Switching traffic to green..."
kubectl patch svc ${SERVICE} -n ${NAMESPACE} -p '{"spec":{"selector":{"version":"green"}}}'

# 5. Monitor for issues
echo "Monitoring for 5 minutes..."
sleep 300

# 6. Check error rates
ERROR_RATE=$(kubectl logs -n ${NAMESPACE} -l app=${SERVICE},version=green --tail=1000 | grep -c "ERROR" || echo "0")
if [ ${ERROR_RATE} -gt 10 ]; then
  echo "High error rate detected! Rolling back..."
  kubectl patch svc ${SERVICE} -n ${NAMESPACE} -p '{"spec":{"selector":{"version":"blue"}}}'
  exit 1
fi

# 7. Scale down blue
echo "Scaling down blue deployment..."
kubectl scale deployment/${SERVICE}-blue -n ${NAMESPACE} --replicas=0

echo "=== Deployment Complete ==="
```

## Validation Criteria

### Cloud Provider Setup
- [ ] Managed Kubernetes cluster provisioned
- [ ] Node pools configured appropriately
- [ ] Auto-scaling enabled
- [ ] Networking configured (VPC, subnets)
- [ ] IAM roles and policies configured
- [ ] Cost monitoring enabled

### CI/CD Pipeline
- [ ] Automated build pipeline configured
- [ ] Automated tests run on every commit
- [ ] Docker images built and pushed automatically
- [ ] Helm charts validated before deployment
- [ ] Deployment automation tested
- [ ] Rollback procedures documented

### GitOps
- [ ] ArgoCD installed and configured
- [ ] Git repository as single source of truth
- [ ] Automated sync enabled
- [ ] Self-healing enabled
- [ ] Drift detection configured

### Production Readiness
- [ ] All pre-deployment checklist items completed
- [ ] Post-deployment validation passed
- [ ] Health checks passing
- [ ] Monitoring and alerting configured
- [ ] Disaster recovery plan documented

### Deployment Strategy
- [ ] Zero-downtime deployment strategy chosen
- [ ] Rollback procedures tested
- [ ] Canary or blue-green deployment configured
- [ ] Traffic shifting validated

## Anti-Patterns to Avoid

### ❌ Manual Deployments
```bash
# BAD: Manual kubectl apply
kubectl apply -f deployment.yaml

# GOOD: Automated via CI/CD
# Deployment triggered by git push
```

### ❌ No Rollback Plan
```bash
# BAD: Deploy without rollback capability
helm upgrade habit-tracker ./helm/habit-tracker

# GOOD: Deploy with rollback capability
helm upgrade habit-tracker ./helm/habit-tracker --atomic --timeout 10m
# If deployment fails, automatically rolls back
```

### ❌ Hardcoded Secrets
```yaml
# BAD: Secrets in values.yaml
database:
  password: "my-secret-password"

# GOOD: Secrets from external source
database:
  password:
    valueFrom:
      secretKeyRef:
        name: database-credentials
        key: password
```

## References

- [AWS EKS Best Practices](https://aws.github.io/aws-eks-best-practices/)
- [GKE Best Practices](https://cloud.google.com/kubernetes-engine/docs/best-practices)
- [Azure AKS Best Practices](https://learn.microsoft.com/en-us/azure/aks/best-practices)
- [ArgoCD Documentation](https://argo-cd.readthedocs.io/)
- [GitOps Principles](https://opengitops.dev/)

## Related Skills

- **HelmChartDesign**: Creating Helm charts for cloud deployment
- **ObservabilitySetup**: Monitoring cloud deployments
- **InfrastructureAsCode**: Managing cloud infrastructure
- **SecurityHardening**: Securing cloud deployments

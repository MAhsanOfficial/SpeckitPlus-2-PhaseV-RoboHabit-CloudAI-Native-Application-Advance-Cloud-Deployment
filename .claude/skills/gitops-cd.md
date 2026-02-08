# GitOps Workflow & Continuous Deployment

## Capabilities
- GitOps principles and practices
- ArgoCD/Flux deployment automation
- Git as single source of truth
- Declarative infrastructure management
- Automated sync and drift detection
- Progressive delivery strategies
- Rollback and version control

## Analysis
GitOps revolutionizes deployment workflows by treating Git as the single source of truth for infrastructure and application state. This skill establishes GitOps practices that enable declarative, version-controlled, and auditable deployments. ArgoCD and Flux continuously monitor Git repositories and automatically sync desired state to Kubernetes clusters. Every change is tracked in Git history, providing complete audit trails and easy rollbacks. Drift detection identifies manual changes that deviate from declared state. Progressive delivery strategies enable safe production rollouts. GitOps eliminates manual kubectl commands, reducing human error and improving security through pull-based deployments.

## Implementation Guidelines

### GitOps Repository Structure

#### Monorepo Layout
```
gitops-repo/
├── apps/
│   ├── order-service/
│   │   ├── base/
│   │   │   ├── kustomization.yaml
│   │   │   ├── deployment.yaml
│   │   │   └── service.yaml
│   │   ├── overlays/
│   │   │   ├── dev/
│   │   │   ├── staging/
│   │   │   └── production/
│   ├── user-service/
│   └── payment-service/
├── infrastructure/
│   ├── namespaces/
│   ├── ingress/
│   ├── monitoring/
│   └── dapr/
└── clusters/
    ├── dev-cluster/
    ├── staging-cluster/
    └── production-cluster/
```

### ArgoCD Setup

#### Install ArgoCD
```bash
# Install ArgoCD
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# Access ArgoCD UI
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

#### ArgoCD Application Definition
```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: order-service
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/myorg/gitops-repo
    targetRevision: main
    path: apps/order-service/overlays/production
  destination:
    server: https://kubernetes.default.svc
    namespace: production
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    retry:
      limit: 5
      backoff:
        duration: 5s
        factor: 2
        maxDuration: 3m
```

### Kustomize for Environment Management

#### Base Configuration
```yaml
# apps/order-service/base/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

resources:
- deployment.yaml
- service.yaml
- configmap.yaml

commonLabels:
  app: order-service
  managed-by: argocd
```

#### Environment Overlays
```yaml
# apps/order-service/overlays/production/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

bases:
- ../../base

replicas:
- name: order-service
  count: 5

images:
- name: order-service
  newTag: v1.2.3

patchesStrategicMerge:
- resources.yaml
```

### Progressive Delivery

#### Canary Deployment
```yaml
apiVersion: flagger.app/v1beta1
kind: Canary
metadata:
  name: order-service
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: order-service
  service:
    port: 8080
  analysis:
    interval: 1m
    threshold: 5
    maxWeight: 50
    stepWeight: 10
    metrics:
    - name: request-success-rate
      thresholdRange:
        min: 99
      interval: 1m
```

### Secrets Management

#### Sealed Secrets
```bash
# Seal a secret
kubectl create secret generic db-credentials \
  --from-literal=username=admin \
  --from-literal=password=secret123 \
  --dry-run=client -o yaml | \
  kubeseal -o yaml > sealed-secret.yaml
```

### Rollback Strategies

#### Git-Based Rollback
```bash
# Rollback by reverting Git commit
git revert HEAD
git push origin main

# ArgoCD automatically syncs the rollback
```

## Production Checklist
- [ ] GitOps tool deployed (ArgoCD or Flux)
- [ ] Git repository structure organized
- [ ] All applications defined as ArgoCD/Flux resources
- [ ] Automated sync enabled for non-production
- [ ] Manual approval required for production
- [ ] Secrets management solution integrated
- [ ] Drift detection configured
- [ ] Progressive delivery configured
- [ ] Rollback procedures tested
- [ ] CI pipeline validates manifests

## Anti-Patterns to Avoid
- ❌ Manual kubectl apply (bypasses GitOps)
- ❌ Secrets in Git (security risk)
- ❌ No environment separation
- ❌ Direct cluster access for developers
- ❌ No drift detection
- ❌ Automated sync to production without approval
- ❌ No rollback testing
- ❌ Ignoring sync failures

## Integration with Project Architecture

### GitOps Workflow
```
Developer → Git Commit → Pull Request → Review → Merge
                                                    ↓
                                            ArgoCD Detects Change
                                                    ↓
                                            Sync to Kubernetes
                                                    ↓
                                            Deployment Complete
```

### Multi-Cluster Management
```yaml
# ArgoCD ApplicationSet for multi-cluster
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: order-service-all-clusters
spec:
  generators:
  - list:
      elements:
      - cluster: dev
        url: https://dev-cluster
      - cluster: staging
        url: https://staging-cluster
      - cluster: production
        url: https://production-cluster
  template:
    metadata:
      name: '{{cluster}}-order-service'
    spec:
      source:
        repoURL: https://github.com/myorg/gitops-repo
        path: 'apps/order-service/overlays/{{cluster}}'
      destination:
        server: '{{url}}'
        namespace: '{{cluster}}'
```

# Cloud Portability & Vendor Independence

## Capabilities
- Multi-cloud deployment compatibility
- Infrastructure abstraction patterns
- Portable Helm chart design
- Configuration-driven infrastructure
- Cloud-agnostic service definitions
- Storage class abstraction
- Ingress controller flexibility
- Environment-specific value overrides

## Analysis
This skill ensures the application can deploy seamlessly across AWS EKS, Azure AKS, Google GKE, or on-premises Kubernetes clusters without code changes. Vendor lock-in represents a strategic risk—tying architecture to proprietary services creates migration barriers, increases costs, and reduces negotiating leverage. Configuration-driven infrastructure enables the same Helm charts to deploy across all environments by externalizing cloud-specific details into values files. This approach maximizes reusability, simplifies multi-region deployments, and enables hybrid cloud strategies. Dapr provides critical infrastructure abstraction for state management, pub/sub, and service invocation, allowing the application layer to remain cloud-agnostic while the platform layer handles provider-specific implementations.

## Implementation Guidelines

### Helm Chart Portability Patterns

#### Values Structure
```yaml
# values.yaml (base defaults)
cloud:
  provider: generic  # generic, aws, azure, gcp, onprem
  region: us-east-1

storage:
  className: standard  # Override per environment

ingress:
  className: nginx  # nginx, traefik, istio, etc.
  annotations: {}   # Cloud-specific annotations in overlays

dapr:
  stateStore:
    type: redis  # redis, postgresql, cosmosdb, dynamodb
  pubsub:
    type: kafka  # kafka, redis, servicebus, pubsub
```

#### Environment-Specific Overlays
```yaml
# values-aws.yaml
cloud:
  provider: aws
  region: us-east-1

storage:
  className: gp3

ingress:
  className: alb
  annotations:
    alb.ingress.kubernetes.io/scheme: internet-facing

# values-azure.yaml
cloud:
  provider: azure
  region: eastus

storage:
  className: managed-premium

ingress:
  className: nginx
  annotations:
    service.beta.kubernetes.io/azure-load-balancer-internal: "false"

# values-gcp.yaml
cloud:
  provider: gcp
  region: us-central1

storage:
  className: standard-rwo

ingress:
  className: gce
```

### Dapr Component Abstraction

#### State Store (Portable)
```yaml
# components/statestore.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
spec:
  type: state.{{ .Values.dapr.stateStore.type }}
  version: v1
  metadata:
  {{- if eq .Values.dapr.stateStore.type "redis" }}
  - name: redisHost
    value: {{ .Values.redis.host }}:{{ .Values.redis.port }}
  {{- else if eq .Values.dapr.stateStore.type "postgresql" }}
  - name: connectionString
    value: {{ .Values.postgres.connectionString }}
  {{- end }}
```

#### Pub/Sub (Portable)
```yaml
# components/pubsub.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: pubsub
spec:
  type: pubsub.{{ .Values.dapr.pubsub.type }}
  version: v1
  metadata:
  {{- if eq .Values.dapr.pubsub.type "kafka" }}
  - name: brokers
    value: {{ .Values.kafka.brokers }}
  {{- else if eq .Values.dapr.pubsub.type "redis" }}
  - name: redisHost
    value: {{ .Values.redis.host }}:{{ .Values.redis.port }}
  {{- end }}
```

### Avoid Cloud-Specific Resources

#### ❌ Anti-Pattern: Cloud-Specific CRDs
```yaml
# DON'T: AWS-specific resources
apiVersion: elbv2.k8s.aws/v1beta1
kind: TargetGroupBinding

# DON'T: Azure-specific resources
apiVersion: azure.microsoft.com/v1alpha1
kind: AzureIdentity
```

#### ✅ Pattern: Standard Kubernetes Primitives
```yaml
# DO: Use standard Ingress with configurable class
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: app-ingress
  annotations:
    {{- toYaml .Values.ingress.annotations | nindent 4 }}
spec:
  ingressClassName: {{ .Values.ingress.className }}
```

### Storage Portability

#### Dynamic Provisioning
```yaml
# Use StorageClass name from values
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: data-pvc
spec:
  storageClassName: {{ .Values.storage.className }}
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: {{ .Values.storage.size }}
```

#### Storage Class Mapping
```yaml
# AWS: gp3, io2, efs
# Azure: managed-premium, azurefile
# GCP: standard-rwo, pd-ssd
# On-prem: local-path, nfs, ceph-rbd
```

### Service Discovery Abstraction

#### Use Kubernetes DNS (Portable)
```yaml
# Service-to-service communication
http://service-name.namespace.svc.cluster.local:port

# Dapr service invocation (cloud-agnostic)
http://localhost:3500/v1.0/invoke/service-name/method/endpoint
```

#### Avoid Cloud-Specific Service Discovery
```yaml
# ❌ DON'T: AWS Cloud Map
# ❌ DON'T: Azure Service Fabric
# ❌ DON'T: GCP Service Directory
```

## Production Checklist
- [ ] Helm charts use values.yaml for all environment-specific config
- [ ] No cloud-specific CRDs in base charts
- [ ] Dapr components templated with provider selection
- [ ] Storage classes configurable via values
- [ ] Ingress controller class configurable
- [ ] Service discovery uses Kubernetes DNS or Dapr
- [ ] Secrets management abstracted (External Secrets Operator)
- [ ] Monitoring uses cloud-agnostic exporters (Prometheus)
- [ ] Logging uses standard stdout/stderr (FluentBit/Fluentd)
- [ ] CI/CD pipelines parameterized by cloud provider
- [ ] Infrastructure-as-Code uses Terraform/Pulumi (not CloudFormation)
- [ ] Load balancer annotations externalized to values
- [ ] Database connections use Dapr bindings or standard drivers
- [ ] Certificate management uses cert-manager (not cloud-specific)

## Anti-Patterns to Avoid
- ❌ Hardcoded cloud provider names in manifests
- ❌ Using AWS ALB Ingress Controller without abstraction
- ❌ Direct AWS SDK/Azure SDK calls in application code
- ❌ Cloud-specific managed services without Dapr abstraction
- ❌ Environment-specific logic in Helm templates
- ❌ Separate Helm charts per cloud provider
- ❌ Cloud-specific annotations in base charts
- ❌ Proprietary service mesh (AWS App Mesh without alternatives)
- ❌ Cloud-specific secrets managers without abstraction layer
- ❌ Vendor-specific monitoring agents (CloudWatch only)

## Integration with Project Architecture

### Dapr as Abstraction Layer
- **State Management**: Redis (dev/staging), CosmosDB/DynamoDB (prod)
- **Pub/Sub**: Kafka (primary), Redis (fallback), cloud-native (optional)
- **Service Invocation**: mDNS (local), Kubernetes DNS (cluster)
- **Bindings**: HTTP, Kafka, cloud-agnostic triggers

### Kafka/Redpanda Portability
- **Development**: Redpanda (lightweight, local)
- **Staging**: Confluent Cloud, AWS MSK, Azure Event Hubs (Kafka API)
- **Production**: Self-managed Kafka on K8s, or managed service
- **Configuration**: Broker URLs in values.yaml, Dapr component abstraction

### Helm Chart Strategy
```
charts/
├── base/                    # Cloud-agnostic base chart
│   ├── templates/
│   │   ├── deployment.yaml
│   │   ├── service.yaml
│   │   ├── ingress.yaml
│   │   └── dapr-components/
│   └── values.yaml          # Generic defaults
├── values-aws.yaml          # AWS-specific overrides
├── values-azure.yaml        # Azure-specific overrides
├── values-gcp.yaml          # GCP-specific overrides
└── values-onprem.yaml       # On-premises overrides
```

### Deployment Command Pattern
```bash
# AWS deployment
helm upgrade --install app ./charts/base \
  -f ./charts/values-aws.yaml \
  --set cloud.region=us-east-1

# Azure deployment
helm upgrade --install app ./charts/base \
  -f ./charts/values-azure.yaml \
  --set cloud.region=eastus

# GCP deployment
helm upgrade --install app ./charts/base \
  -f ./charts/values-gcp.yaml \
  --set cloud.region=us-central1
```

## Migration Strategy
1. **Audit**: Identify cloud-specific dependencies
2. **Abstract**: Replace with Dapr components or Kubernetes primitives
3. **Parameterize**: Move cloud-specific config to values files
4. **Test**: Deploy to second cloud provider (validation)
5. **Document**: Maintain cloud provider compatibility matrix
6. **Automate**: CI/CD tests across multiple cloud environments

## Cost Optimization Benefits
- **Multi-cloud pricing leverage**: Negotiate better rates
- **Spot/preemptible instances**: Use cheapest compute across clouds
- **Geographic optimization**: Deploy to lowest-cost regions
- **Avoid egress fees**: Keep data within provider boundaries
- **Reserved capacity**: Commit to best-priced provider per workload

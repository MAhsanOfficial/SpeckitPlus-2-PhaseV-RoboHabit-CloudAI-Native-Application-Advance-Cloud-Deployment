# Skill: Helm Chart Design

**Domain**: Kubernetes Package Management
**Complexity**: Advanced
**Prerequisites**: Kubernetes fundamentals, YAML, Templating
**Related Skills**: DaprIntegration, KafkaEventStreaming, ObservabilitySetup

## Description

Helm Chart Design is the discipline of creating production-grade Helm charts for deploying cloud-native applications to Kubernetes. This skill encompasses chart structure, templating, values management, dependency management, hooks, and best practices for maintainable and portable deployments.

## Core Capabilities

### 1. Chart Structure & Organization

**Objective**: Design well-organized Helm charts following best practices.

**Standard Chart Structure**:
```
helm/
├── habit-tracker/
│   ├── Chart.yaml              # Chart metadata
│   ├── values.yaml             # Default values
│   ├── values-dev.yaml         # Development overrides
│   ├── values-staging.yaml     # Staging overrides
│   ├── values-production.yaml  # Production overrides
│   ├── templates/
│   │   ├── NOTES.txt           # Post-install notes
│   │   ├── _helpers.tpl        # Template helpers
│   │   ├── configmap.yaml      # ConfigMaps
│   │   ├── secret.yaml         # Secrets
│   │   ├── deployment.yaml     # Deployments
│   │   ├── service.yaml        # Services
│   │   ├── ingress.yaml        # Ingress
│   │   ├── hpa.yaml            # Horizontal Pod Autoscaler
│   │   ├── serviceaccount.yaml # Service Account
│   │   ├── pdb.yaml            # Pod Disruption Budget
│   │   └── tests/
│   │       └── test-connection.yaml
│   ├── charts/                 # Subcharts (dependencies)
│   │   ├── redis/
│   │   └── kafka/
│   └── .helmignore             # Files to ignore
```

**Chart.yaml**:
```yaml
apiVersion: v2
name: habit-tracker
description: Event-driven habit tracking application with Dapr and Kafka
type: application
version: 1.0.0  # Chart version (SemVer)
appVersion: "1.0.0"  # Application version

keywords:
  - habit-tracker
  - event-driven
  - dapr
  - kafka
  - microservices

home: https://github.com/your-org/habit-tracker
sources:
  - https://github.com/your-org/habit-tracker

maintainers:
  - name: DevOps Team
    email: devops@example.com

dependencies:
  - name: redis
    version: "17.11.3"
    repository: https://charts.bitnami.com/bitnami
    condition: redis.enabled
  - name: kafka
    version: "22.1.5"
    repository: https://charts.bitnami.com/bitnami
    condition: kafka.enabled
    alias: redpanda
```

### 2. Values Management

**Objective**: Design flexible values files for multi-environment deployments.

**values.yaml** (Defaults):
```yaml
# Global settings
global:
  environment: production
  domain: habit-tracker.example.com
  imageRegistry: docker.io
  imagePullSecrets: []

# Habit Service
habitService:
  enabled: true
  replicaCount: 3

  image:
    repository: habit-tracker/habit-service
    tag: "1.0.0"
    pullPolicy: IfNotPresent

  service:
    type: ClusterIP
    port: 8000
    targetPort: 8000

  resources:
    requests:
      cpu: 100m
      memory: 128Mi
    limits:
      cpu: 500m
      memory: 512Mi

  autoscaling:
    enabled: true
    minReplicas: 2
    maxReplicas: 10
    targetCPUUtilizationPercentage: 70
    targetMemoryUtilizationPercentage: 80

  env:
    - name: DATABASE_URL
      valueFrom:
        secretKeyRef:
          name: database-credentials
          key: url
    - name: LOG_LEVEL
      value: "INFO"

  livenessProbe:
    httpGet:
      path: /health
      port: 8000
    initialDelaySeconds: 30
    periodSeconds: 10
    timeoutSeconds: 5
    failureThreshold: 3

  readinessProbe:
    httpGet:
      path: /ready
      port: 8000
    initialDelaySeconds: 10
    periodSeconds: 5
    timeoutSeconds: 3
    failureThreshold: 3

# Analytics Service
analyticsService:
  enabled: true
  replicaCount: 2

  image:
    repository: habit-tracker/analytics-service
    tag: "1.0.0"
    pullPolicy: IfNotPresent

  service:
    type: ClusterIP
    port: 8001

  resources:
    requests:
      cpu: 200m
      memory: 256Mi
    limits:
      cpu: 1000m
      memory: 1Gi

# Dapr Configuration
dapr:
  enabled: true
  version: "1.12.0"

  components:
    pubsub:
      enabled: true
      type: pubsub.kafka
      brokers: "redpanda:9092"

    statestore:
      enabled: true
      type: state.redis
      host: "redis-master:6379"

    secretstore:
      enabled: true
      type: secretstores.kubernetes

# Redis (State Store)
redis:
  enabled: true
  architecture: standalone
  auth:
    enabled: true
    password: ""  # Set via --set or values override
  master:
    persistence:
      enabled: true
      size: 8Gi
    resources:
      requests:
        cpu: 100m
        memory: 128Mi
      limits:
        cpu: 500m
        memory: 512Mi

# Kafka/Redpanda (Event Streaming)
kafka:
  enabled: true
  replicaCount: 3

  persistence:
    enabled: true
    size: 10Gi

  resources:
    requests:
      cpu: 250m
      memory: 512Mi
    limits:
      cpu: 1000m
      memory: 2Gi

  zookeeper:
    enabled: true
    replicaCount: 3

# Ingress
ingress:
  enabled: true
  className: nginx
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
  hosts:
    - host: habit-tracker.example.com
      paths:
        - path: /api/habits
          pathType: Prefix
          service: habit-service
        - path: /api/analytics
          pathType: Prefix
          service: analytics-service
  tls:
    - secretName: habit-tracker-tls
      hosts:
        - habit-tracker.example.com

# Monitoring
monitoring:
  enabled: true
  prometheus:
    enabled: true
    scrapeInterval: 15s
  grafana:
    enabled: true
    adminPassword: ""  # Set via --set or values override
```

**values-dev.yaml** (Development Overrides):
```yaml
global:
  environment: development
  domain: habit-tracker.dev.local

habitService:
  replicaCount: 1
  image:
    tag: "latest"
    pullPolicy: Always
  resources:
    requests:
      cpu: 50m
      memory: 64Mi
    limits:
      cpu: 200m
      memory: 256Mi
  autoscaling:
    enabled: false

analyticsService:
  replicaCount: 1
  resources:
    requests:
      cpu: 50m
      memory: 64Mi

redis:
  master:
    persistence:
      enabled: false
    resources:
      requests:
        cpu: 50m
        memory: 64Mi

kafka:
  replicaCount: 1
  persistence:
    enabled: false
  resources:
    requests:
      cpu: 100m
      memory: 256Mi

ingress:
  enabled: false

monitoring:
  enabled: false
```

**values-production.yaml** (Production Overrides):
```yaml
global:
  environment: production
  domain: habit-tracker.com

habitService:
  replicaCount: 5
  image:
    tag: "1.0.0"  # Pinned version
    pullPolicy: IfNotPresent
  autoscaling:
    minReplicas: 3
    maxReplicas: 20

analyticsService:
  replicaCount: 3
  autoscaling:
    enabled: true
    minReplicas: 2
    maxReplicas: 10

redis:
  architecture: replication
  replica:
    replicaCount: 2
  master:
    persistence:
      size: 20Gi

kafka:
  replicaCount: 5
  persistence:
    size: 50Gi

monitoring:
  enabled: true
  prometheus:
    retention: 30d
  grafana:
    persistence:
      enabled: true
      size: 10Gi
```

### 3. Template Helpers

**Objective**: Create reusable template functions for consistency.

**templates/_helpers.tpl**:
```yaml
{{/*
Expand the name of the chart.
*/}}
{{- define "habit-tracker.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
*/}}
{{- define "habit-tracker.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "habit-tracker.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "habit-tracker.labels" -}}
helm.sh/chart: {{ include "habit-tracker.chart" . }}
{{ include "habit-tracker.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
environment: {{ .Values.global.environment }}
{{- end }}

{{/*
Selector labels
*/}}
{{- define "habit-tracker.selectorLabels" -}}
app.kubernetes.io/name: {{ include "habit-tracker.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Create the name of the service account to use
*/}}
{{- define "habit-tracker.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}
{{- default (include "habit-tracker.fullname" .) .Values.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
Generate Dapr annotations
*/}}
{{- define "habit-tracker.daprAnnotations" -}}
dapr.io/enabled: "true"
dapr.io/app-id: {{ .appId | quote }}
dapr.io/app-port: {{ .appPort | quote }}
dapr.io/enable-api-logging: "true"
dapr.io/log-level: {{ .logLevel | default "info" | quote }}
dapr.io/config: "tracing"
{{- end }}

{{/*
Generate image pull secrets
*/}}
{{- define "habit-tracker.imagePullSecrets" -}}
{{- if .Values.global.imagePullSecrets }}
imagePullSecrets:
{{- range .Values.global.imagePullSecrets }}
  - name: {{ . }}
{{- end }}
{{- end }}
{{- end }}
```

### 4. Deployment Templates

**Objective**: Create flexible deployment templates with best practices.

**templates/deployment.yaml**:
```yaml
{{- if .Values.habitService.enabled }}
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "habit-tracker.fullname" . }}-habit-service
  labels:
    {{- include "habit-tracker.labels" . | nindent 4 }}
    app.kubernetes.io/component: habit-service
spec:
  {{- if not .Values.habitService.autoscaling.enabled }}
  replicas: {{ .Values.habitService.replicaCount }}
  {{- end }}
  selector:
    matchLabels:
      {{- include "habit-tracker.selectorLabels" . | nindent 6 }}
      app.kubernetes.io/component: habit-service
  template:
    metadata:
      annotations:
        {{- include "habit-tracker.daprAnnotations" (dict "appId" "habit-service" "appPort" "8000") | nindent 8 }}
        checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum }}
        prometheus.io/scrape: "true"
        prometheus.io/port: "8000"
        prometheus.io/path: "/metrics"
      labels:
        {{- include "habit-tracker.selectorLabels" . | nindent 8 }}
        app.kubernetes.io/component: habit-service
    spec:
      {{- include "habit-tracker.imagePullSecrets" . | nindent 6 }}
      serviceAccountName: {{ include "habit-tracker.serviceAccountName" . }}
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
      containers:
      - name: habit-service
        image: "{{ .Values.global.imageRegistry }}/{{ .Values.habitService.image.repository }}:{{ .Values.habitService.image.tag }}"
        imagePullPolicy: {{ .Values.habitService.image.pullPolicy }}
        ports:
        - name: http
          containerPort: {{ .Values.habitService.service.targetPort }}
          protocol: TCP
        env:
        {{- range .Values.habitService.env }}
        - name: {{ .name }}
          {{- if .value }}
          value: {{ .value | quote }}
          {{- else if .valueFrom }}
          valueFrom:
            {{- toYaml .valueFrom | nindent 12 }}
          {{- end }}
        {{- end }}
        - name: ENVIRONMENT
          value: {{ .Values.global.environment | quote }}
        - name: SERVICE_NAME
          value: "habit-service"
        livenessProbe:
          {{- toYaml .Values.habitService.livenessProbe | nindent 10 }}
        readinessProbe:
          {{- toYaml .Values.habitService.readinessProbe | nindent 10 }}
        resources:
          {{- toYaml .Values.habitService.resources | nindent 10 }}
        securityContext:
          allowPrivilegeEscalation: false
          readOnlyRootFilesystem: true
          capabilities:
            drop:
            - ALL
        volumeMounts:
        - name: tmp
          mountPath: /tmp
      volumes:
      - name: tmp
        emptyDir: {}
{{- end }}
```

### 5. Dapr Component Templates

**Objective**: Template Dapr components for environment-specific configuration.

**templates/dapr-pubsub.yaml**:
```yaml
{{- if .Values.dapr.enabled }}
{{- if .Values.dapr.components.pubsub.enabled }}
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
  namespace: {{ .Release.Namespace }}
spec:
  type: {{ .Values.dapr.components.pubsub.type }}
  version: v1
  metadata:
  - name: brokers
    value: {{ .Values.dapr.components.pubsub.brokers | quote }}
  - name: authType
    value: {{ .Values.dapr.components.pubsub.authType | default "none" | quote }}
  {{- if eq .Values.dapr.components.pubsub.authType "sasl" }}
  - name: saslUsername
    secretKeyRef:
      name: kafka-credentials
      key: username
  - name: saslPassword
    secretKeyRef:
      name: kafka-credentials
      key: password
  {{- end }}
  - name: consumerGroup
    value: "{{ .Release.Name }}-group"
  - name: clientId
    value: "{{ .Release.Name }}-client"
  - name: maxMessageBytes
    value: "1048576"
  - name: version
    value: "2.8.0"
{{- end }}
{{- end }}
```

**templates/dapr-statestore.yaml**:
```yaml
{{- if .Values.dapr.enabled }}
{{- if .Values.dapr.components.statestore.enabled }}
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: {{ .Release.Namespace }}
spec:
  type: {{ .Values.dapr.components.statestore.type }}
  version: v1
  metadata:
  - name: redisHost
    value: {{ .Values.dapr.components.statestore.host | quote }}
  - name: redisPassword
    secretKeyRef:
      name: redis-credentials
      key: password
  - name: enableTLS
    value: {{ .Values.dapr.components.statestore.enableTLS | default "false" | quote }}
  - name: actorStateStore
    value: "true"
  - name: ttlInSeconds
    value: "3600"
{{- end }}
{{- end }}
```

### 6. Helm Hooks

**Objective**: Use hooks for pre/post-install/upgrade operations.

**templates/hooks/pre-install-job.yaml**:
```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: {{ include "habit-tracker.fullname" . }}-pre-install
  labels:
    {{- include "habit-tracker.labels" . | nindent 4 }}
  annotations:
    "helm.sh/hook": pre-install,pre-upgrade
    "helm.sh/hook-weight": "-5"
    "helm.sh/hook-delete-policy": before-hook-creation
spec:
  template:
    metadata:
      name: {{ include "habit-tracker.fullname" . }}-pre-install
    spec:
      restartPolicy: Never
      containers:
      - name: pre-install
        image: "{{ .Values.global.imageRegistry }}/habit-tracker/migrations:{{ .Values.habitService.image.tag }}"
        command:
        - /bin/sh
        - -c
        - |
          echo "Running database migrations..."
          alembic upgrade head
          echo "Migrations completed successfully"
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: database-credentials
              key: url
```

**templates/hooks/post-install-test.yaml**:
```yaml
apiVersion: v1
kind: Pod
metadata:
  name: {{ include "habit-tracker.fullname" . }}-test-connection
  labels:
    {{- include "habit-tracker.labels" . | nindent 4 }}
  annotations:
    "helm.sh/hook": test
    "helm.sh/hook-delete-policy": before-hook-creation
spec:
  restartPolicy: Never
  containers:
  - name: test
    image: curlimages/curl:latest
    command:
    - /bin/sh
    - -c
    - |
      echo "Testing habit-service health endpoint..."
      curl -f http://{{ include "habit-tracker.fullname" . }}-habit-service:8000/health || exit 1
      echo "Health check passed!"

      echo "Testing analytics-service health endpoint..."
      curl -f http://{{ include "habit-tracker.fullname" . }}-analytics-service:8001/health || exit 1
      echo "All tests passed!"
```

### 7. Installation & Usage

**Objective**: Provide clear installation and upgrade procedures.

**Installation Commands**:
```bash
# Add Helm repository (if using remote chart)
helm repo add habit-tracker https://charts.habit-tracker.com
helm repo update

# Install with default values (development)
helm install habit-tracker ./helm/habit-tracker \
  --namespace habit-tracker \
  --create-namespace

# Install with environment-specific values
helm install habit-tracker ./helm/habit-tracker \
  --namespace habit-tracker \
  --create-namespace \
  --values helm/habit-tracker/values-production.yaml \
  --set redis.auth.password=<REDIS_PASSWORD> \
  --set monitoring.grafana.adminPassword=<GRAFANA_PASSWORD>

# Dry-run to preview changes
helm install habit-tracker ./helm/habit-tracker \
  --namespace habit-tracker \
  --dry-run \
  --debug

# Upgrade existing release
helm upgrade habit-tracker ./helm/habit-tracker \
  --namespace habit-tracker \
  --values helm/habit-tracker/values-production.yaml \
  --reuse-values

# Rollback to previous version
helm rollback habit-tracker 1 --namespace habit-tracker

# Uninstall
helm uninstall habit-tracker --namespace habit-tracker

# Run tests
helm test habit-tracker --namespace habit-tracker
```

## Validation Criteria

### Chart Structure
- [ ] Chart.yaml includes all required fields
- [ ] Version follows semantic versioning
- [ ] Dependencies declared in Chart.yaml
- [ ] .helmignore excludes unnecessary files
- [ ] README.md documents installation and configuration

### Values Management
- [ ] values.yaml provides sensible defaults
- [ ] Environment-specific values files created
- [ ] Secrets not hardcoded in values
- [ ] Resource limits defined for all containers
- [ ] Autoscaling configured where appropriate

### Templates
- [ ] Templates use helpers for consistency
- [ ] Labels follow Kubernetes conventions
- [ ] Annotations include Dapr configuration
- [ ] Security contexts configured (non-root, read-only filesystem)
- [ ] Health checks defined (liveness, readiness)

### Dapr Integration
- [ ] Dapr components templated
- [ ] Component configuration environment-specific
- [ ] Secrets referenced via secretKeyRef
- [ ] Dapr annotations on all service pods

### Hooks
- [ ] Pre-install hooks for migrations
- [ ] Post-install tests defined
- [ ] Hook weights ordered correctly
- [ ] Hook delete policies configured

### Documentation
- [ ] NOTES.txt provides post-install instructions
- [ ] README.md documents all values
- [ ] Examples provided for common scenarios
- [ ] Upgrade procedures documented

## Anti-Patterns to Avoid

### ❌ Hardcoded Values
```yaml
# BAD: Hardcoded in template
env:
- name: DATABASE_URL
  value: "postgresql://user:pass@localhost:5432/db"

# GOOD: From values and secrets
env:
- name: DATABASE_URL
  valueFrom:
    secretKeyRef:
      name: {{ .Values.database.secretName }}
      key: url
```

### ❌ No Resource Limits
```yaml
# BAD: No resource limits
containers:
- name: app
  image: app:1.0.0

# GOOD: Resource limits defined
containers:
- name: app
  image: app:1.0.0
  resources:
    requests:
      cpu: 100m
      memory: 128Mi
    limits:
      cpu: 500m
      memory: 512Mi
```

### ❌ Using `latest` Tag
```yaml
# BAD: Using latest tag
image:
  tag: latest

# GOOD: Pinned version
image:
  tag: "1.0.0"
```

### ❌ No Health Checks
```yaml
# BAD: No health checks
containers:
- name: app
  image: app:1.0.0

# GOOD: Health checks defined
containers:
- name: app
  image: app:1.0.0
  livenessProbe:
    httpGet:
      path: /health
      port: 8000
  readinessProbe:
    httpGet:
      path: /ready
      port: 8000
```

## References

- [Helm Documentation](https://helm.sh/docs/)
- [Helm Best Practices](https://helm.sh/docs/chart_best_practices/)
- [Kubernetes Resource Management](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)
- [Dapr Kubernetes Deployment](https://docs.dapr.io/operations/hosting/kubernetes/)

## Related Skills

- **DaprIntegration**: Configuring Dapr components in Helm
- **KafkaEventStreaming**: Deploying Kafka via Helm
- **ObservabilitySetup**: Deploying monitoring stack via Helm
- **CloudDeployment**: Deploying Helm charts to cloud Kubernetes

# Database Operations in Kubernetes

## Capabilities
- StatefulSet deployment patterns
- Persistent volume management
- Backup and restore automation
- High availability configuration
- Connection pooling strategies
- Migration management
- Performance tuning
- Monitoring and alerting

## Analysis
Running databases in Kubernetes requires careful consideration of stateful workload patterns, data persistence, and operational procedures. This skill establishes production-grade database operations that ensure data durability, high availability, and operational excellence. StatefulSets provide stable network identities and ordered deployment for database clusters. Persistent volumes ensure data survives pod restarts and rescheduling. Automated backups protect against data loss. High availability configurations with replication provide fault tolerance. Connection pooling optimizes resource utilization. Database migrations require careful orchestration to prevent downtime. Performance tuning addresses query optimization, indexing, and resource allocation.

## Implementation Guidelines

### PostgreSQL StatefulSet

#### StatefulSet Configuration
```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
  namespace: production
spec:
  serviceName: postgres
  replicas: 3
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:15
        ports:
        - containerPort: 5432
          name: postgres
        env:
        - name: POSTGRES_DB
          value: production_db
        - name: POSTGRES_USER
          valueFrom:
            secretKeyRef:
              name: postgres-credentials
              key: username
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-credentials
              key: password
        - name: PGDATA
          value: /var/lib/postgresql/data/pgdata
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
        resources:
          requests:
            cpu: 500m
            memory: 1Gi
          limits:
            cpu: 2000m
            memory: 4Gi
        livenessProbe:
          exec:
            command:
            - /bin/sh
            - -c
            - pg_isready -U $POSTGRES_USER
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          exec:
            command:
            - /bin/sh
            - -c
            - pg_isready -U $POSTGRES_USER
          initialDelaySeconds: 5
          periodSeconds: 5
  volumeClaimTemplates:
  - metadata:
      name: postgres-storage
    spec:
      accessModes: ["ReadWriteOnce"]
      storageClassName: fast-ssd
      resources:
        requests:
          storage: 100Gi
```

#### Headless Service
```yaml
apiVersion: v1
kind: Service
metadata:
  name: postgres
  namespace: production
spec:
  clusterIP: None  # Headless service
  selector:
    app: postgres
  ports:
  - port: 5432
    targetPort: 5432
    name: postgres
```

#### Read-Write Service
```yaml
apiVersion: v1
kind: Service
metadata:
  name: postgres-primary
  namespace: production
spec:
  selector:
    app: postgres
    role: primary
  ports:
  - port: 5432
    targetPort: 5432
```

### High Availability with Replication

#### PostgreSQL Streaming Replication
```yaml
# Primary configuration
apiVersion: v1
kind: ConfigMap
metadata:
  name: postgres-primary-config
data:
  postgresql.conf: |
    listen_addresses = '*'
    max_connections = 200
    shared_buffers = 1GB
    effective_cache_size = 3GB
    maintenance_work_mem = 256MB
    checkpoint_completion_target = 0.9
    wal_buffers = 16MB
    default_statistics_target = 100
    random_page_cost = 1.1
    effective_io_concurrency = 200
    work_mem = 5MB
    min_wal_size = 1GB
    max_wal_size = 4GB

    # Replication settings
    wal_level = replica
    max_wal_senders = 10
    max_replication_slots = 10
    hot_standby = on

  pg_hba.conf: |
    # Allow replication connections
    host replication replicator 0.0.0.0/0 md5
    # Allow application connections
    host all all 0.0.0.0/0 md5
```

### Backup Automation

#### Automated Backup CronJob
```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: postgres-backup
  namespace: production
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  successfulJobsHistoryLimit: 7
  failedJobsHistoryLimit: 3
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: postgres:15
            env:
            - name: PGHOST
              value: postgres-primary
            - name: PGDATABASE
              value: production_db
            - name: PGUSER
              valueFrom:
                secretKeyRef:
                  name: postgres-credentials
                  key: username
            - name: PGPASSWORD
              valueFrom:
                secretKeyRef:
                  name: postgres-credentials
                  key: password
            - name: AWS_ACCESS_KEY_ID
              valueFrom:
                secretKeyRef:
                  name: aws-credentials
                  key: access_key_id
            - name: AWS_SECRET_ACCESS_KEY
              valueFrom:
                secretKeyRef:
                  name: aws-credentials
                  key: secret_access_key
            command:
            - /bin/bash
            - -c
            - |
              set -e
              BACKUP_FILE="backup-$(date +%Y%m%d-%H%M%S).sql.gz"

              echo "Starting backup..."
              pg_dump -Fc | gzip > /tmp/$BACKUP_FILE

              echo "Uploading to S3..."
              apt-get update && apt-get install -y awscli
              aws s3 cp /tmp/$BACKUP_FILE s3://backups-bucket/postgres/$BACKUP_FILE

              echo "Cleaning up old backups (keep last 30 days)..."
              aws s3 ls s3://backups-bucket/postgres/ | \
                awk '{print $4}' | \
                head -n -30 | \
                xargs -I {} aws s3 rm s3://backups-bucket/postgres/{}

              echo "Backup completed successfully"
          restartPolicy: OnFailure
```

### Connection Pooling

#### PgBouncer Deployment
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: pgbouncer
  namespace: production
spec:
  replicas: 3
  selector:
    matchLabels:
      app: pgbouncer
  template:
    metadata:
      labels:
        app: pgbouncer
    spec:
      containers:
      - name: pgbouncer
        image: pgbouncer/pgbouncer:latest
        ports:
        - containerPort: 5432
        env:
        - name: DATABASES_HOST
          value: postgres-primary
        - name: DATABASES_PORT
          value: "5432"
        - name: DATABASES_USER
          valueFrom:
            secretKeyRef:
              name: postgres-credentials
              key: username
        - name: DATABASES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-credentials
              key: password
        - name: DATABASES_DBNAME
          value: production_db
        - name: PGBOUNCER_POOL_MODE
          value: transaction
        - name: PGBOUNCER_MAX_CLIENT_CONN
          value: "1000"
        - name: PGBOUNCER_DEFAULT_POOL_SIZE
          value: "25"
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 512Mi

---
apiVersion: v1
kind: Service
metadata:
  name: pgbouncer
  namespace: production
spec:
  selector:
    app: pgbouncer
  ports:
  - port: 5432
    targetPort: 5432
```

### Database Migrations

#### Flyway Migration Job
```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: db-migration-v1-2-3
  namespace: production
spec:
  template:
    spec:
      containers:
      - name: flyway
        image: flyway/flyway:latest
        args:
        - migrate
        env:
        - name: FLYWAY_URL
          value: jdbc:postgresql://postgres-primary:5432/production_db
        - name: FLYWAY_USER
          valueFrom:
            secretKeyRef:
              name: postgres-credentials
              key: username
        - name: FLYWAY_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-credentials
              key: password
        - name: FLYWAY_LOCATIONS
          value: filesystem:/flyway/sql
        volumeMounts:
        - name: migrations
          mountPath: /flyway/sql
      volumes:
      - name: migrations
        configMap:
          name: db-migrations
      restartPolicy: Never
  backoffLimit: 3
```

### Monitoring

#### PostgreSQL Exporter
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres-exporter
  namespace: production
spec:
  replicas: 1
  selector:
    matchLabels:
      app: postgres-exporter
  template:
    metadata:
      labels:
        app: postgres-exporter
    spec:
      containers:
      - name: exporter
        image: prometheuscommunity/postgres-exporter:latest
        ports:
        - containerPort: 9187
          name: metrics
        env:
        - name: DATA_SOURCE_NAME
          valueFrom:
            secretKeyRef:
              name: postgres-exporter-secret
              key: data_source_name
        resources:
          requests:
            cpu: 50m
            memory: 64Mi

---
apiVersion: v1
kind: Service
metadata:
  name: postgres-exporter
  namespace: production
  labels:
    app: postgres-exporter
spec:
  selector:
    app: postgres-exporter
  ports:
  - port: 9187
    targetPort: 9187
    name: metrics
```

## Production Checklist
- [ ] StatefulSet deployed with stable network identities
- [ ] Persistent volumes configured with appropriate storage class
- [ ] Automated daily backups configured
- [ ] Backup restoration tested
- [ ] High availability with replication configured
- [ ] Connection pooling (PgBouncer) deployed
- [ ] Database migrations automated
- [ ] Monitoring and alerting configured
- [ ] Resource limits set appropriately
- [ ] Security: credentials in secrets, not ConfigMaps
- [ ] Network policies restrict database access
- [ ] Regular maintenance windows scheduled

## Anti-Patterns to Avoid
- ❌ Running database in Deployment (use StatefulSet)
- ❌ No persistent volumes (data loss on pod restart)
- ❌ No backups (catastrophic data loss risk)
- ❌ Direct database connections (no connection pooling)
- ❌ Manual migrations (error-prone, no audit trail)
- ❌ No monitoring (blind to performance issues)
- ❌ Insufficient resources (performance degradation)
- ❌ Credentials in ConfigMaps (security risk)
- ❌ No high availability (single point of failure)
- ❌ Ignoring database logs

## Integration with Project Architecture

### Application Connection Pattern
```python
# Use connection pooling via PgBouncer
DATABASE_URL = "postgresql://user:pass@pgbouncer:5432/production_db"

# SQLAlchemy with connection pooling
engine = create_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=3600
)
```

### Dapr State Store Integration
```yaml
# Use PostgreSQL as Dapr state store
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
spec:
  type: state.postgresql
  version: v1
  metadata:
  - name: connectionString
    value: "host=pgbouncer user=dapr password=secret dbname=dapr_state port=5432 sslmode=require"
```

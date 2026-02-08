# Disaster Recovery & Business Continuity

## Capabilities
- Backup and restore strategies
- Multi-region failover
- Recovery Time Objective (RTO) planning
- Recovery Point Objective (RPO) planning
- Disaster recovery testing
- Data replication patterns
- Incident response procedures

## Analysis
Disaster recovery ensures business continuity when catastrophic failures occur—datacenter outages, regional disasters, data corruption, or security breaches. This skill establishes comprehensive DR strategies that minimize data loss (RPO) and downtime (RTO). Backup strategies protect against data loss through regular snapshots and point-in-time recovery. Multi-region failover provides geographic redundancy, surviving regional cloud provider outages. RTO/RPO planning aligns technical capabilities with business requirements. Regular DR testing validates recovery procedures before real disasters strike.

## Implementation Guidelines

### Backup Strategies

#### Database Backups
```yaml
# PostgreSQL backup CronJob
apiVersion: batch/v1
kind: CronJob
metadata:
  name: postgres-backup
  namespace: production
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  successfulJobsHistoryLimit: 7
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: postgres:15
            env:
            - name: PGHOST
              value: postgres-service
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
            command:
            - /bin/sh
            - -c
            - |
              BACKUP_FILE="backup-$(date +%Y%m%d-%H%M%S).sql.gz"
              pg_dump | gzip > /backups/$BACKUP_FILE
              aws s3 cp /backups/$BACKUP_FILE s3://backups-bucket/postgres/$BACKUP_FILE
            volumeMounts:
            - name: backup-storage
              mountPath: /backups
          volumes:
          - name: backup-storage
            emptyDir: {}
          restartPolicy: OnFailure
```

#### Volume Snapshots
```yaml
# VolumeSnapshot for PVC backup
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshot
metadata:
  name: data-snapshot-20240115
  namespace: production
spec:
  volumeSnapshotClassName: csi-snapclass
  source:
    persistentVolumeClaimName: data-pvc
```

### Multi-Region Failover

#### Active-Passive Configuration
```yaml
# Primary region (us-east-1)
regions:
  primary:
    name: us-east-1
    cluster: production-primary
    database: postgres-primary (read-write)
    traffic: 100%

  secondary:
    name: us-west-2
    cluster: production-secondary
    database: postgres-replica (read-only)
    traffic: 0% (standby)

# Failover process:
# 1. Detect primary region failure
# 2. Promote secondary database to read-write
# 3. Update DNS to point to secondary region
# 4. Route traffic to secondary cluster
```

### RTO/RPO Planning

#### RTO/RPO Matrix
```yaml
Tier 1 (Critical):
  Services: Payment processing, order management
  RTO: 15 minutes
  RPO: 5 minutes
  Strategy: Active-active multi-region, continuous replication

Tier 2 (Important):
  Services: User management, inventory
  RTO: 1 hour
  RPO: 15 minutes
  Strategy: Active-passive, 15-minute backup intervals

Tier 3 (Standard):
  Services: Analytics, reporting
  RTO: 4 hours
  RPO: 1 hour
  Strategy: Daily backups, manual failover
```

### Recovery Procedures

#### Disaster Recovery Runbook
```bash
# 1. Detect disaster
# - Monitor alerts for region failure
# - Verify scope of outage

# 2. Execute failover
kubectl config use-context production-secondary

# Promote read replica to primary
kubectl exec -it postgres-0 -n production -- \
  psql -c "SELECT pg_promote();"

# Update DNS to secondary region
aws route53 change-resource-record-sets \
  --hosted-zone-id Z123456 \
  --change-batch file://failover-dns.json

# 3. Verify recovery
# - Test critical user flows
# - Verify data consistency
```

### DR Testing

#### Test Schedule
```yaml
Monthly:
  - Backup restoration test
  - Database point-in-time recovery

Quarterly:
  - Full failover test (non-production)
  - Multi-region failover simulation

Annually:
  - Full disaster recovery drill (production)
  - Update DR documentation
```

## Production Checklist
- [ ] Automated daily database backups configured
- [ ] Backup retention policy defined (30-90 days)
- [ ] Backups stored in separate region/account
- [ ] Backup restoration tested monthly
- [ ] Multi-region deployment configured
- [ ] Failover procedures documented
- [ ] RTO/RPO defined for each service tier
- [ ] DR runbooks created and accessible
- [ ] DR testing scheduled and executed
- [ ] Monitoring for backup failures

## Anti-Patterns to Avoid
- ❌ No backup testing (backups may be corrupted)
- ❌ Backups in same region as primary
- ❌ No documented recovery procedures
- ❌ Undefined RTO/RPO
- ❌ Manual failover only (slow recovery)
- ❌ No DR testing
- ❌ Single point of failure
- ❌ Ignoring backup failures

## Integration with Project Architecture

### Kafka Disaster Recovery
```yaml
# Use MirrorMaker 2 for cross-region replication
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaMirrorMaker2
metadata:
  name: kafka-mirror
spec:
  replicas: 3
  connectCluster: "target-cluster"
  clusters:
  - alias: "source-cluster"
    bootstrapServers: kafka-us-east:9092
  - alias: "target-cluster"
    bootstrapServers: kafka-us-west:9092
  mirrors:
  - sourceCluster: "source-cluster"
    targetCluster: "target-cluster"
    topicsPattern: "orders.*, users.*, payments.*"
```

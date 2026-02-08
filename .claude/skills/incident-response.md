# Incident Response & On-Call Management

## Capabilities
- Incident detection and alerting
- On-call rotation management
- Incident response procedures
- Post-incident reviews (PIR)
- Runbook automation
- Communication protocols
- Escalation procedures
- Incident metrics and SLOs

## Analysis
Incident response is the systematic approach to handling production outages, performance degradations, and security breaches. This skill establishes processes that minimize Mean Time To Detect (MTTD) and Mean Time To Resolve (MTTR), reducing business impact. Effective alerting ensures the right people are notified at the right time without alert fatigue. On-call rotations distribute responsibility fairly while maintaining coverage. Runbooks provide step-by-step procedures for common incidents, enabling faster resolution. Post-incident reviews extract learnings to prevent recurrence. Clear communication protocols keep stakeholders informed during incidents. Incident metrics track reliability trends and identify improvement opportunities.

## Implementation Guidelines

### Alerting Strategy

#### Alert Severity Levels
```yaml
# P0 - Critical (Page immediately)
Severity: Critical
Response Time: Immediate
Examples:
  - Complete service outage
  - Data loss in progress
  - Security breach
  - Payment processing down
Actions:
  - Page on-call engineer
  - Notify incident commander
  - Create war room

# P1 - High (Page during business hours, notify off-hours)
Severity: High
Response Time: 15 minutes
Examples:
  - Partial service degradation
  - High error rate (>5%)
  - Database replication lag
  - API latency >2s
Actions:
  - Notify on-call engineer
  - Monitor for escalation

# P2 - Medium (Ticket, no page)
Severity: Medium
Response Time: 4 hours
Examples:
  - Non-critical service degradation
  - Elevated error rate (1-5%)
  - Resource utilization >80%
Actions:
  - Create ticket
  - Investigate during business hours

# P3 - Low (Ticket, no urgency)
Severity: Low
Response Time: Next business day
Examples:
  - Minor performance issues
  - Non-critical warnings
  - Capacity planning alerts
Actions:
  - Create ticket
  - Address in sprint planning
```

#### Prometheus Alert Rules
```yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: incident-alerts
  namespace: monitoring
spec:
  groups:
  - name: critical-alerts
    interval: 30s
    rules:
    # P0: Service completely down
    - alert: ServiceDown
      expr: up{job="order-service"} == 0
      for: 1m
      labels:
        severity: critical
        page: "true"
      annotations:
        summary: "Service {{ $labels.job }} is down"
        description: "{{ $labels.instance }} has been down for more than 1 minute"
        runbook: "https://runbooks.example.com/service-down"

    # P0: High error rate
    - alert: HighErrorRate
      expr: |
        rate(http_requests_total{status=~"5.."}[5m])
        / rate(http_requests_total[5m]) > 0.05
      for: 5m
      labels:
        severity: critical
        page: "true"
      annotations:
        summary: "High error rate on {{ $labels.service }}"
        description: "Error rate is {{ $value | humanizePercentage }}"
        runbook: "https://runbooks.example.com/high-error-rate"

    # P1: High latency
    - alert: HighLatency
      expr: |
        histogram_quantile(0.95,
          rate(http_request_duration_seconds_bucket[5m])
        ) > 2.0
      for: 10m
      labels:
        severity: high
        page: "business-hours"
      annotations:
        summary: "High latency on {{ $labels.service }}"
        description: "P95 latency is {{ $value }}s (threshold: 2s)"
        runbook: "https://runbooks.example.com/high-latency"

    # P1: Database connection pool exhausted
    - alert: DatabaseConnectionPoolExhausted
      expr: |
        database_connections_active
        / database_connections_max > 0.9
      for: 5m
      labels:
        severity: high
        page: "business-hours"
      annotations:
        summary: "Database connection pool near exhaustion"
        description: "{{ $value | humanizePercentage }} of connections in use"
        runbook: "https://runbooks.example.com/db-connections"
```

### On-Call Rotation

#### PagerDuty Configuration
```yaml
# On-call schedule
schedules:
  primary:
    name: "Primary On-Call"
    timezone: "America/New_York"
    rotation:
      type: weekly
      start_day: Monday
      handoff_time: "09:00"
    members:
      - alice@example.com
      - bob@example.com
      - charlie@example.com

  secondary:
    name: "Secondary On-Call (Escalation)"
    timezone: "America/New_York"
    rotation:
      type: weekly
      start_day: Monday
      handoff_time: "09:00"
    members:
      - senior-engineer-1@example.com
      - senior-engineer-2@example.com

# Escalation policy
escalation_policies:
  production:
    name: "Production Escalation"
    rules:
      - level: 1
        targets: [primary-oncall]
        escalation_delay: 0  # Immediate
      - level: 2
        targets: [secondary-oncall]
        escalation_delay: 15  # After 15 minutes
      - level: 3
        targets: [engineering-manager]
        escalation_delay: 30  # After 30 minutes
```

### Incident Response Procedures

#### Incident Response Workflow
```yaml
# Step 1: Detection (Automated)
- Alert fires in monitoring system
- PagerDuty pages on-call engineer
- Incident automatically created in tracking system

# Step 2: Acknowledgment (< 5 minutes)
- On-call engineer acknowledges alert
- Initial assessment of severity
- Determine if escalation needed

# Step 3: Investigation (< 15 minutes)
- Review monitoring dashboards
- Check recent deployments
- Examine logs and traces
- Identify root cause

# Step 4: Mitigation (< 30 minutes)
- Apply immediate fix or workaround
- Rollback recent deployment if needed
- Scale resources if capacity issue
- Communicate status to stakeholders

# Step 5: Resolution
- Verify service restored
- Monitor for recurrence
- Document actions taken
- Close incident

# Step 6: Post-Incident Review (Within 48 hours)
- Schedule PIR meeting
- Document timeline and root cause
- Identify action items
- Update runbooks
```

#### Incident Commander Role
```yaml
Responsibilities:
  - Coordinate response efforts
  - Make critical decisions
  - Communicate with stakeholders
  - Ensure documentation
  - Declare incident resolved

Authority:
  - Can escalate to any team
  - Can approve emergency changes
  - Can bypass normal processes
  - Final decision on rollback

Communication:
  - Update status page every 15 minutes
  - Post in incident Slack channel
  - Notify executive team for P0
  - Send all-clear when resolved
```

### Runbook Examples

#### Service Down Runbook
```markdown
# Runbook: Service Down

## Symptoms
- Service health check failing
- 503 errors from load balancer
- No pods in Ready state

## Investigation Steps
1. Check pod status
   ```bash
   kubectl get pods -n production -l app=order-service
   ```

2. Check recent deployments
   ```bash
   kubectl rollout history deployment/order-service -n production
   ```

3. Check pod logs
   ```bash
   kubectl logs -n production -l app=order-service --tail=100
   ```

4. Check events
   ```bash
   kubectl get events -n production --sort-by='.lastTimestamp'
   ```

## Common Causes
- Failed deployment (image pull error, crash loop)
- Resource exhaustion (OOMKilled)
- Database connection failure
- Configuration error

## Resolution Steps

### If deployment failed:
```bash
# Rollback to previous version
kubectl rollout undo deployment/order-service -n production

# Verify rollback
kubectl rollout status deployment/order-service -n production
```

### If resource exhaustion:
```bash
# Scale up replicas
kubectl scale deployment/order-service --replicas=10 -n production

# Increase resource limits (if needed)
kubectl set resources deployment/order-service \
  --limits=cpu=2000m,memory=2Gi -n production
```

### If database connection failure:
```bash
# Check database connectivity
kubectl exec -it deployment/order-service -n production -- \
  nc -zv postgres-service 5432

# Restart pods to reset connections
kubectl rollout restart deployment/order-service -n production
```

## Verification
- Service health check returns 200 OK
- Error rate returns to baseline (<1%)
- Latency returns to normal (<500ms)

## Post-Resolution
- Document root cause in incident ticket
- Update monitoring if gaps identified
- Schedule PIR if P0/P1 incident
```

#### High Error Rate Runbook
```markdown
# Runbook: High Error Rate

## Symptoms
- Error rate >5% for 5+ minutes
- Increased 5xx responses
- Customer complaints

## Investigation Steps
1. Identify error types
   ```bash
   # Check error logs
   kubectl logs -n production -l app=order-service \
     --tail=1000 | grep ERROR

   # Query Prometheus for error breakdown
   sum by (status) (rate(http_requests_total{status=~"5.."}[5m]))
   ```

2. Check downstream dependencies
   ```bash
   # Database health
   kubectl exec -it postgres-0 -n production -- \
     psql -c "SELECT 1"

   # Kafka health
   kubectl exec -it kafka-0 -n production -- \
     kafka-broker-api-versions.sh --bootstrap-server localhost:9092
   ```

3. Review recent changes
   - Check deployment history
   - Review recent configuration changes
   - Check for infrastructure changes

## Common Causes
- Downstream service failure
- Database connection pool exhausted
- Kafka consumer lag
- Invalid configuration
- Code bug in recent deployment

## Resolution Steps

### If downstream service failure:
```bash
# Enable circuit breaker
# Update Dapr resiliency policy to fail fast
```

### If database connection pool exhausted:
```bash
# Scale up connection pool
kubectl set env deployment/order-service \
  DB_POOL_SIZE=50 -n production

# Or scale up database replicas
kubectl scale statefulset/postgres --replicas=3 -n production
```

### If recent deployment caused issue:
```bash
# Rollback deployment
kubectl rollout undo deployment/order-service -n production
```

## Verification
- Error rate drops below 1%
- Customer-facing functionality restored
- No new error patterns emerging

## Post-Resolution
- Create bug ticket if code issue
- Update monitoring thresholds if needed
- Document in PIR
```

### Post-Incident Review Template

```markdown
# Post-Incident Review: [Incident Title]

**Date:** YYYY-MM-DD
**Severity:** P0/P1/P2
**Duration:** X hours Y minutes
**Incident Commander:** Name
**Responders:** Names

## Summary
Brief description of what happened and impact.

## Timeline
| Time (UTC) | Event |
|------------|-------|
| 14:23 | Alert fired: High error rate |
| 14:25 | On-call acknowledged |
| 14:30 | Root cause identified: Database connection pool exhausted |
| 14:35 | Mitigation applied: Scaled up connection pool |
| 14:40 | Service restored |
| 14:45 | Incident closed |

## Impact
- **Users Affected:** ~5,000 users
- **Revenue Impact:** $X,XXX estimated
- **Duration:** 22 minutes
- **SLO Impact:** 0.02% error budget consumed

## Root Cause
Detailed explanation of what caused the incident.

## What Went Well
- Alert fired within 2 minutes of issue
- On-call responded quickly
- Mitigation was effective
- Communication was clear

## What Went Wrong
- Database connection pool size not monitored
- No automated scaling for connection pool
- Runbook was outdated

## Action Items
| Action | Owner | Due Date | Priority |
|--------|-------|----------|----------|
| Add connection pool monitoring | Alice | 2024-01-20 | High |
| Implement auto-scaling for connection pool | Bob | 2024-01-25 | High |
| Update runbook with new procedures | Charlie | 2024-01-18 | Medium |
| Review similar services for same issue | Team | 2024-01-22 | Medium |

## Lessons Learned
- Connection pool sizing needs proactive monitoring
- Automated remediation could have reduced MTTR
- Need better visibility into database metrics
```

### Communication Templates

#### Status Page Update
```markdown
# Investigating - [Service Name] Experiencing Issues
**Posted:** 2024-01-15 14:25 UTC

We are investigating reports of errors when accessing [Service Name].
Our team is actively working to identify the cause.

Updates will be provided every 15 minutes.

---

# Identified - Database Connection Issues
**Posted:** 2024-01-15 14:30 UTC

We have identified the issue as database connection pool exhaustion.
Our team is implementing a fix.

---

# Monitoring - Fix Applied
**Posted:** 2024-01-15 14:35 UTC

We have applied a fix by scaling up the database connection pool.
Service is recovering. We are monitoring for stability.

---

# Resolved - Service Restored
**Posted:** 2024-01-15 14:45 UTC

The issue has been resolved. All services are operating normally.
We will conduct a post-incident review to prevent recurrence.
```

## Production Checklist
- [ ] Alerting configured for critical metrics
- [ ] On-call rotation established
- [ ] PagerDuty or equivalent configured
- [ ] Escalation policies defined
- [ ] Runbooks created for common incidents
- [ ] Incident response procedures documented
- [ ] Status page configured
- [ ] Communication channels established (Slack, email)
- [ ] Post-incident review process defined
- [ ] Incident metrics tracked (MTTR, MTTD)
- [ ] Regular on-call training conducted
- [ ] Runbooks tested and updated quarterly

## Anti-Patterns to Avoid
- ❌ Alert fatigue (too many low-priority alerts)
- ❌ No on-call rotation (burnout)
- ❌ Unclear escalation paths
- ❌ No runbooks (slow resolution)
- ❌ Poor communication during incidents
- ❌ No post-incident reviews (repeated issues)
- ❌ Blaming individuals (fear culture)
- ❌ Ignoring near-misses
- ❌ No incident metrics tracking
- ❌ Outdated runbooks

## Integration with Project Architecture

### Incident Metrics Dashboard
```yaml
# Grafana dashboard for incident metrics
Panels:
  - MTTR (Mean Time To Resolve)
  - MTTD (Mean Time To Detect)
  - Incident count by severity
  - SLO error budget consumption
  - On-call response time
  - Incidents by service
  - Incidents by root cause
```

### Automated Incident Creation
```yaml
# Alertmanager routes to incident management
route:
  receiver: pagerduty
  routes:
  - match:
      severity: critical
    receiver: pagerduty-critical
    continue: true
  - match:
      severity: high
    receiver: pagerduty-high
    continue: true

receivers:
- name: pagerduty-critical
  pagerduty_configs:
  - service_key: <critical-service-key>
    severity: critical
    description: "{{ .CommonAnnotations.summary }}"
    details:
      runbook: "{{ .CommonAnnotations.runbook }}"
```

### SLO Tracking
```yaml
# Track incidents against SLOs
SLO: 99.9% availability (43 minutes downtime/month)

Current Month:
  - Total downtime: 22 minutes
  - Error budget remaining: 21 minutes (48%)
  - Incidents: 2 (P0: 1, P1: 1)
  - Status: On track
```

# Skill: Kafka Event Streaming

**Domain**: Event Streaming Platform
**Complexity**: Advanced
**Prerequisites**: Distributed systems, Message queuing fundamentals
**Related Skills**: EventModeling, DaprIntegration, AsyncPatterns

## Description

Kafka Event Streaming is the discipline of designing, implementing, and operating event streaming architectures using Apache Kafka or Kafka-compatible platforms (Redpanda). This skill encompasses topic design, partition strategies, consumer groups, retention policies, and performance optimization.

## Core Capabilities

### 1. Topic Design & Naming Conventions

**Objective**: Design topic structures that support scalability, maintainability, and clear ownership.

**Naming Convention**:
```
<domain>.<entity>.<event-type>
```

**Examples**:
```
habit.habit.events          # All habit-related events
task.task.events            # All task-related events
analytics.streak.events     # Streak calculation events
notification.email.events   # Email notification events
```

**Topic Configuration**:
```yaml
# Kafka Topic Configuration (via Dapr Component)
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  # Broker configuration
  - name: brokers
    value: "redpanda:9092"
  - name: consumerGroup
    value: "habit-tracker-group"

  # Topic defaults (can be overridden per topic)
  - name: initialOffset
    value: "newest"  # newest or oldest
  - name: maxMessageBytes
    value: "1048576"  # 1MB max message size

  # Performance tuning
  - name: producerBatchSize
    value: "16384"  # 16KB batch size
  - name: producerLingerMs
    value: "10"  # Wait 10ms to batch messages
  - name: compressionType
    value: "snappy"  # snappy, gzip, lz4, zstd
```

**Topic Creation** (Kubernetes Job):
```yaml
# k8s/jobs/create-kafka-topics.yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: create-kafka-topics
spec:
  template:
    spec:
      containers:
      - name: kafka-topics
        image: confluentinc/cp-kafka:7.5.0
        command:
        - /bin/bash
        - -c
        - |
          # Wait for Kafka to be ready
          until kafka-topics --bootstrap-server redpanda:9092 --list; do
            echo "Waiting for Kafka..."
            sleep 5
          done

          # Create topics with specific configurations
          kafka-topics --bootstrap-server redpanda:9092 --create \
            --topic habit.habit.events \
            --partitions 6 \
            --replication-factor 3 \
            --config retention.ms=604800000 \
            --config cleanup.policy=delete \
            --config compression.type=snappy \
            --if-not-exists

          kafka-topics --bootstrap-server redpanda:9092 --create \
            --topic task.task.events \
            --partitions 6 \
            --replication-factor 3 \
            --config retention.ms=604800000 \
            --if-not-exists

          kafka-topics --bootstrap-server redpanda:9092 --create \
            --topic analytics.streak.events \
            --partitions 3 \
            --replication-factor 3 \
            --config retention.ms=2592000000 \
            --if-not-exists

          # Dead letter queue topics
          kafka-topics --bootstrap-server redpanda:9092 --create \
            --topic habit.habit.events-dlq \
            --partitions 3 \
            --replication-factor 3 \
            --config retention.ms=2592000000 \
            --if-not-exists

          echo "Topics created successfully"
      restartPolicy: OnFailure
```

### 2. Partition Strategy

**Objective**: Design partition strategies that ensure ordering, load distribution, and scalability.

**Partition Key Selection**:

#### Strategy 1: Entity ID (Ordering per Entity)
```python
# Guarantee ordering for all events related to same habit
await dapr_client.publish_event(
    pubsub_name="kafka-pubsub",
    topic_name="habit.habit.events",
    data=event,
    metadata={
        "partitionKey": habit_id  # All events for habit-123 go to same partition
    }
)
```

#### Strategy 2: User ID (Ordering per User)
```python
# Guarantee ordering for all events from same user
await dapr_client.publish_event(
    pubsub_name="kafka-pubsub",
    topic_name="task.task.events",
    data=event,
    metadata={
        "partitionKey": user_id  # All events from user-456 go to same partition
    }
)
```

#### Strategy 3: Composite Key (Fine-grained Ordering)
```python
# Guarantee ordering per user-habit combination
partition_key = f"{user_id}:{habit_id}"
await dapr_client.publish_event(
    pubsub_name="kafka-pubsub",
    topic_name="habit.habit.events",
    data=event,
    metadata={
        "partitionKey": partition_key
    }
)
```

**Partition Count Guidelines**:
```
Partitions = max(
    Expected Throughput / Consumer Throughput,
    Number of Consumer Instances * 2,
    6  # Minimum for reasonable parallelism
)

Examples:
- Low traffic (< 100 msg/s): 3-6 partitions
- Medium traffic (100-1000 msg/s): 6-12 partitions
- High traffic (> 1000 msg/s): 12-24 partitions
```

### 3. Consumer Groups & Scaling

**Objective**: Configure consumer groups for parallel processing and fault tolerance.

**Consumer Group Configuration**:
```yaml
# dapr/subscriptions/habit-subscription.yaml
apiVersion: dapr.io/v2alpha1
kind: Subscription
metadata:
  name: habit-events-subscription
spec:
  pubsubname: kafka-pubsub
  topic: habit.habit.events
  routes:
    default: /events/habit

  # Consumer group configuration
  metadata:
    consumerGroup: "analytics-service-group"

    # Scaling configuration
    maxConcurrentHandlers: "10"  # Process up to 10 messages concurrently

    # Offset management
    autoOffsetReset: "earliest"  # earliest or latest
    enableAutoCommit: "false"  # Manual commit for reliability

    # Session management
    sessionTimeoutMs: "30000"  # 30 seconds
    heartbeatIntervalMs: "3000"  # 3 seconds

    # Rebalancing
    rebalanceTimeoutMs: "60000"  # 60 seconds
```

**Scaling Pattern**:
```
Consumer Instances ≤ Partition Count

Examples:
- 6 partitions → max 6 consumer instances
- 12 partitions → max 12 consumer instances
- 3 partitions → max 3 consumer instances

If Consumer Instances > Partitions:
  Extra instances will be idle (waste of resources)
```

**Horizontal Scaling** (Kubernetes HPA):
```yaml
# k8s/hpa/analytics-service-hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: analytics-service-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: analytics-service
  minReplicas: 2
  maxReplicas: 6  # Match partition count
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: External
    external:
      metric:
        name: kafka_consumer_lag
        selector:
          matchLabels:
            topic: habit.habit.events
            group: analytics-service-group
      target:
        type: AverageValue
        averageValue: "1000"  # Scale up if lag > 1000 messages
```

### 4. Retention & Cleanup Policies

**Objective**: Configure retention policies that balance storage costs with data availability.

**Retention Strategies**:

#### Strategy 1: Time-Based Retention
```bash
# Keep events for 7 days
kafka-configs --bootstrap-server redpanda:9092 --alter \
  --entity-type topics \
  --entity-name habit.habit.events \
  --add-config retention.ms=604800000  # 7 days in milliseconds
```

#### Strategy 2: Size-Based Retention
```bash
# Keep up to 10GB per partition
kafka-configs --bootstrap-server redpanda:9092 --alter \
  --entity-type topics \
  --entity-name habit.habit.events \
  --add-config retention.bytes=10737418240  # 10GB
```

#### Strategy 3: Compacted Topics (Event Sourcing)
```bash
# Keep only latest event per key (for state snapshots)
kafka-configs --bootstrap-server redpanda:9092 --alter \
  --entity-type topics \
  --entity-name habit.habit.snapshots \
  --add-config cleanup.policy=compact \
  --add-config min.compaction.lag.ms=86400000  # Compact after 24 hours
```

**Retention Policy Matrix**:
```
Topic Type              | Retention Policy | Duration  | Rationale
------------------------|------------------|-----------|---------------------------
Domain Events           | delete           | 7 days    | Recent history for replay
Analytics Events        | delete           | 30 days   | Longer history for analysis
Audit Events            | delete           | 90 days   | Compliance requirements
State Snapshots         | compact          | infinite  | Latest state per entity
Dead Letter Queue       | delete           | 30 days   | Debugging failed events
```

### 5. Performance Optimization

**Objective**: Optimize throughput, latency, and resource utilization.

**Producer Optimization**:
```yaml
# Dapr Component with performance tuning
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  # Batching (increases throughput)
  - name: producerBatchSize
    value: "16384"  # 16KB batch size
  - name: producerLingerMs
    value: "10"  # Wait 10ms to accumulate batch

  # Compression (reduces network bandwidth)
  - name: compressionType
    value: "snappy"  # Fast compression (snappy, gzip, lz4, zstd)

  # Acknowledgment (balances durability vs latency)
  - name: producerAcks
    value: "1"  # 0=no ack, 1=leader ack, all=all replicas ack

  # Retries (improves reliability)
  - name: producerMaxRetries
    value: "3"
  - name: producerRetryBackoffMs
    value: "100"

  # Idempotence (prevents duplicates)
  - name: producerIdempotence
    value: "true"
```

**Consumer Optimization**:
```yaml
# Subscription with performance tuning
apiVersion: dapr.io/v2alpha1
kind: Subscription
metadata:
  name: habit-events-subscription
spec:
  pubsubname: kafka-pubsub
  topic: habit.habit.events

  # Bulk processing (increases throughput)
  bulkSubscribe:
    enabled: true
    maxMessagesCount: 100  # Process up to 100 messages per batch
    maxAwaitDurationMs: 1000  # Wait up to 1 second to accumulate batch

  # Concurrency (parallel processing)
  metadata:
    maxConcurrentHandlers: "10"  # Process 10 messages concurrently

    # Fetch optimization
    fetchMinBytes: "1024"  # Wait for at least 1KB before returning
    fetchMaxWaitMs: "500"  # Wait up to 500ms for fetchMinBytes
    maxPartitionFetchBytes: "1048576"  # Fetch up to 1MB per partition
```

**Performance Benchmarks**:
```
Configuration                    | Throughput  | Latency (p99)
---------------------------------|-------------|---------------
Default (no optimization)        | 1,000 msg/s | 100ms
Batching enabled                 | 5,000 msg/s | 150ms
Batching + Compression           | 8,000 msg/s | 200ms
Batching + Compression + Bulk    | 15,000 msg/s| 300ms
```

### 6. Monitoring & Observability

**Objective**: Monitor Kafka health, performance, and consumer lag.

**Key Metrics**:
```yaml
# Prometheus metrics exposed by Dapr
dapr_kafka_producer_messages_total
dapr_kafka_producer_errors_total
dapr_kafka_consumer_messages_total
dapr_kafka_consumer_errors_total
dapr_kafka_consumer_lag

# Kafka-specific metrics (via Kafka Exporter)
kafka_topic_partition_current_offset
kafka_topic_partition_oldest_offset
kafka_consumergroup_lag
kafka_consumergroup_lag_seconds
```

**Alerting Rules** (Prometheus):
```yaml
# prometheus/alerts/kafka-alerts.yaml
groups:
- name: kafka
  interval: 30s
  rules:
  # Consumer lag alert
  - alert: KafkaConsumerLagHigh
    expr: kafka_consumergroup_lag > 10000
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Kafka consumer lag is high"
      description: "Consumer group {{ $labels.consumergroup }} has lag of {{ $value }} messages"

  # Consumer lag critical
  - alert: KafkaConsumerLagCritical
    expr: kafka_consumergroup_lag > 50000
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "Kafka consumer lag is critical"
      description: "Consumer group {{ $labels.consumergroup }} has lag of {{ $value }} messages"

  # Producer errors
  - alert: KafkaProducerErrorsHigh
    expr: rate(dapr_kafka_producer_errors_total[5m]) > 10
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Kafka producer errors are high"
      description: "Producer is experiencing {{ $value }} errors per second"

  # Topic offline
  - alert: KafkaTopicOffline
    expr: kafka_topic_partition_leader == -1
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: "Kafka topic partition has no leader"
      description: "Topic {{ $labels.topic }} partition {{ $labels.partition }} has no leader"
```

**Grafana Dashboard** (Key Panels):
```
1. Producer Throughput (messages/sec)
2. Consumer Throughput (messages/sec)
3. Consumer Lag (messages)
4. Consumer Lag Time (seconds)
5. Producer Errors (count)
6. Consumer Errors (count)
7. Topic Size (bytes)
8. Partition Distribution (messages per partition)
```

## Validation Criteria

### Topic Design
- [ ] Topic names follow naming convention (`<domain>.<entity>.<event-type>`)
- [ ] Partition count appropriate for expected throughput
- [ ] Replication factor ≥ 3 for production topics
- [ ] Retention policy configured based on topic type
- [ ] Dead letter queue topics created for all event topics

### Partition Strategy
- [ ] Partition keys ensure ordering where required
- [ ] Partition count allows for horizontal scaling
- [ ] Hot partitions avoided (balanced key distribution)
- [ ] Partition count is power of 2 (optional, for efficiency)

### Consumer Groups
- [ ] Consumer group names are descriptive and unique
- [ ] Consumer instances ≤ partition count
- [ ] Auto-commit disabled for at-least-once delivery
- [ ] Session timeout configured appropriately
- [ ] Rebalancing timeout allows for graceful shutdown

### Performance
- [ ] Batching enabled for high-throughput scenarios
- [ ] Compression enabled to reduce network bandwidth
- [ ] Bulk subscribe enabled for batch processing
- [ ] Concurrent handlers configured based on workload
- [ ] Idempotence enabled for exactly-once semantics

### Monitoring
- [ ] Consumer lag monitored and alerted
- [ ] Producer/consumer errors tracked
- [ ] Topic size monitored for capacity planning
- [ ] Partition distribution balanced
- [ ] Grafana dashboards created for visualization

## Anti-Patterns to Avoid

### ❌ Too Many Partitions
```bash
# BAD: 100 partitions for low-traffic topic
kafka-topics --create --topic habit.habit.events --partitions 100

# GOOD: 6 partitions for low-traffic topic
kafka-topics --create --topic habit.habit.events --partitions 6
```

### ❌ No Partition Key
```python
# BAD: No partition key (random distribution, no ordering)
await dapr_client.publish_event(
    pubsub_name="kafka-pubsub",
    topic_name="habit.habit.events",
    data=event
)

# GOOD: Partition key ensures ordering
await dapr_client.publish_event(
    pubsub_name="kafka-pubsub",
    topic_name="habit.habit.events",
    data=event,
    metadata={"partitionKey": habit_id}
)
```

### ❌ Infinite Retention
```bash
# BAD: No retention policy (disk fills up)
kafka-topics --create --topic habit.habit.events --partitions 6

# GOOD: Retention policy configured
kafka-topics --create --topic habit.habit.events --partitions 6 \
  --config retention.ms=604800000  # 7 days
```

### ❌ Synchronous Processing
```python
# BAD: Blocking consumer (low throughput)
@dapr_app.subscribe(pubsub="kafka-pubsub", topic="habit.habit.events")
async def handle_event(event: dict):
    result = await slow_external_api_call()  # Blocks consumer
    await process_result(result)

# GOOD: Asynchronous processing
@dapr_app.subscribe(pubsub="kafka-pubsub", topic="habit.habit.events")
async def handle_event(event: dict):
    # Queue for async processing
    await task_queue.enqueue(event)
    return {"status": "accepted"}  # Return immediately
```

## References

- [Apache Kafka Documentation](https://kafka.apache.org/documentation/)
- [Redpanda Documentation](https://docs.redpanda.com/)
- [Dapr Kafka Pub/Sub](https://docs.dapr.io/reference/components-reference/supported-pubsub/setup-apache-kafka/)
- [Kafka Performance Tuning](https://kafka.apache.org/documentation/#producerconfigs)

## Related Skills

- **EventModeling**: Designing events published to Kafka
- **DaprIntegration**: Publishing/subscribing via Dapr Pub/Sub API
- **AsyncPatterns**: Asynchronous event processing patterns
- **ObservabilitySetup**: Monitoring Kafka metrics and consumer lag

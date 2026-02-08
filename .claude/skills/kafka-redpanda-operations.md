# Kafka & Redpanda Operations

## Capabilities
- Topic design and partitioning strategy
- Consumer group management
- Offset management and replay
- Performance tuning and optimization
- Monitoring and alerting
- Disaster recovery and backup
- Schema registry integration
- Security and access control
- Multi-datacenter replication

## Analysis
Kafka (and its lightweight alternative Redpanda) provides the event streaming backbone for event-driven microservices. This skill ensures proper topic design, consumer configuration, and operational excellence. Partitioning strategy directly impacts throughput and ordering guarantees—proper partition keys ensure related events maintain order while enabling horizontal scaling. Consumer groups enable parallel processing with automatic load balancing and failover. Offset management allows event replay for recovery or new consumer deployment. Performance tuning addresses throughput, latency, and resource utilization. Monitoring detects lag, errors, and capacity issues before user impact. Schema registry enforces event contract compatibility, preventing breaking changes.

## Implementation Guidelines

### Topic Design

#### Naming Convention
```
<domain>.<entity>.<action>

Examples:
orders.order.created
orders.order.updated
orders.order.cancelled
users.profile.updated
inventory.stock.reserved
payments.transaction.completed
```

#### Partitioning Strategy
```yaml
# Partition by aggregate ID for ordering guarantees
# Example: All events for order-123 go to same partition

# Producer configuration
producer:
  key: order_id  # Partition key
  value: event_data
  partitioner: murmur2  # Consistent hashing

# Partition count guidelines:
# - Start with 3-6 partitions per topic
# - Scale to match consumer parallelism
# - Consider: partitions = max_consumers * 2
# - Max partitions per broker: 2000-4000
```

#### Replication Factor
```yaml
# Production settings
replication_factor: 3  # Minimum for HA
min_insync_replicas: 2  # Require 2 replicas to ack

# Development settings
replication_factor: 1
min_insync_replicas: 1
```

### Consumer Configuration

#### Consumer Group Pattern
```python
from kafka import KafkaConsumer

consumer = KafkaConsumer(
    'orders.order.created',
    bootstrap_servers=['kafka-broker:9092'],
    group_id='order-processor-group',  # Consumer group
    auto_offset_reset='earliest',  # Start from beginning if no offset
    enable_auto_commit=True,  # Auto-commit offsets
    auto_commit_interval_ms=5000,  # Commit every 5 seconds
    max_poll_records=500,  # Batch size
    session_timeout_ms=30000,  # 30s session timeout
    heartbeat_interval_ms=10000,  # 10s heartbeat
    value_deserializer=lambda m: json.loads(m.decode('utf-8'))
)

# Process messages
for message in consumer:
    try:
        process_event(message.value)
        # Auto-commit handles offset
    except Exception as e:
        logger.error(f"Failed to process message: {e}")
        # Consider manual offset management for error handling
```

#### Manual Offset Management
```python
consumer = KafkaConsumer(
    'orders.order.created',
    bootstrap_servers=['kafka-broker:9092'],
    group_id='order-processor-group',
    enable_auto_commit=False,  # Manual commit
    value_deserializer=lambda m: json.loads(m.decode('utf-8'))
)

for message in consumer:
    try:
        process_event(message.value)
        # Commit only after successful processing
        consumer.commit()
    except Exception as e:
        logger.error(f"Failed to process message: {e}")
        # Don't commit - message will be reprocessed
        # Consider sending to DLQ after max retries
```

### Producer Configuration

#### High Throughput Producer
```python
from kafka import KafkaProducer

producer = KafkaProducer(
    bootstrap_servers=['kafka-broker:9092'],
    acks='all',  # Wait for all replicas (durability)
    retries=3,  # Retry on failure
    max_in_flight_requests_per_connection=5,
    compression_type='snappy',  # Compress messages
    batch_size=16384,  # 16KB batch
    linger_ms=10,  # Wait 10ms to batch
    buffer_memory=33554432,  # 32MB buffer
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

# Send message
future = producer.send(
    'orders.order.created',
    key=order_id.encode('utf-8'),  # Partition key
    value=event_data
)

# Wait for confirmation (optional)
record_metadata = future.get(timeout=10)
print(f"Sent to partition {record_metadata.partition} at offset {record_metadata.offset}")
```

#### Idempotent Producer
```python
producer = KafkaProducer(
    bootstrap_servers=['kafka-broker:9092'],
    enable_idempotence=True,  # Exactly-once semantics
    acks='all',
    retries=10,
    max_in_flight_requests_per_connection=5
)
```

### Dapr Kafka Integration

#### Pub/Sub Component
```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: pubsub
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  - name: brokers
    value: "kafka-broker-0:9092,kafka-broker-1:9092,kafka-broker-2:9092"
  - name: consumerGroup
    value: "order-service-group"
  - name: clientId
    value: "order-service"
  - name: authType
    value: "none"  # or "password", "certificate"
  - name: maxMessageBytes
    value: "1048576"  # 1MB
  - name: consumeRetryInterval
    value: "200ms"
```

### Performance Tuning

#### Broker Configuration
```properties
# Throughput optimization
num.network.threads=8
num.io.threads=16
socket.send.buffer.bytes=102400
socket.receive.buffer.bytes=102400
socket.request.max.bytes=104857600

# Retention
log.retention.hours=168  # 7 days
log.retention.bytes=1073741824  # 1GB per partition
log.segment.bytes=1073741824  # 1GB segments

# Replication
default.replication.factor=3
min.insync.replicas=2
unclean.leader.election.enable=false

# Performance
compression.type=snappy
log.cleanup.policy=delete
```

#### Consumer Tuning
```python
# Increase throughput
max_poll_records=1000  # Process more messages per poll
fetch_min_bytes=1024  # Wait for 1KB before returning
fetch_max_wait_ms=500  # Max wait 500ms

# Reduce latency
max_poll_records=100  # Smaller batches
fetch_min_bytes=1  # Return immediately
fetch_max_wait_ms=100  # Max wait 100ms
```

### Monitoring

#### Key Metrics
```yaml
# Broker metrics
- kafka_server_brokertopicmetrics_messagesinpersec
- kafka_server_brokertopicmetrics_bytesinpersec
- kafka_server_brokertopicmetrics_bytesoutpersec
- kafka_controller_kafkacontroller_activecontrollercount
- kafka_server_replicamanager_underreplicatedpartitions

# Consumer metrics
- kafka_consumer_fetch_manager_records_lag_max
- kafka_consumer_fetch_manager_records_consumed_rate
- kafka_consumer_coordinator_commit_latency_avg

# Producer metrics
- kafka_producer_record_send_rate
- kafka_producer_record_error_rate
- kafka_producer_request_latency_avg
```

#### Prometheus Exporter
```yaml
# Deploy Kafka Exporter
apiVersion: apps/v1
kind: Deployment
metadata:
  name: kafka-exporter
spec:
  replicas: 1
  template:
    spec:
      containers:
      - name: kafka-exporter
        image: danielqsj/kafka-exporter:latest
        args:
        - --kafka.server=kafka-broker:9092
        ports:
        - containerPort: 9308
          name: metrics
```

### Disaster Recovery

#### Topic Backup
```bash
# Export topic data
kafka-console-consumer \
  --bootstrap-server kafka-broker:9092 \
  --topic orders.order.created \
  --from-beginning \
  --max-messages 1000000 > backup.json

# Restore topic data
kafka-console-producer \
  --bootstrap-server kafka-broker:9092 \
  --topic orders.order.created < backup.json
```

#### Offset Backup
```bash
# Export consumer group offsets
kafka-consumer-groups \
  --bootstrap-server kafka-broker:9092 \
  --group order-processor-group \
  --describe > offsets-backup.txt

# Reset offsets (for replay)
kafka-consumer-groups \
  --bootstrap-server kafka-broker:9092 \
  --group order-processor-group \
  --topic orders.order.created \
  --reset-offsets --to-earliest \
  --execute
```

## Production Checklist
- [ ] Topics created with appropriate partition count
- [ ] Replication factor set to 3 (minimum)
- [ ] min.insync.replicas set to 2
- [ ] Consumer groups configured with unique IDs
- [ ] Offset management strategy defined
- [ ] Dead letter topics configured
- [ ] Monitoring and alerting configured
- [ ] Retention policies defined
- [ ] Backup and recovery procedures documented
- [ ] Schema registry integrated (if using)
- [ ] Security configured (SASL/SSL)
- [ ] Resource limits set (CPU, memory, disk)

## Anti-Patterns to Avoid
- ❌ Single partition topics (no parallelism)
- ❌ Too many partitions (overhead)
- ❌ No partition key (random distribution, no ordering)
- ❌ Auto-commit without error handling (data loss)
- ❌ Ignoring consumer lag (processing delays)
- ❌ No replication (data loss on broker failure)
- ❌ Unbounded retention (disk exhaustion)
- ❌ Large messages (>1MB, performance issues)
- ❌ No monitoring (blind operations)
- ❌ Synchronous producer sends (latency)

## Integration with Project Architecture

### Redpanda vs Kafka
```yaml
# Redpanda advantages:
# - Kafka API compatible (drop-in replacement)
# - Lower resource usage (no JVM)
# - Faster startup and recovery
# - Built-in schema registry
# - Simpler operations

# Use Redpanda for:
# - Development and testing
# - Resource-constrained environments
# - Simplified operations

# Use Kafka for:
# - Large-scale production (proven at scale)
# - Ecosystem integrations (Kafka Connect, etc.)
# - Enterprise support requirements
```

### Deployment Pattern
```yaml
# Development: Redpanda single node
# Staging: Redpanda 3-node cluster
# Production: Kafka 3+ node cluster with monitoring
```

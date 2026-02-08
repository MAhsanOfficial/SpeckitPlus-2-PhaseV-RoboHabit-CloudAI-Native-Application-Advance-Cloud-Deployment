# Local Infrastructure Setup
# Phase V Cloud-Native Todo Chatbot

This directory contains Docker Compose configurations for local development infrastructure.

## Components

### Redpanda (Kafka-compatible Event Streaming)

**Location**: `redpanda/docker-compose.yaml`

**Services**:
- Redpanda: Kafka-compatible event streaming platform
- Redpanda Console: Web UI for managing topics and messages

**Ports**:
- 19092: Kafka API (external)
- 18081: Schema Registry (external)
- 18082: Pandaproxy REST API (external)
- 19644: Admin API
- 8080: Redpanda Console UI

**Usage**:
```bash
# Start Redpanda
cd redpanda
docker-compose up -d

# View logs
docker-compose logs -f redpanda

# Access Console
open http://localhost:8080

# Stop Redpanda
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

**Create Topics**:
```bash
# Using rpk CLI
docker exec -it redpanda-local rpk topic create task-events --partitions 6 --replicas 1
docker exec -it redpanda-local rpk topic create reminder-events --partitions 3 --replicas 1
docker exec -it redpanda-local rpk topic create recurring-task-events --partitions 3 --replicas 1

# List topics
docker exec -it redpanda-local rpk topic list

# Describe topic
docker exec -it redpanda-local rpk topic describe task-events
```

### Redis (State Store & Cache)

**Location**: `redis/docker-compose.yaml`

**Services**:
- Redis: In-memory data store
- Redis Commander: Web UI for managing Redis data

**Ports**:
- 6379: Redis server
- 8081: Redis Commander UI

**Usage**:
```bash
# Start Redis
cd redis
docker-compose up -d

# View logs
docker-compose logs -f redis

# Access Commander
open http://localhost:8081
# Credentials: admin/admin

# Stop Redis
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

**Redis CLI**:
```bash
# Connect to Redis
docker exec -it redis-local redis-cli -a redispassword

# Test connection
127.0.0.1:6379> PING
PONG

# Set/Get key
127.0.0.1:6379> SET test "Hello World"
127.0.0.1:6379> GET test

# List all keys
127.0.0.1:6379> KEYS *

# Exit
127.0.0.1:6379> EXIT
```

## Start All Infrastructure

```bash
# Start Redpanda
cd redpanda && docker-compose up -d && cd ..

# Start Redis
cd redis && docker-compose up -d && cd ..

# Verify all services are running
docker ps
```

## Stop All Infrastructure

```bash
# Stop Redpanda
cd redpanda && docker-compose down && cd ..

# Stop Redis
cd redis && docker-compose down && cd ..
```

## Network Configuration

Both services use the `cloud-todo-network` bridge network for inter-service communication.

## Troubleshooting

### Redpanda not starting
```bash
# Check logs
docker-compose logs redpanda

# Restart with fresh data
docker-compose down -v
docker-compose up -d
```

### Redis connection refused
```bash
# Check if Redis is running
docker ps | grep redis

# Check logs
docker-compose logs redis

# Test connection
docker exec -it redis-local redis-cli -a redispassword PING
```

### Port conflicts
If ports are already in use, modify the port mappings in `docker-compose.yaml`:
```yaml
ports:
  - "19092:19092"  # Change 19092 to another port
```

## Production Deployment

For production, use managed services:
- **Redpanda Cloud**: https://redpanda.com/cloud
- **Redis Cloud**: Azure Cache for Redis, AWS ElastiCache, or Redis Cloud

Update Dapr components in `k8s/dapr-components/` to use cloud endpoints.

## Health Checks

### Redpanda
```bash
# Cluster health
docker exec -it redpanda-local rpk cluster health

# Broker status
docker exec -it redpanda-local rpk cluster info
```

### Redis
```bash
# Server info
docker exec -it redis-local redis-cli -a redispassword INFO server

# Memory usage
docker exec -it redis-local redis-cli -a redispassword INFO memory
```

## Data Persistence

Both services use Docker volumes for data persistence:
- `redpanda-data`: Redpanda data
- `redis-data`: Redis data

To reset data:
```bash
docker-compose down -v
```

## Resource Limits

Default resource limits (adjust in docker-compose.yaml if needed):
- Redpanda: 1 CPU, 1GB RAM
- Redis: No explicit limits (uses --maxmemory 256mb)

## Next Steps

1. Start infrastructure: `cd redpanda && docker-compose up -d && cd ../redis && docker-compose up -d`
2. Initialize Dapr: `dapr init -k`
3. Deploy Dapr components: `kubectl apply -f ../../k8s/dapr-components/`
4. Deploy services: `helm install cloud-todo-chatbot ../../helm/cloud-todo-chatbot/`

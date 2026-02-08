# Microservices Design Patterns

## Capabilities
- Service decomposition strategies
- API gateway pattern
- Service mesh integration
- Circuit breaker implementation
- Retry and timeout policies
- Bulkhead pattern for isolation
- Strangler fig pattern for migration
- Backend for Frontend (BFF) pattern

## Analysis
Microservices architecture enables independent deployment, scaling, and technology choices per service, but introduces distributed system complexity. This skill provides proven patterns that address common microservices challenges. Service decomposition defines bounded contexts and service boundaries based on business capabilities. API gateways provide a single entry point, handling cross-cutting concerns like authentication, rate limiting, and routing. Circuit breakers prevent cascading failures by failing fast when downstream services are unhealthy. Retry policies handle transient failures gracefully. Bulkheads isolate failures to prevent resource exhaustion. The strangler fig pattern enables incremental migration from monoliths. BFF pattern optimizes APIs for specific client types (web, mobile, IoT).

## Implementation Guidelines

### Service Decomposition

#### Domain-Driven Design Approach
```yaml
# Identify bounded contexts
Bounded Contexts:
  Order Management:
    Services: order-service
    Responsibilities:
      - Create orders
      - Update order status
      - Query order history
    Data: orders, order_items

  User Management:
    Services: user-service
    Responsibilities:
      - User registration
      - Authentication
      - Profile management
    Data: users, profiles

  Payment Processing:
    Services: payment-service
    Responsibilities:
      - Process payments
      - Handle refunds
      - Payment history
    Data: transactions, payment_methods

  Inventory Management:
    Services: inventory-service
    Responsibilities:
      - Track stock levels
      - Reserve inventory
      - Restock notifications
    Data: products, stock_levels

# Service boundaries
- Each service owns its data
- Services communicate via events or APIs
- No direct database access across services
```

### API Gateway Pattern

#### Kong/NGINX Gateway Configuration
```yaml
apiVersion: v1
kind: Service
metadata:
  name: api-gateway
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 8080
  selector:
    app: api-gateway

---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-gateway
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: kong
        image: kong:3.4
        env:
        - name: KONG_DATABASE
          value: "off"
        - name: KONG_DECLARATIVE_CONFIG
          value: "/kong/declarative/kong.yml"
        volumeMounts:
        - name: kong-config
          mountPath: /kong/declarative
      volumes:
      - name: kong-config
        configMap:
          name: kong-config

---
# Kong configuration
apiVersion: v1
kind: ConfigMap
metadata:
  name: kong-config
data:
  kong.yml: |
    _format_version: "3.0"

    services:
    - name: order-service
      url: http://order-service:8080
      routes:
      - name: orders-route
        paths:
        - /api/orders
      plugins:
      - name: rate-limiting
        config:
          minute: 100
      - name: jwt
        config:
          key_claim_name: sub

    - name: user-service
      url: http://user-service:8080
      routes:
      - name: users-route
        paths:
        - /api/users
      plugins:
      - name: rate-limiting
        config:
          minute: 200
```

### Circuit Breaker Pattern

#### Python Implementation with Pybreaker
```python
from pybreaker import CircuitBreaker
import httpx

# Configure circuit breaker
payment_breaker = CircuitBreaker(
    fail_max=5,              # Open after 5 failures
    timeout_duration=60,     # Stay open for 60 seconds
    expected_exception=httpx.HTTPError
)

@payment_breaker
async def call_payment_service(payment_data):
    """Call payment service with circuit breaker protection"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://payment-service:8080/payments",
            json=payment_data,
            timeout=5.0
        )
        response.raise_for_status()
        return response.json()

# Usage with fallback
async def process_payment(payment_data):
    try:
        result = await call_payment_service(payment_data)
        return result
    except CircuitBreakerError:
        # Circuit is open, fail fast
        logger.warning("payment_service_circuit_open")
        return {"status": "deferred", "message": "Payment service unavailable"}
    except Exception as e:
        logger.error("payment_failed", error=str(e))
        raise
```

#### Dapr Resiliency Policy
```yaml
apiVersion: dapr.io/v1alpha1
kind: Resiliency
metadata:
  name: service-resiliency
spec:
  policies:
    # Retry policy
    retries:
      default:
        policy: exponential
        maxInterval: 60s
        maxRetries: 3

    # Timeout policy
    timeouts:
      default: 5s
      slow-operation: 30s

    # Circuit breaker policy
    circuitBreakers:
      default:
        maxRequests: 5
        interval: 10s
        timeout: 60s
        trip: consecutiveFailures > 5

  targets:
    apps:
      payment-service:
        retry: default
        timeout: default
        circuitBreaker: default

      inventory-service:
        retry: default
        timeout: slow-operation
        circuitBreaker: default
```

### Retry and Timeout Policies

#### Exponential Backoff Retry
```python
import asyncio
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(httpx.HTTPError),
    reraise=True
)
async def call_external_api(url, data):
    """Call external API with exponential backoff retry"""
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=data, timeout=5.0)
        response.raise_for_status()
        return response.json()

# Retry sequence: 1s, 2s, 4s (then fail)
```

#### Timeout Configuration
```python
from fastapi import FastAPI, HTTPException
import asyncio

app = FastAPI()

@app.post("/orders")
async def create_order(order: Order):
    try:
        # Set timeout for downstream calls
        async with asyncio.timeout(10.0):
            # Call payment service (5s timeout)
            payment = await call_payment_service(order.payment)

            # Call inventory service (3s timeout)
            inventory = await call_inventory_service(order.items)

            # Create order
            result = await db.create_order(order, payment, inventory)
            return result

    except asyncio.TimeoutError:
        logger.error("order_creation_timeout", order_id=order.id)
        raise HTTPException(
            status_code=504,
            detail="Order creation timed out"
        )
```

### Bulkhead Pattern

#### Thread Pool Isolation
```python
from concurrent.futures import ThreadPoolExecutor
import asyncio

# Separate thread pools for different services
payment_executor = ThreadPoolExecutor(max_workers=10, thread_name_prefix="payment")
inventory_executor = ThreadPoolExecutor(max_workers=20, thread_name_prefix="inventory")
notification_executor = ThreadPoolExecutor(max_workers=5, thread_name_prefix="notification")

async def process_order(order):
    """Process order with isolated thread pools"""
    loop = asyncio.get_event_loop()

    # Payment processing (isolated pool)
    payment_future = loop.run_in_executor(
        payment_executor,
        process_payment,
        order.payment
    )

    # Inventory reservation (isolated pool)
    inventory_future = loop.run_in_executor(
        inventory_executor,
        reserve_inventory,
        order.items
    )

    # Wait for both
    payment, inventory = await asyncio.gather(
        payment_future,
        inventory_future
    )

    # Send notification (isolated pool, non-blocking)
    loop.run_in_executor(
        notification_executor,
        send_notification,
        order.user_id
    )

    return {"payment": payment, "inventory": inventory}
```

#### Kubernetes Resource Isolation
```yaml
# Separate deployments with resource limits
apiVersion: apps/v1
kind: Deployment
metadata:
  name: payment-service
spec:
  replicas: 5
  template:
    spec:
      containers:
      - name: payment
        resources:
          requests:
            cpu: 200m
            memory: 256Mi
          limits:
            cpu: 1000m
            memory: 512Mi

---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: inventory-service
spec:
  replicas: 10
  template:
    spec:
      containers:
      - name: inventory
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 256Mi
```

### Strangler Fig Pattern

#### Incremental Migration Strategy
```yaml
# Phase 1: Route new features to microservices
# Phase 2: Migrate existing features incrementally
# Phase 3: Decommission monolith

# API Gateway routing
routes:
  # New features → microservices
  /api/v2/orders:
    service: order-service-v2
    weight: 100%

  # Migrated features → microservices
  /api/v1/users:
    service: user-service
    weight: 100%

  # Legacy features → monolith (gradually migrate)
  /api/v1/orders:
    services:
      - service: order-service-v2
        weight: 20%  # Canary traffic
      - service: legacy-monolith
        weight: 80%  # Majority traffic

  # Fully legacy → monolith (to be migrated)
  /api/v1/reports:
    service: legacy-monolith
    weight: 100%
```

### Backend for Frontend (BFF) Pattern

#### Separate BFFs for Different Clients
```yaml
# Web BFF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web-bff
spec:
  template:
    spec:
      containers:
      - name: web-bff
        image: web-bff:1.0.0
        env:
        - name: AGGREGATION_STRATEGY
          value: "detailed"  # Rich data for web

---
# Mobile BFF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mobile-bff
spec:
  template:
    spec:
      containers:
      - name: mobile-bff
        image: mobile-bff:1.0.0
        env:
        - name: AGGREGATION_STRATEGY
          value: "optimized"  # Minimal data for mobile
        - name: IMAGE_SIZE
          value: "thumbnail"  # Smaller images
```

## Production Checklist
- [ ] Services decomposed by business capability
- [ ] API gateway deployed and configured
- [ ] Circuit breakers implemented for external calls
- [ ] Retry policies with exponential backoff
- [ ] Timeouts configured for all service calls
- [ ] Bulkhead pattern for resource isolation
- [ ] Service mesh deployed (optional)
- [ ] Distributed tracing enabled
- [ ] Service-to-service authentication (mTLS)
- [ ] Rate limiting configured
- [ ] Health checks for all services
- [ ] Graceful degradation strategies

## Anti-Patterns to Avoid
- ❌ Distributed monolith (tight coupling)
- ❌ Shared database across services
- ❌ Synchronous request chains (cascading failures)
- ❌ No circuit breakers (cascading failures)
- ❌ Infinite retries (resource exhaustion)
- ❌ No timeouts (hanging requests)
- ❌ Single thread pool (no isolation)
- ❌ Big bang migration (high risk)
- ❌ Generic API for all clients (inefficient)
- ❌ No service boundaries (unclear ownership)

## Integration with Project Architecture

### Service Communication Matrix
```
order-service:
  → payment-service (sync, circuit breaker)
  → inventory-service (sync, circuit breaker)
  → notification-service (async, event)

payment-service:
  → external-payment-gateway (sync, retry + timeout)
  → order-service (async, event)

inventory-service:
  → order-service (async, event)
  → supplier-service (async, event)
```

### Event-Driven Communication
```yaml
# Prefer async events over sync calls
order-service publishes: orders.order.created
  → payment-service subscribes
  → inventory-service subscribes
  → notification-service subscribes

# Sync calls only when immediate response needed
order-service → payment-service (validate payment method)
```

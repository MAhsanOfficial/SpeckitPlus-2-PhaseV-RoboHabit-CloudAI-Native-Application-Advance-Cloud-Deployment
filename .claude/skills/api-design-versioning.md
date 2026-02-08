# API Design & Versioning

## Capabilities
- RESTful API design principles
- API versioning strategies
- OpenAPI/Swagger documentation
- API gateway patterns
- Rate limiting and throttling
- API deprecation management
- Backward compatibility
- API security best practices

## Analysis
Well-designed APIs are the contract between services and clients, enabling independent evolution while maintaining stability. This skill establishes API design principles that ensure usability, maintainability, and backward compatibility. RESTful design provides intuitive, predictable interfaces following HTTP semantics. API versioning enables breaking changes without disrupting existing clients. OpenAPI documentation serves as the single source of truth for API contracts. API gateways centralize cross-cutting concerns like authentication, rate limiting, and routing. Proper deprecation management gives clients time to migrate. Backward compatibility prevents breaking existing integrations. Security best practices protect against common vulnerabilities.

## Implementation Guidelines

### RESTful API Design

#### Resource Naming Conventions
```yaml
# Use nouns, not verbs
✅ Good:
  GET    /api/v1/orders
  POST   /api/v1/orders
  GET    /api/v1/orders/{id}
  PUT    /api/v1/orders/{id}
  DELETE /api/v1/orders/{id}

❌ Bad:
  GET    /api/v1/getOrders
  POST   /api/v1/createOrder
  GET    /api/v1/fetchOrder/{id}

# Use plural nouns for collections
✅ Good: /api/v1/users
❌ Bad:  /api/v1/user

# Use hierarchical relationships
✅ Good: /api/v1/users/{userId}/orders
❌ Bad:  /api/v1/userOrders?userId={userId}

# Use query parameters for filtering
✅ Good: /api/v1/orders?status=pending&limit=10
❌ Bad:  /api/v1/orders/pending/limit/10
```

#### HTTP Methods and Status Codes
```yaml
# HTTP Methods
GET:    Retrieve resource(s) - Idempotent, Safe
POST:   Create new resource - Not idempotent
PUT:    Update/Replace resource - Idempotent
PATCH:  Partial update - Not idempotent
DELETE: Remove resource - Idempotent

# Success Status Codes
200 OK:              Successful GET, PUT, PATCH, DELETE
201 Created:         Successful POST (resource created)
202 Accepted:        Async operation accepted
204 No Content:      Successful DELETE (no response body)

# Client Error Status Codes
400 Bad Request:     Invalid request syntax/data
401 Unauthorized:    Missing or invalid authentication
403 Forbidden:       Authenticated but not authorized
404 Not Found:       Resource doesn't exist
409 Conflict:        Resource conflict (duplicate, version mismatch)
422 Unprocessable:   Validation errors
429 Too Many Requests: Rate limit exceeded

# Server Error Status Codes
500 Internal Server Error: Unexpected server error
502 Bad Gateway:          Upstream service error
503 Service Unavailable:  Service temporarily down
504 Gateway Timeout:      Upstream service timeout
```

### API Versioning Strategies

#### URL Path Versioning (Recommended)
```python
from fastapi import FastAPI, APIRouter

app = FastAPI()

# Version 1 API
v1_router = APIRouter(prefix="/api/v1")

@v1_router.get("/orders")
async def get_orders_v1():
    return {"version": "v1", "orders": []}

@v1_router.post("/orders")
async def create_order_v1(order: OrderV1):
    return {"version": "v1", "orderId": "123"}

# Version 2 API (breaking changes)
v2_router = APIRouter(prefix="/api/v2")

@v2_router.get("/orders")
async def get_orders_v2():
    # New response format with additional fields
    return {
        "version": "v2",
        "orders": [],
        "pagination": {"page": 1, "total": 0}
    }

@v2_router.post("/orders")
async def create_order_v2(order: OrderV2):
    # New request format with required fields
    return {
        "version": "v2",
        "orderId": "123",
        "status": "pending"
    }

app.include_router(v1_router)
app.include_router(v2_router)
```

#### Header Versioning (Alternative)
```python
from fastapi import FastAPI, Header, HTTPException

app = FastAPI()

@app.get("/api/orders")
async def get_orders(api_version: str = Header(default="v1", alias="X-API-Version")):
    if api_version == "v1":
        return {"version": "v1", "orders": []}
    elif api_version == "v2":
        return {"version": "v2", "orders": [], "pagination": {}}
    else:
        raise HTTPException(status_code=400, detail="Unsupported API version")
```

#### Content Negotiation (Alternative)
```python
from fastapi import FastAPI, Request

app = FastAPI()

@app.get("/api/orders")
async def get_orders(request: Request):
    accept_header = request.headers.get("Accept", "")

    if "application/vnd.api.v1+json" in accept_header:
        return {"version": "v1", "orders": []}
    elif "application/vnd.api.v2+json" in accept_header:
        return {"version": "v2", "orders": [], "pagination": {}}
    else:
        # Default to latest version
        return {"version": "v2", "orders": [], "pagination": {}}
```

### OpenAPI Documentation

#### FastAPI Automatic Documentation
```python
from fastapi import FastAPI, Query, Path, Body
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

app = FastAPI(
    title="Order Management API",
    description="API for managing orders and payments",
    version="2.0.0",
    contact={
        "name": "API Support",
        "email": "api@example.com"
    },
    license_info={
        "name": "MIT"
    }
)

class OrderStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    cancelled = "cancelled"

class OrderItem(BaseModel):
    product_id: str = Field(..., description="Product identifier")
    quantity: int = Field(..., gt=0, description="Quantity ordered")
    price: float = Field(..., gt=0, description="Unit price")

class Order(BaseModel):
    order_id: Optional[str] = Field(None, description="Order identifier")
    user_id: str = Field(..., description="User identifier")
    items: List[OrderItem] = Field(..., description="Order items")
    total: float = Field(..., gt=0, description="Total order amount")
    status: OrderStatus = Field(default=OrderStatus.pending)

    class Config:
        schema_extra = {
            "example": {
                "user_id": "user-123",
                "items": [
                    {"product_id": "prod-456", "quantity": 2, "price": 29.99}
                ],
                "total": 59.98,
                "status": "pending"
            }
        }

@app.post(
    "/api/v2/orders",
    response_model=Order,
    status_code=201,
    summary="Create a new order",
    description="Creates a new order for the authenticated user",
    response_description="The created order with assigned ID",
    tags=["Orders"]
)
async def create_order(
    order: Order = Body(..., description="Order details")
):
    """
    Create a new order with the following information:

    - **user_id**: Unique identifier for the user
    - **items**: List of products and quantities
    - **total**: Total order amount
    - **status**: Order status (defaults to pending)

    Returns the created order with an assigned order_id.
    """
    order.order_id = "ord-" + str(uuid.uuid4())
    return order

@app.get(
    "/api/v2/orders",
    response_model=List[Order],
    summary="List orders",
    description="Retrieve a list of orders with optional filtering",
    tags=["Orders"]
)
async def list_orders(
    status: Optional[OrderStatus] = Query(None, description="Filter by status"),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip")
):
    """
    Retrieve a paginated list of orders.

    Query parameters:
    - **status**: Filter orders by status
    - **limit**: Maximum number of orders to return (1-100)
    - **offset**: Number of orders to skip for pagination
    """
    return []

# Access documentation at:
# - Swagger UI: http://localhost:8000/docs
# - ReDoc: http://localhost:8000/redoc
# - OpenAPI JSON: http://localhost:8000/openapi.json
```

### API Deprecation Management

#### Deprecation Headers
```python
from fastapi import FastAPI, Response
from datetime import datetime, timedelta

app = FastAPI()

@app.get("/api/v1/orders")
async def get_orders_v1_deprecated(response: Response):
    # Add deprecation headers
    sunset_date = (datetime.utcnow() + timedelta(days=90)).strftime("%a, %d %b %Y %H:%M:%S GMT")

    response.headers["Deprecation"] = "true"
    response.headers["Sunset"] = sunset_date
    response.headers["Link"] = '</api/v2/orders>; rel="successor-version"'
    response.headers["X-API-Warn"] = "This API version is deprecated and will be removed on " + sunset_date

    return {"version": "v1", "orders": []}
```

#### Deprecation Notice in Response
```python
@app.get("/api/v1/orders")
async def get_orders_v1_with_notice():
    return {
        "version": "v1",
        "deprecation_notice": {
            "deprecated": True,
            "sunset_date": "2024-04-15",
            "migration_guide": "https://docs.example.com/api/v1-to-v2-migration",
            "successor_version": "/api/v2/orders"
        },
        "orders": []
    }
```

### Rate Limiting

#### Token Bucket Algorithm
```python
from fastapi import FastAPI, HTTPException, Request
from datetime import datetime, timedelta
import redis

app = FastAPI()
redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)

async def rate_limit(request: Request, limit: int = 100, window: int = 60):
    """
    Rate limit: {limit} requests per {window} seconds
    """
    client_id = request.client.host
    key = f"rate_limit:{client_id}"

    # Get current count
    current = redis_client.get(key)

    if current is None:
        # First request in window
        redis_client.setex(key, window, 1)
        return

    if int(current) >= limit:
        # Rate limit exceeded
        ttl = redis_client.ttl(key)
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Try again in {ttl} seconds.",
            headers={
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(int(datetime.utcnow().timestamp()) + ttl),
                "Retry-After": str(ttl)
            }
        )

    # Increment counter
    redis_client.incr(key)

@app.get("/api/v2/orders")
async def get_orders(request: Request):
    await rate_limit(request, limit=100, window=60)
    return {"orders": []}
```

### Backward Compatibility

#### Additive Changes (Safe)
```python
# Version 1: Original
class OrderV1(BaseModel):
    order_id: str
    user_id: str
    total: float

# Version 1.1: Add optional field (backward compatible)
class OrderV1_1(BaseModel):
    order_id: str
    user_id: str
    total: float
    status: Optional[str] = "pending"  # New optional field
    created_at: Optional[datetime] = None  # New optional field
```

#### Breaking Changes (Require New Version)
```python
# Version 1: Original
class OrderV1(BaseModel):
    order_id: str
    user_id: str
    total: float

# Version 2: Breaking changes
class OrderV2(BaseModel):
    order_id: str
    user_id: str
    items: List[OrderItem]  # New required field
    subtotal: float  # Renamed from 'total'
    tax: float  # New required field
    total: float  # Now calculated field
```

## Production Checklist
- [ ] API follows RESTful design principles
- [ ] Consistent naming conventions used
- [ ] Proper HTTP methods and status codes
- [ ] API versioning strategy implemented
- [ ] OpenAPI documentation generated
- [ ] API documentation accessible (Swagger UI)
- [ ] Rate limiting configured
- [ ] Authentication and authorization implemented
- [ ] Input validation on all endpoints
- [ ] Error responses follow consistent format
- [ ] Deprecation policy defined
- [ ] Backward compatibility maintained
- [ ] API gateway deployed

## Anti-Patterns to Avoid
- ❌ Using verbs in URLs (/getOrders)
- ❌ No API versioning (breaking changes break clients)
- ❌ Inconsistent response formats
- ❌ No rate limiting (abuse risk)
- ❌ No API documentation
- ❌ Breaking changes without version bump
- ❌ No deprecation warnings
- ❌ Exposing internal implementation details
- ❌ No input validation (security risk)
- ❌ Inconsistent error responses

## Integration with Project Architecture

### API Gateway Pattern
```yaml
# Kong/NGINX routes to versioned APIs
Routes:
  /api/v1/* → order-service-v1:8080
  /api/v2/* → order-service-v2:8080

Plugins:
  - Rate limiting (100 req/min per user)
  - JWT authentication
  - Request/response logging
  - CORS handling
```

### Versioning Strategy
```yaml
# Maintain multiple versions simultaneously
Versions:
  v1: Deprecated (sunset: 2024-06-01)
  v2: Current stable
  v3: Beta (preview)

Migration Path:
  1. Release v2 (v1 still supported)
  2. Announce v1 deprecation (90-day notice)
  3. Provide migration guide
  4. Monitor v1 usage decline
  5. Remove v1 after sunset date
```

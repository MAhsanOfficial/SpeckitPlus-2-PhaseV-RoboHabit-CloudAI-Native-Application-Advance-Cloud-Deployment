# API Gateway Contract

**Service**: API Gateway
**Version**: 1.0
**Base URL**: `/api/v1`
**Authentication**: JWT Bearer Token (required for all endpoints)

---

## Authentication

All API requests MUST include a valid JWT token in the Authorization header:

```
Authorization: Bearer <jwt-token>
```

**Token Validation**:
- Token MUST be signed with the shared JWT_SECRET
- Token MUST contain `userId` claim
- Token MUST not be expired

**Error Response** (401 Unauthorized):
```json
{
  "error": "unauthorized",
  "message": "Invalid or missing authentication token"
}
```

---

## Habit Management Endpoints

### POST /api/v1/habits

Create a new habit.

**Request**:
```json
{
  "name": "Morning Exercise",
  "description": "30 minutes of cardio",
  "frequency": "daily"
}
```

**Validation**:
- `name`: Required, 1-100 characters
- `description`: Optional, 0-500 characters
- `frequency`: Required, must be "daily"

**Response** (201 Created):
```json
{
  "habitId": "789e0123-e89b-12d3-a456-426614174000",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "name": "Morning Exercise",
  "description": "30 minutes of cardio",
  "frequency": "daily",
  "createdAt": "2026-02-01T12:00:00.000Z"
}
```

**Error Responses**:
- 400 Bad Request: Invalid input
- 401 Unauthorized: Missing or invalid token
- 500 Internal Server Error: Service unavailable

---

### GET /api/v1/habits

List all habits for the authenticated user.

**Query Parameters**:
- `includeDeleted`: boolean (default: false)

**Response** (200 OK):
```json
{
  "habits": [
    {
      "habitId": "789e0123-e89b-12d3-a456-426614174000",
      "name": "Morning Exercise",
      "description": "30 minutes of cardio",
      "frequency": "daily",
      "createdAt": "2026-02-01T12:00:00.000Z",
      "updatedAt": "2026-02-01T12:00:00.000Z"
    }
  ],
  "total": 1
}
```

---

### GET /api/v1/habits/{habitId}

Get a specific habit by ID.

**Path Parameters**:
- `habitId`: UUID v4

**Response** (200 OK):
```json
{
  "habitId": "789e0123-e89b-12d3-a456-426614174000",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "name": "Morning Exercise",
  "description": "30 minutes of cardio",
  "frequency": "daily",
  "createdAt": "2026-02-01T12:00:00.000Z",
  "updatedAt": "2026-02-01T12:00:00.000Z"
}
```

**Error Responses**:
- 404 Not Found: Habit does not exist or does not belong to user

---

### PUT /api/v1/habits/{habitId}

Update a habit.

**Path Parameters**:
- `habitId`: UUID v4

**Request**:
```json
{
  "name": "Morning Workout",
  "description": "45 minutes of cardio and strength training"
}
```

**Response** (200 OK):
```json
{
  "habitId": "789e0123-e89b-12d3-a456-426614174000",
  "name": "Morning Workout",
  "description": "45 minutes of cardio and strength training",
  "updatedAt": "2026-02-01T13:00:00.000Z"
}
```

---

### DELETE /api/v1/habits/{habitId}

Delete a habit (soft delete).

**Path Parameters**:
- `habitId`: UUID v4

**Response** (204 No Content)

**Error Responses**:
- 404 Not Found: Habit does not exist or does not belong to user

---

## Completion Management Endpoints

### POST /api/v1/completions

Record a habit completion.

**Request**:
```json
{
  "habitId": "789e0123-e89b-12d3-a456-426614174000",
  "date": "2026-02-01",
  "status": "completed"
}
```

**Validation**:
- `habitId`: Required, must be a valid UUID v4
- `date`: Required, must be in YYYY-MM-DD format
- `status`: Required, must be "completed" or "incomplete"

**Response** (201 Created):
```json
{
  "completionId": "890e1234-e89b-12d3-a456-426614174000",
  "habitId": "789e0123-e89b-12d3-a456-426614174000",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "date": "2026-02-01",
  "status": "completed",
  "completedAt": "2026-02-01T15:00:00.000Z"
}
```

---

### PUT /api/v1/completions/{completionId}

Update a completion status.

**Path Parameters**:
- `completionId`: UUID v4

**Request**:
```json
{
  "status": "incomplete"
}
```

**Response** (200 OK):
```json
{
  "completionId": "890e1234-e89b-12d3-a456-426614174000",
  "status": "incomplete",
  "updatedAt": "2026-02-01T16:00:00.000Z"
}
```

---

### GET /api/v1/completions

Get completions for the authenticated user.

**Query Parameters**:
- `habitId`: UUID v4 (optional, filter by habit)
- `startDate`: YYYY-MM-DD (optional, default: 30 days ago)
- `endDate`: YYYY-MM-DD (optional, default: today)

**Response** (200 OK):
```json
{
  "completions": [
    {
      "completionId": "890e1234-e89b-12d3-a456-426614174000",
      "habitId": "789e0123-e89b-12d3-a456-426614174000",
      "habitName": "Morning Exercise",
      "date": "2026-02-01",
      "status": "completed",
      "completedAt": "2026-02-01T15:00:00.000Z"
    }
  ],
  "total": 1
}
```

---

## Analytics Endpoints

### GET /api/v1/analytics/streaks

Get streak information for all habits.

**Query Parameters**:
- `habitId`: UUID v4 (optional, filter by habit)

**Response** (200 OK):
```json
{
  "streaks": [
    {
      "habitId": "789e0123-e89b-12d3-a456-426614174000",
      "habitName": "Morning Exercise",
      "currentStreak": 7,
      "longestStreak": 15,
      "lastCompletionDate": "2026-02-01"
    }
  ]
}
```

---

### GET /api/v1/analytics/reports/weekly

Get weekly completion report.

**Query Parameters**:
- `week`: ISO week (e.g., "2026-W05", default: current week)

**Response** (200 OK):
```json
{
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "type": "weekly",
  "period": "2026-W05",
  "startDate": "2026-01-27",
  "endDate": "2026-02-02",
  "habits": [
    {
      "habitId": "789e0123-e89b-12d3-a456-426614174000",
      "habitName": "Morning Exercise",
      "completions": 5,
      "totalDays": 7,
      "completionRate": 0.71
    }
  ],
  "overallCompletionRate": 0.71,
  "generatedAt": "2026-02-02T00:00:00.000Z"
}
```

---

### GET /api/v1/analytics/reports/monthly

Get monthly completion report.

**Query Parameters**:
- `month`: YYYY-MM (e.g., "2026-02", default: current month)

**Response** (200 OK):
```json
{
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "type": "monthly",
  "period": "2026-02",
  "startDate": "2026-02-01",
  "endDate": "2026-02-28",
  "habits": [
    {
      "habitId": "789e0123-e89b-12d3-a456-426614174000",
      "habitName": "Morning Exercise",
      "completions": 20,
      "totalDays": 28,
      "completionRate": 0.71
    }
  ],
  "overallCompletionRate": 0.71,
  "generatedAt": "2026-03-01T00:00:00.000Z"
}
```

---

## Notification Endpoints

### GET /api/v1/notifications

Get notifications for the authenticated user.

**Query Parameters**:
- `limit`: integer (default: 20, max: 100)
- `offset`: integer (default: 0)
- `unreadOnly`: boolean (default: false)

**Response** (200 OK):
```json
{
  "notifications": [
    {
      "notificationId": "990e2345-e89b-12d3-a456-426614174000",
      "type": "streak_milestone",
      "title": "7-Day Streak!",
      "message": "Congratulations! You've completed Morning Exercise for 7 days in a row!",
      "data": {
        "habitId": "789e0123-e89b-12d3-a456-426614174000",
        "milestone": 7
      },
      "status": "sent",
      "createdAt": "2026-02-01T15:00:35.000Z",
      "readAt": null
    }
  ],
  "total": 1,
  "unreadCount": 1
}
```

---

### PUT /api/v1/notifications/{notificationId}/read

Mark a notification as read.

**Path Parameters**:
- `notificationId`: UUID v4

**Response** (200 OK):
```json
{
  "notificationId": "990e2345-e89b-12d3-a456-426614174000",
  "status": "read",
  "readAt": "2026-02-01T16:00:00.000Z"
}
```

---

## Health Endpoints

### GET /health

Health check endpoint (no authentication required).

**Response** (200 OK):
```json
{
  "status": "healthy",
  "timestamp": "2026-02-01T12:00:00.000Z",
  "services": {
    "habit-service": "healthy",
    "completion-service": "healthy",
    "analytics-service": "healthy",
    "notification-service": "healthy"
  }
}
```

---

### GET /ready

Readiness check endpoint (no authentication required).

**Response** (200 OK):
```json
{
  "status": "ready",
  "timestamp": "2026-02-01T12:00:00.000Z"
}
```

---

## Error Response Format

All error responses follow this format:

```json
{
  "error": "error_code",
  "message": "Human-readable error message",
  "details": {
    // Optional additional context
  },
  "timestamp": "2026-02-01T12:00:00.000Z",
  "path": "/api/v1/habits",
  "correlationId": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Common Error Codes**:
- `unauthorized`: Missing or invalid authentication token
- `forbidden`: User does not have permission to access resource
- `not_found`: Resource does not exist
- `bad_request`: Invalid input or validation error
- `conflict`: Resource already exists or state conflict
- `internal_error`: Unexpected server error
- `service_unavailable`: Downstream service unavailable

---

## Rate Limiting

**Limits**:
- 100 requests per minute per user
- 1000 requests per hour per user

**Headers**:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1643724000
```

**Error Response** (429 Too Many Requests):
```json
{
  "error": "rate_limit_exceeded",
  "message": "Rate limit exceeded. Please try again later.",
  "retryAfter": 60
}
```

---

## Versioning

API versioning is handled via URL path (`/api/v1`, `/api/v2`, etc.).

**Deprecation Policy**:
- New versions are introduced with breaking changes
- Old versions are supported for at least 6 months after new version release
- Deprecation warnings are included in response headers:
  ```
  X-API-Deprecated: true
  X-API-Sunset: 2026-08-01T00:00:00Z
  ```

---

## CORS

**Allowed Origins**:
- `http://localhost:3000` (development)
- `https://app.habittracker.com` (production)

**Allowed Methods**: GET, POST, PUT, DELETE, OPTIONS

**Allowed Headers**: Authorization, Content-Type, X-Correlation-Id

**Exposed Headers**: X-RateLimit-*, X-API-*

---

## Request/Response Examples

### Example: Create Habit and Record Completion

**Step 1: Create Habit**
```bash
curl -X POST http://localhost:8080/api/v1/habits \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Morning Exercise",
    "description": "30 minutes of cardio",
    "frequency": "daily"
  }'
```

**Response**:
```json
{
  "habitId": "789e0123-e89b-12d3-a456-426614174000",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "name": "Morning Exercise",
  "description": "30 minutes of cardio",
  "frequency": "daily",
  "createdAt": "2026-02-01T12:00:00.000Z"
}
```

**Step 2: Record Completion**
```bash
curl -X POST http://localhost:8080/api/v1/completions \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "habitId": "789e0123-e89b-12d3-a456-426614174000",
    "date": "2026-02-01",
    "status": "completed"
  }'
```

**Response**:
```json
{
  "completionId": "890e1234-e89b-12d3-a456-426614174000",
  "habitId": "789e0123-e89b-12d3-a456-426614174000",
  "userId": "123e4567-e89b-12d3-a456-426614174000",
  "date": "2026-02-01",
  "status": "completed",
  "completedAt": "2026-02-01T15:00:00.000Z"
}
```

**Step 3: Check Streak**
```bash
curl -X GET "http://localhost:8080/api/v1/analytics/streaks?habitId=789e0123-e89b-12d3-a456-426614174000" \
  -H "Authorization: Bearer <token>"
```

**Response**:
```json
{
  "streaks": [
    {
      "habitId": "789e0123-e89b-12d3-a456-426614174000",
      "habitName": "Morning Exercise",
      "currentStreak": 1,
      "longestStreak": 1,
      "lastCompletionDate": "2026-02-01"
    }
  ]
}
```

---

**This API contract is the authoritative source for API Gateway endpoints. All client applications MUST use these endpoints as specified.**

# Skill: Microservices Decomposition

**Domain**: Software Architecture
**Complexity**: Expert
**Prerequisites**: Domain-Driven Design, Event-driven architecture, Distributed systems
**Related Skills**: EventModeling, DaprIntegration, AsyncPatterns

## Description

Microservices Decomposition is the discipline of breaking down monolithic applications into independently deployable, loosely coupled microservices. This skill encompasses domain-driven design, bounded contexts, service boundaries, data ownership, and communication patterns for scalable, maintainable distributed systems.

## Core Capabilities

### 1. Domain-Driven Design (DDD)

**Objective**: Identify service boundaries aligned with business domains.

**Domain Analysis Process**:

```
1. Identify Core Domain
   ↓
2. Map Subdomains
   ↓
3. Define Bounded Contexts
   ↓
4. Establish Context Maps
   ↓
5. Design Aggregates
   ↓
6. Define Domain Events
```

**Example: Habit Tracker Domain Model**

```
Core Domain: Habit Management
├── Subdomain: Habit Tracking
│   ├── Bounded Context: Habit Service
│   │   ├── Aggregates:
│   │   │   ├── Habit (Root)
│   │   │   │   ├── HabitId
│   │   │   │   ├── Title
│   │   │   │   ├── Description
│   │   │   │   ├── Frequency
│   │   │   │   └── Status
│   │   │   └── Completion (Entity)
│   │   │       ├── CompletionId
│   │   │       ├── HabitId
│   │   │       ├── CompletedAt
│   │   │       └── Note
│   │   └── Domain Events:
│   │       ├── HabitCreated
│   │       ├── HabitCompleted
│   │       ├── HabitUpdated
│   │       └── HabitDeleted
│   │
├── Subdomain: Analytics
│   ├── Bounded Context: Analytics Service
│   │   ├── Aggregates:
│   │   │   ├── Streak (Root)
│   │   │   │   ├── StreakId
│   │   │   │   ├── HabitId
│   │   │   │   ├── UserId
│   │   │   │   ├── CurrentStreak
│   │   │   │   ├── LongestStreak
│   │   │   │   └── LastCompletedAt
│   │   │   └── Report (Entity)
│   │   │       ├── ReportId
│   │   │       ├── UserId
│   │   │       ├── Period
│   │   │       └── Metrics
│   │   └── Domain Events:
│   │       ├── StreakCalculated
│   │       ├── ReportGenerated
│   │       └── MilestoneAchieved
│   │
└── Subdomain: Notifications
    ├── Bounded Context: Notification Service
    │   ├── Aggregates:
    │   │   └── Notification (Root)
    │   │       ├── NotificationId
    │   │       ├── UserId
    │   │       ├── Type
    │   │       ├── Content
    │   │       ├── Status
    │   │       └── SentAt
    │   └── Domain Events:
    │       ├── NotificationScheduled
    │       ├── NotificationSent
    │       └── NotificationFailed
```

**Bounded Context Canvas**:

```yaml
# Habit Service Bounded Context
Name: Habit Service
Description: Manages habit creation, tracking, and completion

Business Value:
  - Core domain functionality
  - Primary user interaction point
  - Critical for user retention

Ubiquitous Language:
  - Habit: A recurring activity users want to track
  - Completion: A single instance of completing a habit
  - Streak: Consecutive days of habit completion
  - Frequency: How often a habit should be completed (daily, weekly, etc.)

Responsibilities:
  - Create, read, update, delete habits
  - Record habit completions
  - Validate habit data
  - Enforce business rules (frequency, validation)

Data Ownership:
  - habits table (full ownership)
  - completions table (full ownership)

Domain Events Published:
  - HabitCreated
  - HabitCompleted
  - HabitUpdated
  - HabitDeleted

Domain Events Consumed:
  - None (no dependencies on other services)

Dependencies:
  - Database: PostgreSQL
  - State Store: Redis (via Dapr)
  - Event Bus: Kafka (via Dapr Pub/Sub)

API Contracts:
  - REST API: /api/habits/*
  - gRPC: HabitService (for service-to-service)

Team Ownership:
  - Team: Habit Team
  - Tech Lead: John Doe
  - Product Owner: Jane Smith
```

### 2. Service Boundary Identification

**Objective**: Define clear service boundaries with minimal coupling.

**Service Boundary Criteria**:

1. **Business Capability Alignment**
   - Each service represents a distinct business capability
   - Service boundaries align with organizational structure (Conway's Law)

2. **Data Ownership**
   - Each service owns its data exclusively
   - No shared databases between services
   - Data access only via service APIs or events

3. **Independent Deployability**
   - Services can be deployed independently
   - No tight coupling requiring coordinated deployments
   - Backward compatibility maintained

4. **Team Autonomy**
   - Each service owned by a single team
   - Team can make technology choices independently
   - Clear ownership and accountability

5. **Scalability Requirements**
   - Services with different scaling needs separated
   - High-traffic services isolated from low-traffic ones

**Service Decomposition Example**:

```python
# BEFORE: Monolithic Habit Tracker
class HabitTrackerMonolith:
    """Single service handling everything"""

    def create_habit(self, user_id: str, habit_data: dict):
        # Create habit
        habit = self.db.create_habit(user_id, habit_data)

        # Calculate initial streak
        streak = self.calculate_streak(habit.id, user_id)

        # Send welcome notification
        self.send_notification(user_id, f"Habit {habit.title} created!")

        # Update analytics
        self.update_user_stats(user_id)

        return habit

    def complete_habit(self, habit_id: str, user_id: str):
        # Mark complete
        completion = self.db.create_completion(habit_id, user_id)

        # Update streak
        streak = self.calculate_streak(habit_id, user_id)

        # Send notification
        self.send_notification(user_id, f"Streak: {streak} days!")

        # Update analytics
        self.update_user_stats(user_id)

        return completion

# AFTER: Microservices Architecture

# Service 1: Habit Service (Core Domain)
class HabitService:
    """Manages habit lifecycle"""

    async def create_habit(self, user_id: str, habit_data: dict):
        # Create habit (single responsibility)
        habit = await self.db.create_habit(user_id, habit_data)

        # Publish event (loose coupling)
        await self.event_publisher.publish(
            "habit.habit.events",
            HabitCreatedEvent(
                habit_id=habit.id,
                user_id=user_id,
                title=habit.title,
                frequency=habit.frequency
            )
        )

        return habit

    async def complete_habit(self, habit_id: str, user_id: str):
        # Mark complete (single responsibility)
        completion = await self.db.create_completion(habit_id, user_id)

        # Publish event (loose coupling)
        await self.event_publisher.publish(
            "habit.habit.events",
            HabitCompletedEvent(
                habit_id=habit_id,
                user_id=user_id,
                completed_at=completion.completed_at
            )
        )

        return completion

# Service 2: Analytics Service (Supporting Domain)
class AnalyticsService:
    """Calculates streaks and generates reports"""

    @event_handler("habit.habit.events", "HabitCompleted")
    async def handle_habit_completed(self, event: HabitCompletedEvent):
        # Calculate streak (independent processing)
        streak = await self.calculate_streak(
            event.habit_id,
            event.user_id
        )

        # Store streak (own data)
        await self.db.update_streak(
            habit_id=event.habit_id,
            user_id=event.user_id,
            current_streak=streak.current,
            longest_streak=streak.longest
        )

        # Publish event (loose coupling)
        await self.event_publisher.publish(
            "analytics.streak.events",
            StreakCalculatedEvent(
                habit_id=event.habit_id,
                user_id=event.user_id,
                current_streak=streak.current,
                longest_streak=streak.longest
            )
        )

# Service 3: Notification Service (Generic Subdomain)
class NotificationService:
    """Sends notifications to users"""

    @event_handler("habit.habit.events", "HabitCreated")
    async def handle_habit_created(self, event: HabitCreatedEvent):
        # Send welcome notification (independent processing)
        await self.send_notification(
            user_id=event.user_id,
            type="habit_created",
            content=f"Habit '{event.title}' created! Let's build a streak!"
        )

    @event_handler("analytics.streak.events", "StreakCalculated")
    async def handle_streak_calculated(self, event: StreakCalculatedEvent):
        # Send streak notification (independent processing)
        if event.current_streak % 7 == 0:  # Weekly milestone
            await self.send_notification(
                user_id=event.user_id,
                type="streak_milestone",
                content=f"Amazing! {event.current_streak} day streak!"
            )
```

### 3. Data Ownership & Management

**Objective**: Ensure each service owns its data exclusively.

**Data Ownership Principles**:

1. **Database per Service**
   - Each service has its own database
   - No shared tables between services
   - Schema changes don't affect other services

2. **Data Duplication is OK**
   - Duplicate data across services for autonomy
   - Use eventual consistency via events
   - Optimize for service independence

3. **Reference Data by ID**
   - Store only IDs of entities from other services
   - Fetch full data via API or events when needed
   - Avoid foreign key constraints across services

**Data Ownership Example**:

```sql
-- Habit Service Database (owns habit data)
CREATE TABLE habits (
    id UUID PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,  -- Reference to User Service
    title VARCHAR(255) NOT NULL,
    description TEXT,
    frequency VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);

CREATE TABLE completions (
    id UUID PRIMARY KEY,
    habit_id UUID NOT NULL REFERENCES habits(id),
    user_id VARCHAR(255) NOT NULL,
    completed_at TIMESTAMP NOT NULL,
    note TEXT,
    created_at TIMESTAMP NOT NULL
);

-- Analytics Service Database (owns analytics data)
CREATE TABLE streaks (
    id UUID PRIMARY KEY,
    habit_id UUID NOT NULL,  -- Reference to Habit Service (no FK constraint)
    user_id VARCHAR(255) NOT NULL,
    current_streak INTEGER NOT NULL DEFAULT 0,
    longest_streak INTEGER NOT NULL DEFAULT 0,
    last_completed_at TIMESTAMP,
    updated_at TIMESTAMP NOT NULL
);

-- Denormalized habit data for analytics (eventual consistency)
CREATE TABLE habit_snapshots (
    habit_id UUID PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    title VARCHAR(255) NOT NULL,  -- Duplicated from Habit Service
    frequency VARCHAR(50) NOT NULL,  -- Duplicated from Habit Service
    last_synced_at TIMESTAMP NOT NULL
);

CREATE TABLE reports (
    id UUID PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    period VARCHAR(50) NOT NULL,
    total_habits INTEGER NOT NULL,
    total_completions INTEGER NOT NULL,
    average_streak FLOAT NOT NULL,
    generated_at TIMESTAMP NOT NULL
);

-- Notification Service Database (owns notification data)
CREATE TABLE notifications (
    id UUID PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    type VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    status VARCHAR(50) NOT NULL,
    sent_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL
);

-- Denormalized user data for notifications (eventual consistency)
CREATE TABLE user_preferences (
    user_id VARCHAR(255) PRIMARY KEY,
    email VARCHAR(255),  -- Duplicated from User Service
    notification_enabled BOOLEAN NOT NULL DEFAULT true,
    last_synced_at TIMESTAMP NOT NULL
);
```

**Data Synchronization via Events**:

```python
# Analytics Service: Sync habit data via events
@event_handler("habit.habit.events", "HabitCreated")
async def sync_habit_created(event: HabitCreatedEvent):
    """Sync habit data to analytics service"""
    await self.db.upsert_habit_snapshot(
        habit_id=event.habit_id,
        user_id=event.user_id,
        title=event.title,
        frequency=event.frequency,
        last_synced_at=datetime.now(timezone.utc)
    )

@event_handler("habit.habit.events", "HabitUpdated")
async def sync_habit_updated(event: HabitUpdatedEvent):
    """Update habit snapshot when habit changes"""
    await self.db.upsert_habit_snapshot(
        habit_id=event.habit_id,
        user_id=event.user_id,
        title=event.title,
        frequency=event.frequency,
        last_synced_at=datetime.now(timezone.utc)
    )

@event_handler("habit.habit.events", "HabitDeleted")
async def sync_habit_deleted(event: HabitDeletedEvent):
    """Remove habit snapshot when habit deleted"""
    await self.db.delete_habit_snapshot(event.habit_id)
```

### 4. Communication Patterns

**Objective**: Choose appropriate communication patterns for service interactions.

**Communication Pattern Decision Matrix**:

| Pattern | Use Case | Pros | Cons |
|---------|----------|------|------|
| **Synchronous REST** | Query operations, CRUD | Simple, familiar | Tight coupling, blocking |
| **Synchronous gRPC** | Service-to-service calls | Fast, type-safe | Requires proto definitions |
| **Async Events** | State changes, notifications | Loose coupling, scalable | Eventual consistency |
| **Request-Reply** | Async queries | Non-blocking | Complex implementation |

**Pattern Examples**:

```python
# Pattern 1: Synchronous REST (Query)
@app.get("/habits/{habit_id}")
async def get_habit(habit_id: str, user_id: str):
    """Synchronous query - immediate response needed"""
    habit = await db.fetch_one(
        "SELECT * FROM habits WHERE id = $1 AND user_id = $2",
        habit_id, user_id
    )

    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    return habit

# Pattern 2: Async Events (Command)
@app.post("/habits/{habit_id}/complete", status_code=202)
async def complete_habit(habit_id: str, user_id: str):
    """Async command - immediate response not needed"""

    # Validate (fast synchronous check)
    habit = await db.fetch_one(
        "SELECT * FROM habits WHERE id = $1 AND user_id = $2",
        habit_id, user_id
    )

    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    # Publish event (async processing)
    event_id = await event_publisher.publish(
        "habit.habit.events",
        HabitCompletedEvent(
            habit_id=habit_id,
            user_id=user_id,
            completed_at=datetime.now(timezone.utc).isoformat()
        )
    )

    # Return immediately
    return {
        "status": "accepted",
        "event_id": event_id,
        "message": "Habit completion is being processed"
    }

# Pattern 3: Service-to-Service (Dapr Service Invocation)
async def get_user_profile(user_id: str) -> dict:
    """Call User Service via Dapr"""
    response = await dapr_client.invoke_method(
        app_id="user-service",
        method_name=f"users/{user_id}",
        http_verb="GET"
    )

    return response.json()

# Pattern 4: Request-Reply (Async Query)
@app.post("/analytics/generate-report", status_code=202)
async def generate_report(user_id: str, period: str):
    """Async query - result available later"""
    job_id = str(uuid.uuid4())

    # Publish request event
    await event_publisher.publish(
        "analytics.requests",
        ReportRequestedEvent(
            job_id=job_id,
            user_id=user_id,
            period=period
        )
    )

    return {
        "job_id": job_id,
        "status": "processing",
        "status_url": f"/analytics/reports/{job_id}"
    }

@event_handler("analytics.responses", "ReportGenerated")
async def handle_report_generated(event: ReportGeneratedEvent):
    """Store report result"""
    await db.update_job_status(
        job_id=event.job_id,
        status="completed",
        result=event.report
    )
```

### 5. Service Sizing Guidelines

**Objective**: Determine appropriate service granularity.

**Service Sizing Principles**:

1. **Start Larger, Split Later**
   - Begin with fewer, larger services
   - Split when clear boundaries emerge
   - Avoid premature decomposition

2. **Team Size Alignment**
   - One service per team (or team per service)
   - Service size matches team capacity
   - Clear ownership and accountability

3. **Deployment Frequency**
   - Services with different release cycles separated
   - High-change areas isolated from stable areas

4. **Scaling Requirements**
   - Services with different scaling needs separated
   - Resource-intensive operations isolated

**Service Sizing Examples**:

```
Too Fine-Grained (Nano-services):
❌ HabitCreationService
❌ HabitUpdateService
❌ HabitDeletionService
❌ HabitQueryService
❌ CompletionCreationService
❌ CompletionQueryService

Too Coarse-Grained (Monolith):
❌ HabitTrackerService (handles everything)

Right-Sized (Microservices):
✅ HabitService (habits + completions)
✅ AnalyticsService (streaks + reports)
✅ NotificationService (all notifications)
✅ UserService (user management)
```

### 6. Migration Strategy

**Objective**: Migrate from monolith to microservices incrementally.

**Strangler Fig Pattern**:

```
Phase 1: Identify Seams
├── Analyze monolith for natural boundaries
├── Identify high-value, low-risk candidates
└── Create migration roadmap

Phase 2: Extract Service
├── Create new microservice
├── Implement service functionality
├── Add event publishing
└── Deploy alongside monolith

Phase 3: Route Traffic
├── Add API Gateway
├── Route new requests to microservice
├── Keep monolith for existing functionality
└── Monitor and validate

Phase 4: Migrate Data
├── Sync data between monolith and service
├── Implement dual-write pattern
├── Validate data consistency
└── Switch to service as source of truth

Phase 5: Decommission
├── Remove monolith functionality
├── Clean up dual-write logic
├── Archive monolith code
└── Celebrate! 🎉
```

**Migration Example**:

```python
# Phase 1: Monolith (Before)
class HabitTrackerMonolith:
    def complete_habit(self, habit_id: str, user_id: str):
        completion = self.db.create_completion(habit_id, user_id)
        streak = self.calculate_streak(habit_id, user_id)
        self.send_notification(user_id, f"Streak: {streak}")
        return completion

# Phase 2: Extract Analytics Service
class AnalyticsService:
    """New microservice for analytics"""
    async def calculate_streak(self, habit_id: str, user_id: str):
        # Analytics logic extracted
        pass

# Phase 3: Dual-Write Pattern (Transition)
class HabitTrackerMonolith:
    def complete_habit(self, habit_id: str, user_id: str):
        # Write to monolith (old)
        completion = self.db.create_completion(habit_id, user_id)

        # Publish event to new service (new)
        self.event_publisher.publish(
            "habit.habit.events",
            HabitCompletedEvent(habit_id=habit_id, user_id=user_id)
        )

        # Calculate streak in monolith (old - for backward compatibility)
        streak = self.calculate_streak(habit_id, user_id)

        # Send notification
        self.send_notification(user_id, f"Streak: {streak}")

        return completion

# Phase 4: Full Migration (After)
class HabitService:
    """Monolith functionality moved to microservice"""
    async def complete_habit(self, habit_id: str, user_id: str):
        # Write to service database
        completion = await self.db.create_completion(habit_id, user_id)

        # Publish event (analytics service handles streak)
        await self.event_publisher.publish(
            "habit.habit.events",
            HabitCompletedEvent(habit_id=habit_id, user_id=user_id)
        )

        return completion
```

## Validation Criteria

### Domain-Driven Design
- [ ] Core domain identified
- [ ] Subdomains mapped
- [ ] Bounded contexts defined
- [ ] Ubiquitous language documented
- [ ] Context maps created

### Service Boundaries
- [ ] Each service represents a business capability
- [ ] Services independently deployable
- [ ] Clear data ownership per service
- [ ] No shared databases
- [ ] Team ownership defined

### Communication Patterns
- [ ] Synchronous calls for queries
- [ ] Async events for commands
- [ ] Service-to-service via Dapr
- [ ] Event schemas documented
- [ ] API contracts defined

### Data Management
- [ ] Database per service
- [ ] Data duplication accepted
- [ ] Eventual consistency handled
- [ ] No cross-service foreign keys
- [ ] Data sync via events

### Service Sizing
- [ ] Services right-sized (not too fine, not too coarse)
- [ ] Team size alignment
- [ ] Deployment frequency considered
- [ ] Scaling requirements addressed

### Migration Strategy
- [ ] Incremental migration plan
- [ ] Strangler fig pattern used
- [ ] Dual-write during transition
- [ ] Data consistency validated
- [ ] Rollback plan defined

## Anti-Patterns to Avoid

### ❌ Shared Database
```python
# BAD: Multiple services sharing database
class HabitService:
    def get_habit(self, habit_id):
        return db.query("SELECT * FROM habits WHERE id = ?", habit_id)

class AnalyticsService:
    def calculate_streak(self, habit_id):
        # Directly accessing habits table (tight coupling!)
        completions = db.query(
            "SELECT * FROM completions WHERE habit_id = ?",
            habit_id
        )
        return len(completions)

# GOOD: Each service owns its data
class HabitService:
    def get_habit(self, habit_id):
        return self.habit_db.query("SELECT * FROM habits WHERE id = ?", habit_id)

class AnalyticsService:
    def calculate_streak(self, habit_id):
        # Uses own database with synced data
        return self.analytics_db.query(
            "SELECT current_streak FROM streaks WHERE habit_id = ?",
            habit_id
        )
```

### ❌ Distributed Monolith
```python
# BAD: Synchronous service-to-service calls everywhere
class HabitService:
    def complete_habit(self, habit_id, user_id):
        completion = self.db.create_completion(habit_id, user_id)

        # Synchronous call (tight coupling!)
        streak = self.analytics_service.calculate_streak(habit_id, user_id)

        # Synchronous call (tight coupling!)
        self.notification_service.send_notification(user_id, f"Streak: {streak}")

        return completion

# GOOD: Event-driven communication
class HabitService:
    async def complete_habit(self, habit_id, user_id):
        completion = await self.db.create_completion(habit_id, user_id)

        # Publish event (loose coupling)
        await self.event_publisher.publish(
            "habit.habit.events",
            HabitCompletedEvent(habit_id=habit_id, user_id=user_id)
        )

        return completion
```

### ❌ Nano-services
```python
# BAD: Too many tiny services
HabitCreationService
HabitUpdateService
HabitDeletionService
HabitQueryService

# GOOD: Right-sized service
HabitService (handles all habit operations)
```

## References

- [Domain-Driven Design by Eric Evans](https://www.domainlanguage.com/ddd/)
- [Building Microservices by Sam Newman](https://samnewman.io/books/building_microservices/)
- [Microservices Patterns by Chris Richardson](https://microservices.io/patterns/)
- [Bounded Context Canvas](https://github.com/ddd-crew/bounded-context-canvas)

## Related Skills

- **EventModeling**: Designing domain events for service communication
- **DaprIntegration**: Service-to-service communication via Dapr
- **AsyncPatterns**: Async communication patterns
- **DatabaseDesign**: Database per service pattern

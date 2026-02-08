# Skill: Async Patterns

**Domain**: Asynchronous Processing
**Complexity**: Advanced
**Prerequisites**: Event-driven architecture, Message queuing, Concurrency fundamentals
**Related Skills**: EventModeling, DaprIntegration, KafkaEventStreaming

## Description

Async Patterns is the discipline of designing and implementing asynchronous processing patterns for non-blocking, scalable, and resilient systems. This skill encompasses request-response decoupling, background job processing, saga patterns, circuit breakers, and async/await best practices.

## Core Capabilities

### 1. Request-Response Decoupling

**Objective**: Decouple long-running operations from HTTP request lifecycle.

**Pattern: Async Request-Reply**

```python
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid
from datetime import datetime, timezone

app = FastAPI()

# In-memory job store (use Redis/database in production)
job_store = {}

class AnalyticsRequest(BaseModel):
    user_id: str
    start_date: str
    end_date: str

class JobResponse(BaseModel):
    job_id: str
    status: str  # pending, processing, completed, failed
    created_at: str
    result: Optional[dict] = None
    error: Optional[str] = None

@app.post("/analytics/generate", status_code=202)
async def generate_analytics(
    request: AnalyticsRequest,
    background_tasks: BackgroundTasks
):
    """Accept analytics request and return immediately"""
    job_id = str(uuid.uuid4())

    # Store job metadata
    job_store[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "request": request.dict()
    }

    # Queue background processing
    background_tasks.add_task(process_analytics, job_id, request)

    # Return immediately with job ID
    return {
        "job_id": job_id,
        "status": "pending",
        "status_url": f"/analytics/status/{job_id}"
    }

@app.get("/analytics/status/{job_id}")
async def get_analytics_status(job_id: str) -> JobResponse:
    """Check job status"""
    if job_id not in job_store:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobResponse(**job_store[job_id])

async def process_analytics(job_id: str, request: AnalyticsRequest):
    """Background processing (runs asynchronously)"""
    try:
        # Update status to processing
        job_store[job_id]["status"] = "processing"

        # Perform long-running analytics calculation
        result = await calculate_analytics(
            request.user_id,
            request.start_date,
            request.end_date
        )

        # Update with result
        job_store[job_id]["status"] = "completed"
        job_store[job_id]["result"] = result
        job_store[job_id]["completed_at"] = datetime.now(timezone.utc).isoformat()

    except Exception as e:
        # Update with error
        job_store[job_id]["status"] = "failed"
        job_store[job_id]["error"] = str(e)
        job_store[job_id]["failed_at"] = datetime.now(timezone.utc).isoformat()
```

**Pattern: Event-Driven Async**

```python
from dapr.clients import DaprClient
import uuid

@app.post("/habits/{habit_id}/complete", status_code=202)
async def complete_habit(habit_id: str, user_id: str):
    """Accept completion request and publish event"""

    # Validate request (fast synchronous check)
    habit = await db.fetch_one(
        "SELECT * FROM habits WHERE id = $1 AND user_id = $2",
        habit_id, user_id
    )
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    # Publish event for async processing
    event_id = str(uuid.uuid4())
    await dapr_client.publish_event(
        pubsub_name="kafka-pubsub",
        topic_name="habit.habit.events",
        data={
            "eventId": event_id,
            "eventType": "habit.completed.v1",
            "habitId": habit_id,
            "userId": user_id,
            "completedAt": datetime.now(timezone.utc).isoformat()
        },
        metadata={"partitionKey": habit_id}
    )

    # Return immediately
    return {
        "status": "accepted",
        "event_id": event_id,
        "message": "Habit completion is being processed"
    }

# Separate service handles the event asynchronously
@dapr_app.subscribe(pubsub="kafka-pubsub", topic="habit.habit.events")
async def handle_habit_completed(event: dict):
    """Process habit completion asynchronously"""
    if event["eventType"] == "habit.completed.v1":
        habit_id = event["habitId"]
        user_id = event["userId"]

        # Update streak (async)
        await update_streak(habit_id, user_id)

        # Send notification (async)
        await send_notification(user_id, f"Habit {habit_id} completed!")

        # Update analytics (async)
        await update_analytics(habit_id, user_id)

    return {"status": "success"}
```

### 2. Background Job Processing

**Objective**: Process long-running tasks in the background without blocking requests.

**Pattern: Task Queue with Celery**

```python
from celery import Celery
from celery.result import AsyncResult

# Celery configuration
celery_app = Celery(
    "habit-tracker",
    broker="redis://redis:6379/0",
    backend="redis://redis:6379/0"
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes max
    task_soft_time_limit=240,  # 4 minutes soft limit
)

@celery_app.task(bind=True, max_retries=3)
def generate_weekly_report(self, user_id: str, week_start: str):
    """Generate weekly habit report (background task)"""
    try:
        # Long-running report generation
        report = calculate_weekly_report(user_id, week_start)

        # Store report
        store_report(user_id, week_start, report)

        # Send email notification
        send_email(user_id, "Your weekly report is ready", report)

        return {"status": "completed", "report_id": report["id"]}

    except Exception as e:
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=2 ** self.request.retries)

# FastAPI endpoint
@app.post("/reports/weekly", status_code=202)
async def request_weekly_report(user_id: str, week_start: str):
    """Queue weekly report generation"""
    task = generate_weekly_report.delay(user_id, week_start)

    return {
        "task_id": task.id,
        "status": "pending",
        "status_url": f"/reports/status/{task.id}"
    }

@app.get("/reports/status/{task_id}")
async def get_report_status(task_id: str):
    """Check report generation status"""
    result = AsyncResult(task_id, app=celery_app)

    return {
        "task_id": task_id,
        "status": result.state,  # PENDING, STARTED, SUCCESS, FAILURE
        "result": result.result if result.ready() else None
    }
```

**Pattern: Event-Driven Background Processing**

```python
# Publisher: Queue background work via events
@app.post("/habits/bulk-import", status_code=202)
async def bulk_import_habits(user_id: str, habits: List[dict]):
    """Import multiple habits asynchronously"""
    import_id = str(uuid.uuid4())

    # Publish import event
    await dapr_client.publish_event(
        pubsub_name="kafka-pubsub",
        topic_name="habit.import.events",
        data={
            "eventId": import_id,
            "eventType": "habit.import.requested.v1",
            "userId": user_id,
            "habits": habits,
            "totalCount": len(habits)
        }
    )

    return {
        "import_id": import_id,
        "status": "processing",
        "total_habits": len(habits)
    }

# Consumer: Process import in background
@dapr_app.subscribe(pubsub="kafka-pubsub", topic="habit.import.events")
async def handle_habit_import(event: dict):
    """Process bulk import asynchronously"""
    if event["eventType"] == "habit.import.requested.v1":
        import_id = event["eventId"]
        user_id = event["userId"]
        habits = event["habits"]

        success_count = 0
        failed_count = 0

        # Process each habit
        for habit in habits:
            try:
                await create_habit(user_id, habit)
                success_count += 1
            except Exception as e:
                logger.error(f"Failed to import habit: {e}")
                failed_count += 1

        # Publish completion event
        await dapr_client.publish_event(
            pubsub_name="kafka-pubsub",
            topic_name="habit.import.events",
            data={
                "eventId": str(uuid.uuid4()),
                "eventType": "habit.import.completed.v1",
                "importId": import_id,
                "userId": user_id,
                "successCount": success_count,
                "failedCount": failed_count
            }
        )

    return {"status": "success"}
```

### 3. Saga Pattern (Distributed Transactions)

**Objective**: Coordinate multi-service transactions with compensating actions.

**Pattern: Choreography-Based Saga**

```python
# Service 1: Task Service
@app.post("/tasks", status_code=202)
async def create_task(task: TaskCreate, user_id: str):
    """Create task and start saga"""
    task_id = str(uuid.uuid4())
    saga_id = str(uuid.uuid4())

    # Step 1: Create task
    await db.execute(
        "INSERT INTO tasks (id, user_id, title, status, saga_id) "
        "VALUES ($1, $2, $3, 'pending', $4)",
        task_id, user_id, task.title, saga_id
    )

    # Publish event to continue saga
    await dapr_client.publish_event(
        pubsub_name="kafka-pubsub",
        topic_name="task.saga.events",
        data={
            "eventType": "task.created.v1",
            "sagaId": saga_id,
            "taskId": task_id,
            "userId": user_id,
            "title": task.title
        }
    )

    return {"task_id": task_id, "saga_id": saga_id}

# Service 2: Notification Service
@dapr_app.subscribe(pubsub="kafka-pubsub", topic="task.saga.events")
async def handle_task_created(event: dict):
    """Step 2: Send notification"""
    if event["eventType"] == "task.created.v1":
        saga_id = event["sagaId"]
        task_id = event["taskId"]
        user_id = event["userId"]

        try:
            # Send notification
            notification_id = await send_notification(
                user_id,
                f"Task {task_id} created"
            )

            # Publish success event
            await dapr_client.publish_event(
                pubsub_name="kafka-pubsub",
                topic_name="task.saga.events",
                data={
                    "eventType": "notification.sent.v1",
                    "sagaId": saga_id,
                    "taskId": task_id,
                    "notificationId": notification_id
                }
            )

        except Exception as e:
            # Publish failure event (triggers compensation)
            await dapr_client.publish_event(
                pubsub_name="kafka-pubsub",
                topic_name="task.saga.events",
                data={
                    "eventType": "notification.failed.v1",
                    "sagaId": saga_id,
                    "taskId": task_id,
                    "error": str(e)
                }
            )

# Service 1: Task Service (Compensation)
@dapr_app.subscribe(pubsub="kafka-pubsub", topic="task.saga.events")
async def handle_saga_failure(event: dict):
    """Compensate on failure"""
    if event["eventType"] == "notification.failed.v1":
        saga_id = event["sagaId"]
        task_id = event["taskId"]

        # Compensating action: Delete task
        await db.execute(
            "DELETE FROM tasks WHERE id = $1 AND saga_id = $2",
            task_id, saga_id
        )

        logger.info(f"Saga {saga_id} compensated: task {task_id} deleted")
```

**Pattern: Orchestration-Based Saga**

```python
class SagaOrchestrator:
    """Centralized saga coordinator"""

    def __init__(self):
        self.dapr_client = DaprClient()
        self.saga_store = {}  # Use database in production

    async def start_saga(self, saga_type: str, data: dict) -> str:
        """Start a new saga"""
        saga_id = str(uuid.uuid4())

        self.saga_store[saga_id] = {
            "saga_id": saga_id,
            "saga_type": saga_type,
            "status": "started",
            "steps": [],
            "data": data,
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        # Execute first step
        await self.execute_next_step(saga_id)

        return saga_id

    async def execute_next_step(self, saga_id: str):
        """Execute next step in saga"""
        saga = self.saga_store[saga_id]

        if saga["saga_type"] == "create_task_with_notification":
            steps = [
                ("create_task", self.create_task),
                ("send_notification", self.send_notification),
                ("update_analytics", self.update_analytics)
            ]

            current_step = len(saga["steps"])

            if current_step < len(steps):
                step_name, step_func = steps[current_step]

                try:
                    result = await step_func(saga["data"])
                    saga["steps"].append({
                        "step": step_name,
                        "status": "completed",
                        "result": result
                    })

                    # Execute next step
                    await self.execute_next_step(saga_id)

                except Exception as e:
                    saga["steps"].append({
                        "step": step_name,
                        "status": "failed",
                        "error": str(e)
                    })

                    # Trigger compensation
                    await self.compensate(saga_id)
            else:
                # All steps completed
                saga["status"] = "completed"

    async def compensate(self, saga_id: str):
        """Execute compensating actions in reverse order"""
        saga = self.saga_store[saga_id]
        saga["status"] = "compensating"

        # Reverse order compensation
        for step in reversed(saga["steps"]):
            if step["status"] == "completed":
                step_name = step["step"]

                # Execute compensating action
                if step_name == "create_task":
                    await self.delete_task(step["result"]["task_id"])
                elif step_name == "send_notification":
                    await self.cancel_notification(step["result"]["notification_id"])

        saga["status"] = "compensated"
```

### 4. Circuit Breaker Pattern

**Objective**: Prevent cascading failures by failing fast when downstream services are unavailable.

**Implementation with Tenacity**:

```python
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)
import httpx
from datetime import datetime, timedelta

class CircuitBreaker:
    """Circuit breaker for external service calls"""

    def __init__(
        self,
        failure_threshold: int = 5,
        timeout: int = 60,
        expected_exception: type = Exception
    ):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.expected_exception = expected_exception

        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open

    async def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker"""

        # Check circuit state
        if self.state == "open":
            if self._should_attempt_reset():
                self.state = "half-open"
            else:
                raise Exception("Circuit breaker is OPEN")

        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result

        except self.expected_exception as e:
            self._on_failure()
            raise e

    def _on_success(self):
        """Reset on successful call"""
        self.failure_count = 0
        self.state = "closed"

    def _on_failure(self):
        """Increment failure count"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()

        if self.failure_count >= self.failure_threshold:
            self.state = "open"

    def _should_attempt_reset(self) -> bool:
        """Check if timeout has elapsed"""
        if self.last_failure_time is None:
            return True

        elapsed = (datetime.now() - self.last_failure_time).total_seconds()
        return elapsed >= self.timeout

# Usage
analytics_circuit_breaker = CircuitBreaker(
    failure_threshold=5,
    timeout=60,
    expected_exception=httpx.HTTPError
)

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(httpx.HTTPError)
)
async def call_analytics_service(user_id: str):
    """Call external analytics service with circuit breaker"""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"http://analytics-service/users/{user_id}/stats",
            timeout=5.0
        )
        response.raise_for_status()
        return response.json()

@app.get("/users/{user_id}/analytics")
async def get_user_analytics(user_id: str):
    """Get analytics with circuit breaker protection"""
    try:
        analytics = await analytics_circuit_breaker.call(
            call_analytics_service,
            user_id
        )
        return analytics

    except Exception as e:
        # Fallback: Return cached or default data
        logger.warning(f"Analytics service unavailable: {e}")
        return {
            "status": "unavailable",
            "message": "Analytics service is temporarily unavailable",
            "cached_data": await get_cached_analytics(user_id)
        }
```

### 5. Async/Await Best Practices

**Objective**: Write efficient, non-blocking asynchronous code.

**Best Practices**:

```python
import asyncio
from typing import List

# ✅ GOOD: Concurrent execution
async def fetch_user_data(user_id: str):
    """Fetch all user data concurrently"""
    # Run multiple async operations concurrently
    habits, tasks, analytics = await asyncio.gather(
        fetch_habits(user_id),
        fetch_tasks(user_id),
        fetch_analytics(user_id)
    )

    return {
        "habits": habits,
        "tasks": tasks,
        "analytics": analytics
    }

# ❌ BAD: Sequential execution
async def fetch_user_data_slow(user_id: str):
    """Fetch user data sequentially (slow)"""
    habits = await fetch_habits(user_id)  # Wait
    tasks = await fetch_tasks(user_id)    # Wait
    analytics = await fetch_analytics(user_id)  # Wait

    return {"habits": habits, "tasks": tasks, "analytics": analytics}

# ✅ GOOD: Batch processing with concurrency limit
async def process_habits_batch(habit_ids: List[str]):
    """Process habits with concurrency limit"""
    semaphore = asyncio.Semaphore(10)  # Max 10 concurrent

    async def process_with_limit(habit_id: str):
        async with semaphore:
            return await process_habit(habit_id)

    results = await asyncio.gather(
        *[process_with_limit(hid) for hid in habit_ids]
    )
    return results

# ✅ GOOD: Timeout handling
async def fetch_with_timeout(url: str, timeout: float = 5.0):
    """Fetch with timeout"""
    try:
        async with httpx.AsyncClient() as client:
            response = await asyncio.wait_for(
                client.get(url),
                timeout=timeout
            )
            return response.json()
    except asyncio.TimeoutError:
        logger.error(f"Request to {url} timed out")
        return None

# ✅ GOOD: Error handling in concurrent operations
async def fetch_multiple_with_error_handling(urls: List[str]):
    """Fetch multiple URLs with individual error handling"""
    async def fetch_safe(url: str):
        try:
            return await fetch_with_timeout(url)
        except Exception as e:
            logger.error(f"Failed to fetch {url}: {e}")
            return None

    # Continue even if some fail
    results = await asyncio.gather(
        *[fetch_safe(url) for url in urls],
        return_exceptions=True
    )

    # Filter out None and exceptions
    return [r for r in results if r is not None and not isinstance(r, Exception)]
```

## Validation Criteria

### Request-Response Decoupling
- [ ] Long-running operations return 202 Accepted immediately
- [ ] Job IDs provided for status tracking
- [ ] Status endpoints available for polling
- [ ] Background processing doesn't block HTTP requests
- [ ] Timeouts configured for all async operations

### Background Job Processing
- [ ] Task queue configured with retry logic
- [ ] Job status tracked persistently
- [ ] Failed jobs sent to dead letter queue
- [ ] Job timeouts configured
- [ ] Monitoring and alerting for job failures

### Saga Pattern
- [ ] Compensating actions defined for each step
- [ ] Saga state tracked persistently
- [ ] Idempotency ensured for all steps
- [ ] Timeout handling for long-running sagas
- [ ] Saga monitoring and debugging tools

### Circuit Breaker
- [ ] Failure threshold configured appropriately
- [ ] Timeout allows for service recovery
- [ ] Fallback behavior defined
- [ ] Circuit state monitored and alerted
- [ ] Half-open state tested periodically

### Async/Await
- [ ] Concurrent operations use asyncio.gather()
- [ ] Concurrency limits applied where needed
- [ ] Timeouts configured for all external calls
- [ ] Error handling doesn't block other operations
- [ ] No blocking I/O in async functions

## Anti-Patterns to Avoid

### ❌ Blocking in Async Functions
```python
# BAD: Blocking call in async function
async def process_data():
    time.sleep(5)  # Blocks entire event loop!
    return "done"

# GOOD: Use async sleep
async def process_data():
    await asyncio.sleep(5)  # Non-blocking
    return "done"
```

### ❌ No Timeout
```python
# BAD: No timeout (can hang forever)
async def fetch_data():
    async with httpx.AsyncClient() as client:
        response = await client.get(url)  # No timeout!
        return response.json()

# GOOD: With timeout
async def fetch_data():
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(url)
        return response.json()
```

### ❌ Sequential Async Calls
```python
# BAD: Sequential (slow)
async def get_all_data():
    data1 = await fetch_data1()
    data2 = await fetch_data2()
    data3 = await fetch_data3()
    return [data1, data2, data3]

# GOOD: Concurrent (fast)
async def get_all_data():
    return await asyncio.gather(
        fetch_data1(),
        fetch_data2(),
        fetch_data3()
    )
```

## References

- [FastAPI Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/)
- [Celery Documentation](https://docs.celeryproject.org/)
- [Saga Pattern](https://microservices.io/patterns/data/saga.html)
- [Circuit Breaker Pattern](https://martinfowler.com/bliki/CircuitBreaker.html)
- [Python Asyncio](https://docs.python.org/3/library/asyncio.html)

## Related Skills

- **EventModeling**: Designing events for async processing
- **DaprIntegration**: Async pub/sub and service invocation
- **KafkaEventStreaming**: Event-driven async patterns
- **ObservabilitySetup**: Monitoring async operations

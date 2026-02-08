"""Prometheus metrics exporter."""
from prometheus_client import Counter, Histogram, Gauge
import time

# Request metrics
request_count = Counter(
    'chat_api_requests_total',
    'Total number of requests',
    ['method', 'endpoint', 'status']
)

request_duration = Histogram(
    'chat_api_request_duration_seconds',
    'Request duration in seconds',
    ['method', 'endpoint']
)

# Task metrics
tasks_created = Counter(
    'chat_api_tasks_created_total',
    'Total number of tasks created'
)

tasks_completed = Counter(
    'chat_api_tasks_completed_total',
    'Total number of tasks completed'
)

tasks_deleted = Counter(
    'chat_api_tasks_deleted_total',
    'Total number of tasks deleted'
)

# Intent parsing metrics
intent_parse_duration = Histogram(
    'chat_api_intent_parse_duration_seconds',
    'Intent parsing duration in seconds',
    ['parser_type']
)

intent_parse_success = Counter(
    'chat_api_intent_parse_success_total',
    'Successful intent parses',
    ['intent_type']
)

intent_parse_failure = Counter(
    'chat_api_intent_parse_failure_total',
    'Failed intent parses'
)

# Event publishing metrics
events_published = Counter(
    'chat_api_events_published_total',
    'Total number of events published',
    ['event_type']
)

events_publish_failure = Counter(
    'chat_api_events_publish_failure_total',
    'Failed event publishes',
    ['event_type']
)

# Active connections
active_connections = Gauge(
    'chat_api_active_connections',
    'Number of active connections'
)


class MetricsMiddleware:
    """Middleware for collecting request metrics."""
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        method = scope["method"]
        path = scope["path"]
        
        start_time = time.time()
        
        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status = message["status"]
                duration = time.time() - start_time
                
                request_count.labels(method=method, endpoint=path, status=status).inc()
                request_duration.labels(method=method, endpoint=path).observe(duration)
            
            await send(message)
        
        await self.app(scope, receive, send_wrapper)

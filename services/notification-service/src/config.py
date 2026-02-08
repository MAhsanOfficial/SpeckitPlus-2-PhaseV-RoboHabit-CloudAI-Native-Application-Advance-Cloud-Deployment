"""
Configuration management for Notification Service.
Loads settings from environment variables with validation.
"""
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Service Configuration
    service_name: str = "notification-service"
    service_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8001
    workers: int = 2
    
    # Database Configuration
    database_url: str
    database_pool_size: int = 10
    database_max_overflow: int = 5
    
    # Dapr Configuration
    dapr_http_port: int = 3501
    dapr_grpc_port: int = 50002
    dapr_pubsub_name: str = "redpanda-pubsub"
    dapr_state_store_name: str = "statestore"
    
    # Kafka Topics
    topic_task_events: str = "task-events"
    topic_reminder_events: str = "reminder-events"
    
    # Reminder Configuration
    reminder_default_offset_hours: int = 1
    reminder_check_interval_minutes: int = 5
    overdue_check_interval_hours: int = 24
    
    # Notification Channels
    enable_push_notifications: bool = True
    enable_email_notifications: bool = False
    enable_sms_notifications: bool = False
    push_notification_endpoint: str = "http://localhost:9000/push"
    
    # Observability
    enable_metrics: bool = True
    enable_tracing: bool = True
    otel_exporter_otlp_endpoint: str = "http://localhost:4318"
    
    # Testing
    test_database_url: Optional[str] = None


# Global settings instance
settings = Settings()

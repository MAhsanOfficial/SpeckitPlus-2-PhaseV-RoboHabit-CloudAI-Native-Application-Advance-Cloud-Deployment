"""
Configuration management for Chat API service.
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
    service_name: str = "chat-api"
    service_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    
    # Database Configuration
    database_url: str
    database_pool_size: int = 20
    database_max_overflow: int = 10
    
    # Dapr Configuration
    dapr_http_port: int = 3500
    dapr_grpc_port: int = 50001
    dapr_pubsub_name: str = "redpanda-pubsub"
    dapr_state_store_name: str = "statestore"
    
    # Kafka Topics
    topic_task_events: str = "task-events"
    topic_reminder_events: str = "reminder-events"
    topic_recurring_task_events: str = "recurring-task-events"
    
    # Authentication
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    
    # Claude API
    anthropic_api_key: str
    claude_model: str = "claude-3-5-sonnet-20241022"
    claude_max_tokens: int = 1024
    
    # NLP Configuration
    spacy_model: str = "en_core_web_sm"
    intent_confidence_threshold: float = 0.7
    
    # Rate Limiting
    rate_limit_per_minute: int = 60
    
    # CORS Configuration
    cors_origins: str = "http://localhost:3000,http://localhost:8000"
    cors_allow_credentials: bool = True
    
    # Observability
    enable_metrics: bool = True
    enable_tracing: bool = True
    otel_exporter_otlp_endpoint: str = "http://localhost:4318"
    
    # Testing
    test_database_url: Optional[str] = None
    
    @property
    def dapr_http_endpoint(self) -> str:
        """Get Dapr HTTP endpoint URL."""
        return f"http://localhost:{self.dapr_http_port}"
    
    @property
    def dapr_grpc_endpoint(self) -> str:
        """Get Dapr gRPC endpoint URL."""
        return f"localhost:{self.dapr_grpc_port}"
    
    @property
    def cors_origins_list(self) -> list[str]:
        """Get CORS origins as a list."""
        return [origin.strip() for origin in self.cors_origins.split(",")]


# Global settings instance
settings = Settings()

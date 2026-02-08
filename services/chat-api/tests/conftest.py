"""
Pytest configuration and fixtures for chat-api service.
Provides testcontainers setup for integration tests.
"""
import asyncio
import os
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, create_engine
from sqlmodel.ext.asyncio.session import AsyncSession
from testcontainers.postgres import PostgresContainer
from testcontainers.redis import RedisContainer
from testcontainers.kafka import KafkaContainer

# Import app after environment setup
os.environ["ENVIRONMENT"] = "test"
os.environ["DEBUG"] = "true"


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def postgres_container() -> Generator[PostgresContainer, None, None]:
    """Start PostgreSQL container for integration tests."""
    with PostgresContainer("postgres:15-alpine") as postgres:
        yield postgres


@pytest.fixture(scope="session")
def redis_container() -> Generator[RedisContainer, None, None]:
    """Start Redis container for integration tests."""
    with RedisContainer("redis:7.2-alpine") as redis:
        yield redis


@pytest.fixture(scope="session")
def kafka_container() -> Generator[KafkaContainer, None, None]:
    """Start Kafka container for integration tests."""
    with KafkaContainer("confluentinc/cp-kafka:7.5.0") as kafka:
        yield kafka


@pytest_asyncio.fixture
async def db_engine(postgres_container: PostgresContainer):
    """Create async database engine for tests."""
    from sqlalchemy.ext.asyncio import create_async_engine
    
    connection_url = postgres_container.get_connection_url().replace(
        "postgresql://", "postgresql+asyncpg://"
    )
    
    engine = create_async_engine(connection_url, echo=True)
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    
    yield engine
    
    # Cleanup
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
    
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create database session for tests."""
    from sqlalchemy.ext.asyncio import AsyncSession as SQLAlchemyAsyncSession
    from sqlalchemy.orm import sessionmaker
    
    async_session = sessionmaker(
        db_engine, class_=SQLAlchemyAsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session


@pytest.fixture
def test_client(postgres_container, redis_container, kafka_container):
    """Create FastAPI test client with testcontainers."""
    # Set environment variables for testcontainers
    os.environ["DATABASE_URL"] = postgres_container.get_connection_url().replace(
        "postgresql://", "postgresql+asyncpg://"
    )
    os.environ["REDIS_HOST"] = redis_container.get_container_host_ip()
    os.environ["REDIS_PORT"] = str(redis_container.get_exposed_port(6379))
    os.environ["KAFKA_BOOTSTRAP_SERVERS"] = kafka_container.get_bootstrap_server()
    
    # Import app after environment setup
    from src.main import app
    
    with TestClient(app) as client:
        yield client


@pytest.fixture
def mock_dapr_client(mocker):
    """Mock Dapr client for unit tests."""
    mock_client = mocker.MagicMock()
    mock_client.publish_event = mocker.AsyncMock()
    mock_client.get_state = mocker.AsyncMock()
    mock_client.save_state = mocker.AsyncMock()
    mock_client.delete_state = mocker.AsyncMock()
    return mock_client


@pytest.fixture
def sample_task_data():
    """Sample task data for tests."""
    return {
        "title": "Test Task",
        "description": "Test task description",
        "priority": "medium",
        "status": "pending",
        "tags": ["test", "sample"],
    }


@pytest.fixture
def sample_chat_message():
    """Sample chat message for tests."""
    return {
        "message": "Create a task to buy groceries",
        "conversation_id": None,
    }


@pytest.fixture
def sample_event():
    """Sample event for tests."""
    import uuid
    from datetime import datetime
    
    return {
        "eventId": str(uuid.uuid4()),
        "eventType": "task.created",
        "eventVersion": "1.0",
        "timestamp": datetime.utcnow().isoformat(),
        "source": "chat-api",
        "userId": str(uuid.uuid4()),
        "data": {
            "taskId": str(uuid.uuid4()),
            "title": "Test Task",
            "priority": "medium",
        },
        "metadata": {
            "correlationId": str(uuid.uuid4()),
            "causationId": str(uuid.uuid4()),
        },
    }

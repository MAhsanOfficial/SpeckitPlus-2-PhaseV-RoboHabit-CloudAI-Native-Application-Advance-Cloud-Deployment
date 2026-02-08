"""Audit log model."""
from datetime import datetime
from typing import Optional, Dict, Any
from sqlmodel import SQLModel, Field
from uuid import uuid4


class AuditLog(SQLModel, table=True):
    """Audit log for task changes."""
    
    __tablename__ = "audit_logs"
    
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    user_id: str = Field(index=True)
    task_id: str = Field(index=True)
    action: str = Field(index=True)  # created, updated, completed, deleted
    old_values: Optional[Dict[str, Any]] = Field(default=None, sa_column_kwargs={"type_": "JSON"})
    new_values: Optional[Dict[str, Any]] = Field(default=None, sa_column_kwargs={"type_": "JSON"})
    timestamp: datetime = Field(default_factory=datetime.utcnow, index=True)
    correlation_id: Optional[str] = None
    causation_id: Optional[str] = None
    
    class Config:
        arbitrary_types_allowed = True

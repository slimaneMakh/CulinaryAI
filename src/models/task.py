"""Data models for background tasks."""

from datetime import datetime
from enum import Enum
from typing import List, Optional, TypedDict, Dict
from pydantic import BaseModel, Field
import uuid


class TaskStatus(str, Enum):
    """Enum for task statuses."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Task(BaseModel):
    """
    Represents a background task for web scraping.
    """
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    query: str
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[List[str]] = None  # List of recipe IDs
    error: Optional[str] = None


class CookbookState(TypedDict):
    """
    Represents the state of the Cookbook graph.
    """
    query: str
    db_results: List[Dict]
    web_search_decision: Dict
    web_results: List[Dict]
    final_formatted_results: str
    is_synchronous: bool

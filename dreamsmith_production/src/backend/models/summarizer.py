"""
Summarizer-related Pydantic models.
"""
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime


class SummarizerTarget(BaseModel):
    """What content to summarize."""
    type: str  # "full_conversation", "recent_turns", "specific_turns", "summary_of_summaries"
    turn_count: Optional[int] = None  # For "recent_turns"
    turn_numbers: Optional[List[int]] = None  # For "specific_turns"
    source_summarizers: Optional[List[str]] = None  # For "summary_of_summaries"
    include_roles: Optional[List[str]] = None  # ["user", "assistant"]
    min_turn_length: Optional[int] = None
    max_turn_length: Optional[int] = None
    include_system_prompts: Optional[bool] = None
    include_metadata: Optional[bool] = None


class ExecutionConfig(BaseModel):
    """How to run the summarizer."""
    model: str
    temperature: float = Field(ge=0.0, le=2.0)
    max_tokens: int = Field(gt=0)
    schedule: str = "on_message"  # "on_message", "on_completion", "periodic", "manual"
    interval_minutes: Optional[int] = None  # For "periodic"
    parallel_execution: bool = True
    retry_on_failure: bool = True
    max_retries: Optional[int] = 3
    timeout_seconds: Optional[int] = None
    max_concurrent: Optional[int] = None


class OutputConfig(BaseModel):
    """How to format the output."""
    format: str = "text"  # "text", "json", "markdown", "structured"
    max_length: Optional[int] = None
    min_length: Optional[int] = None
    include_timestamp: bool = True
    include_metadata: bool = False
    post_processors: Optional[List[str]] = None


class IntegrationConfig(BaseModel):
    """How to integrate the results."""
    inject_into_system_prompt: bool = True
    injection_key: Optional[str] = None
    save_output: bool = True
    save_to_file: bool = False
    notify_on_completion: bool = False
    notification_channels: Optional[List[str]] = None
    webhook_url: Optional[str] = None
    webhook_headers: Optional[Dict[str, str]] = None


class SummarizerConfig(BaseModel):
    """Complete summarizer configuration."""
    target: SummarizerTarget
    execution: ExecutionConfig
    output: OutputConfig
    integration: IntegrationConfig


class Summarizer(BaseModel):
    """A summarizer agent."""
    id: str
    organization_id: str
    name: str
    description: Optional[str] = None
    enabled: bool = True
    system_prompt: str
    config: SummarizerConfig
    created_at: datetime
    updated_at: datetime
    last_run_at: Optional[datetime] = None
    last_output: Optional[str] = None


class SummarizerCreate(BaseModel):
    """Request model for creating a summarizer."""
    id: str
    name: str
    description: Optional[str] = None
    system_prompt: str
    config: SummarizerConfig
    enabled: bool = True


class SummarizerUpdate(BaseModel):
    """Request model for updating a summarizer."""
    name: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    config: Optional[SummarizerConfig] = None
    enabled: Optional[bool] = None


class SummarizerExecute(BaseModel):
    """Request model for executing a summarizer."""
    chat_id: str
    target_turns: Optional[List[int]] = None


class SummarizerResult(BaseModel):
    """Result of summarizer execution."""
    summarizer_id: str
    chat_id: str
    output: str
    execution_time_ms: int
    tokens_used: Dict[str, int]
    created_at: datetime
    success: bool = True
    error: Optional[str] = None


class SummarizerStateSave(BaseModel):
    """Request model for saving summarizer state."""
    name: str
    description: Optional[str] = None


class SummarizerState(BaseModel):
    """Saved summarizer state."""
    id: str
    organization_id: str
    summarizer_id: str
    name: str
    description: Optional[str] = None
    config: Dict[str, Any]
    output: Optional[str] = None
    created_at: datetime

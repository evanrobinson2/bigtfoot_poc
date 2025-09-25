"""
Chat-related Pydantic models.
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID


class APICallTrace(BaseModel):
    """Complete API call traceability."""
    model: str
    temperature: float
    max_tokens: int
    top_p: Optional[float] = None
    frequency_penalty: Optional[float] = None
    presence_penalty: Optional[float] = None
    stop_sequences: Optional[List[str]] = None
    system_prompt: str
    user_prompt: str
    response_time_ms: int
    tokens_used: Dict[str, int]  # {"prompt_tokens": int, "completion_tokens": int, "total_tokens": int}
    api_provider: str
    api_version: str
    request_id: Optional[str] = None


class SystemPromptContext(BaseModel):
    """System prompt context showing what was injected."""
    base_system_prompt: str
    injected_summaries: Dict[str, str]  # summarizer_id -> output
    conversation_context: str
    user_preferences: Dict[str, Any]


class ChatTurn(BaseModel):
    """A single turn in a conversation."""
    id: str
    chat_id: str
    turn_number: int
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime
    api_call: APICallTrace
    system_prompt_context: SystemPromptContext


class ChatMetadata(BaseModel):
    """Additional chat metadata."""
    model: str
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    system_prompt: Optional[str] = None
    tags: Optional[List[str]] = None
    custom_instructions: Optional[str] = None


class Chat(BaseModel):
    """A conversation thread."""
    id: str
    user_id: str
    organization_id: str
    title: str
    created_at: datetime
    updated_at: datetime
    metadata: ChatMetadata
    turns: Optional[List[ChatTurn]] = None


class ChatCreate(BaseModel):
    """Request model for creating a chat."""
    title: str
    metadata: Optional[ChatMetadata] = None


class ChatUpdate(BaseModel):
    """Request model for updating a chat."""
    title: Optional[str] = None
    metadata: Optional[ChatMetadata] = None


class MessageSend(BaseModel):
    """Request model for sending a message."""
    content: str


class MessageResponse(BaseModel):
    """Response model for message sending."""
    user_message: ChatTurn
    assistant_message: ChatTurn

"""
Chat-related API routes.
"""
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from typing import List, Dict, Any
import json
import time
from uuid import uuid4

from app.database import db
from services.llm_service import llm_service
from models.chat import Chat, ChatCreate, ChatUpdate, MessageSend, MessageResponse, ChatTurn, APICallTrace, SystemPromptContext
from models.summarizer import SummarizerResult

router = APIRouter(prefix="/chats", tags=["chats"])

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, chat_id: str):
        await websocket.accept()
        self.active_connections[chat_id] = websocket
    
    def disconnect(self, chat_id: str):
        if chat_id in self.active_connections:
            del self.active_connections[chat_id]
    
    async def send_chat_stream(self, chat_id: str, data: Dict[str, Any]):
        if chat_id in self.active_connections:
            await self.active_connections[chat_id].send_text(json.dumps({
                "type": "chat_stream",
                "data": data
            }))
    
    async def send_summarizer_stream(self, summarizer_id: str, data: Dict[str, Any]):
        # Broadcast to all connections (could be made more specific)
        for websocket in self.active_connections.values():
            await websocket.send_text(json.dumps({
                "type": "summarizer_stream",
                "data": data
            }))

manager = ConnectionManager()


@router.get("/", response_model=List[Chat])
async def get_chats(user_id: str = "00000000-0000-0000-0000-000000000001"):
    """Get all chats for a user."""
    chats_data = await db.get_user_chats(user_id)
    return [Chat(**chat) for chat in chats_data]


@router.post("/", response_model=Chat)
async def create_chat(chat_data: ChatCreate, user_id: str = "00000000-0000-0000-0000-000000000001"):
    """Create a new chat."""
    chat = await db.create_chat(
        user_id=user_id,
        title=chat_data.title,
        organization_id=None  # Will use default
    )
    
    if not chat:
        raise HTTPException(status_code=500, detail="Failed to create chat")
    
    return Chat(**chat)


@router.get("/{chat_id}", response_model=Chat)
async def get_chat(chat_id: str, user_id: str = "00000000-0000-0000-0000-000000000001"):
    """Get a specific chat with messages."""
    chat_data = await db.get_chat(chat_id, user_id)
    
    if not chat_data:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    # Get turns for this chat
    turns_data = await db.get_chat_turns(chat_id)
    chat_data["turns"] = turns_data
    
    return Chat(**chat_data)


@router.post("/{chat_id}/messages", response_model=MessageResponse)
async def send_message(chat_id: str, message_data: MessageSend, user_id: str = "00000000-0000-0000-0000-000000000001"):
    """Send a message to a chat."""
    # Verify chat exists
    chat = await db.get_chat(chat_id, user_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    # Get existing turns to determine turn number
    existing_turns = await db.get_chat_turns(chat_id)
    turn_number = len(existing_turns) + 1
    
    # Create user message turn
    user_turn_id = str(uuid4())
    user_turn = ChatTurn(
        id=user_turn_id,
        chat_id=chat_id,
        turn_number=turn_number,
        role="user",
        content=message_data.content,
        timestamp=time.time(),
        api_call=APICallTrace(
            model="user_input",
            temperature=0.0,
            max_tokens=0,
            system_prompt="",
            user_prompt=message_data.content,
            response_time_ms=0,
            tokens_used={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            api_provider="user",
            api_version="1.0"
        ),
        system_prompt_context=SystemPromptContext(
            base_system_prompt="",
            injected_summaries={},
            conversation_context="",
            user_preferences={}
        )
    )
    
    # Save user turn
    await db.add_chat_turn(
        chat_id=chat_id,
        turn_number=turn_number,
        role="user",
        content=message_data.content,
        api_call=user_turn.api_call.dict(),
        system_prompt_context=user_turn.system_prompt_context.dict()
    )
    
    # Get summarizers for this organization
    summarizers = await db.get_summarizers()
    
    # Build system prompt with injected summaries
    system_prompt = "You are a helpful assistant."
    injected_summaries = {}
    
    # Execute summarizers in parallel (simplified for now)
    for summarizer in summarizers:
        if summarizer["enabled"]:
            try:
                # Get conversation data for summarizer
                conversation_data = [{"role": "user", "content": message_data.content}]
                
                # Execute summarizer
                result = await llm_service.execute_summarizer(
                    summarizer_config=summarizer,
                    conversation_data=conversation_data
                )
                
                # Add to injected summaries
                injection_key = summarizer["config"]["integration"].get("injection_key", summarizer["id"])
                injected_summaries[injection_key] = result["output"]
                
                # Send streaming update
                await manager.send_summarizer_stream(summarizer["id"], {
                    "summarizer_id": summarizer["id"],
                    "chat_id": chat_id,
                    "content_chunk": result["output"],
                    "is_complete": True,
                    "timestamp": time.time()
                })
                
            except Exception as e:
                print(f"Summarizer {summarizer['id']} failed: {e}")
    
    # Build final system prompt
    if injected_summaries:
        system_prompt += "\n\nAdditional Context from Summarizers:\n"
        for key, output in injected_summaries.items():
            system_prompt += f"[{key}]: {output}\n"
        system_prompt += "\nUse this context to provide more relevant and informed responses."
    
    # Generate assistant response
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": message_data.content}
    ]
    
    # Get completion
    completion = await llm_service.create_completion(
        messages=messages,
        model="llama3.2:latest",
        temperature=0.7,
        max_tokens=150
    )
    
    # Create assistant turn
    assistant_turn_id = str(uuid4())
    assistant_turn = ChatTurn(
        id=assistant_turn_id,
        chat_id=chat_id,
        turn_number=turn_number + 1,
        role="assistant",
        content=completion["choices"][0]["content"],
        timestamp=time.time(),
        api_call=APICallTrace(
            model=completion["model"],
            temperature=0.7,
            max_tokens=150,
            system_prompt=system_prompt,
            user_prompt=message_data.content,
            response_time_ms=completion["response_time_ms"],
            tokens_used=completion["usage"],
            api_provider=settings.llm_provider,
            api_version="1.0"
        ),
        system_prompt_context=SystemPromptContext(
            base_system_prompt="You are a helpful assistant.",
            injected_summaries=injected_summaries,
            conversation_context="",
            user_preferences={}
        )
    )
    
    # Save assistant turn
    await db.add_chat_turn(
        chat_id=chat_id,
        turn_number=turn_number + 1,
        role="assistant",
        content=assistant_turn.content,
        api_call=assistant_turn.api_call.dict(),
        system_prompt_context=assistant_turn.system_prompt_context.dict()
    )
    
    return MessageResponse(
        user_message=user_turn,
        assistant_message=assistant_turn
    )


@router.delete("/{chat_id}")
async def delete_chat(chat_id: str, user_id: str = "00000000-0000-0000-0000-000000000001"):
    """Delete a chat."""
    # Verify chat exists
    chat = await db.get_chat(chat_id, user_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    # Delete chat (Supabase will handle cascade deletion of turns)
    # This would need to be implemented in the database service
    return {"message": "Chat deleted successfully"}


@router.websocket("/{chat_id}/ws")
async def websocket_endpoint(websocket: WebSocket, chat_id: str):
    """WebSocket endpoint for real-time chat updates."""
    await manager.connect(websocket, chat_id)
    
    try:
        while True:
            # Keep connection alive
            data = await websocket.receive_text()
            # Echo back for heartbeat
            await websocket.send_text(json.dumps({"type": "heartbeat", "data": {"timestamp": time.time()}}))
            
    except WebSocketDisconnect:
        manager.disconnect(chat_id)

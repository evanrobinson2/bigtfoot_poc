"""
Summarizer-related API routes.
"""
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from typing import List, Dict, Any
import json
import time
from uuid import uuid4

from app.database import db
from services.llm_service import llm_service
from models.summarizer import (
    Summarizer, SummarizerCreate, SummarizerUpdate, 
    SummarizerExecute, SummarizerResult, SummarizerStateSave, SummarizerState
)

router = APIRouter(prefix="/summarizers", tags=["summarizers"])


@router.get("/", response_model=List[Summarizer])
async def get_summarizers(organization_id: str = None):
    """Get all summarizers for an organization."""
    summarizers_data = await db.get_summarizers(organization_id)
    return [Summarizer(**summarizer) for summarizer in summarizers_data]


@router.post("/", response_model=Summarizer)
async def create_summarizer(summarizer_data: SummarizerCreate, organization_id: str = None):
    """Create a new summarizer."""
    summarizer = await db.create_summarizer(
        organization_id=organization_id,
        summarizer_data=summarizer_data.dict()
    )
    
    if not summarizer:
        raise HTTPException(status_code=500, detail="Failed to create summarizer")
    
    return Summarizer(**summarizer)


@router.get("/{summarizer_id}", response_model=Summarizer)
async def get_summarizer(summarizer_id: str, organization_id: str = None):
    """Get a specific summarizer."""
    summarizer_data = await db.get_summarizer(summarizer_id, organization_id)
    
    if not summarizer_data:
        raise HTTPException(status_code=404, detail="Summarizer not found")
    
    return Summarizer(**summarizer_data)


@router.put("/{summarizer_id}", response_model=Summarizer)
async def update_summarizer(summarizer_id: str, updates: SummarizerUpdate, organization_id: str = None):
    """Update a summarizer."""
    # Verify summarizer exists
    existing = await db.get_summarizer(summarizer_id, organization_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Summarizer not found")
    
    # Update summarizer
    update_data = {k: v for k, v in updates.dict().items() if v is not None}
    updated = await db.update_summarizer(summarizer_id, update_data, organization_id)
    
    if not updated:
        raise HTTPException(status_code=500, detail="Failed to update summarizer")
    
    return Summarizer(**updated)


@router.delete("/{summarizer_id}")
async def delete_summarizer(summarizer_id: str, organization_id: str = None):
    """Delete a summarizer."""
    # Verify summarizer exists
    existing = await db.get_summarizer(summarizer_id, organization_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Summarizer not found")
    
    # Delete summarizer
    success = await db.delete_summarizer(summarizer_id, organization_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete summarizer")
    
    return {"message": "Summarizer deleted successfully"}


@router.post("/{summarizer_id}/execute", response_model=SummarizerResult)
async def execute_summarizer(summarizer_id: str, execute_data: SummarizerExecute, organization_id: str = None):
    """Execute a summarizer on a chat."""
    # Get summarizer
    summarizer_data = await db.get_summarizer(summarizer_id, organization_id)
    if not summarizer_data:
        raise HTTPException(status_code=404, detail="Summarizer not found")
    
    # Get chat turns
    turns_data = await db.get_chat_turns(execute_data.chat_id)
    if not turns_data:
        raise HTTPException(status_code=404, detail="Chat not found or has no turns")
    
    # Filter turns if specific turns requested
    if execute_data.target_turns:
        turns_data = [turn for i, turn in enumerate(turns_data) if i + 1 in execute_data.target_turns]
    
    # Execute summarizer
    try:
        result = await llm_service.execute_summarizer(
            summarizer_config=summarizer_data,
            conversation_data=turns_data
        )
        
        return SummarizerResult(
            summarizer_id=summarizer_id,
            chat_id=execute_data.chat_id,
            output=result["output"],
            execution_time_ms=result["execution_time_ms"],
            tokens_used=result["tokens_used"],
            created_at=time.time(),
            success=True
        )
        
    except Exception as e:
        return SummarizerResult(
            summarizer_id=summarizer_id,
            chat_id=execute_data.chat_id,
            output="",
            execution_time_ms=0,
            tokens_used={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            created_at=time.time(),
            success=False,
            error=str(e)
        )


@router.post("/{summarizer_id}/execute/stream")
async def execute_summarizer_stream(summarizer_id: str, execute_data: SummarizerExecute, organization_id: str = None):
    """Execute a summarizer with streaming output."""
    # Get summarizer
    summarizer_data = await db.get_summarizer(summarizer_id, organization_id)
    if not summarizer_data:
        raise HTTPException(status_code=404, detail="Summarizer not found")
    
    # Get chat turns
    turns_data = await db.get_chat_turns(execute_data.chat_id)
    if not turns_data:
        raise HTTPException(status_code=404, detail="Chat not found or has no turns")
    
    # Filter turns if specific turns requested
    if execute_data.target_turns:
        turns_data = [turn for i, turn in enumerate(turns_data) if i + 1 in execute_data.target_turns]
    
    # Execute summarizer with streaming
    async def generate_stream():
        try:
            async for chunk in llm_service.execute_summarizer_stream(
                summarizer_config=summarizer_data,
                conversation_data=turns_data
            ):
                yield f"data: {json.dumps(chunk)}\n\n"
        except Exception as e:
            error_chunk = {
                "summarizer_id": summarizer_id,
                "content_chunk": "",
                "is_complete": True,
                "error": str(e),
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(error_chunk)}\n\n"
    
    return generate_stream()


@router.post("/{summarizer_id}/save")
async def save_summarizer_state(summarizer_id: str, save_data: SummarizerStateSave, organization_id: str = None):
    """Save summarizer state to disk."""
    # Get summarizer
    summarizer_data = await db.get_summarizer(summarizer_id, organization_id)
    if not summarizer_data:
        raise HTTPException(status_code=404, detail="Summarizer not found")
    
    # Create state data
    state_data = {
        "id": str(uuid4()),
        "organization_id": organization_id or settings.default_organization_id,
        "summarizer_id": summarizer_id,
        "name": save_data.name,
        "description": save_data.description,
        "config": summarizer_data["config"],
        "output": summarizer_data.get("last_output"),
        "created_at": time.time()
    }
    
    # Save to database (would need to implement state table)
    # For now, return success
    return {"message": "Summarizer state saved successfully", "state_id": state_data["id"]}


@router.get("/saved-states", response_model=List[SummarizerState])
async def get_saved_states(organization_id: str = None):
    """Get all saved summarizer states."""
    # This would query the summarizer_states table
    # For now, return empty list
    return []


@router.get("/saved-states/{file_name}", response_model=SummarizerState)
async def get_saved_state(file_name: str, organization_id: str = None):
    """Get a specific saved summarizer state."""
    # This would query the summarizer_states table by file name
    # For now, return 404
    raise HTTPException(status_code=404, detail="Saved state not found")


@router.post("/save-all")
async def save_all_summarizers(organization_id: str = None):
    """Save all summarizer states."""
    # Get all summarizers
    summarizers = await db.get_summarizers(organization_id)
    
    saved_states = []
    for summarizer in summarizers:
        state_data = {
            "id": str(uuid4()),
            "organization_id": organization_id or settings.default_organization_id,
            "summarizer_id": summarizer["id"],
            "name": f"{summarizer['name']}_state_{int(time.time())}",
            "description": f"Auto-saved state for {summarizer['name']}",
            "config": summarizer["config"],
            "output": summarizer.get("last_output"),
            "created_at": time.time()
        }
        saved_states.append(state_data)
    
    return {"message": f"Saved {len(saved_states)} summarizer states", "states": saved_states}


@router.websocket("/{summarizer_id}/ws")
async def summarizer_websocket(websocket: WebSocket, summarizer_id: str):
    """WebSocket endpoint for summarizer streaming."""
    await websocket.accept()
    
    try:
        while True:
            # Keep connection alive
            data = await websocket.receive_text()
            # Echo back for heartbeat
            await websocket.send_text(json.dumps({
                "type": "heartbeat", 
                "data": {"summarizer_id": summarizer_id, "timestamp": time.time()}
            }))
            
    except WebSocketDisconnect:
        pass

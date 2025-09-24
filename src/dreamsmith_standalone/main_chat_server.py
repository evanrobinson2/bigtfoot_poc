"""
Main Chat Server - Self-contained Dreamsmith system
Handles chat interface, conversation management, and summarizer integration
"""

import asyncio
import json
import os
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn

from conversation_manager import ConversationManager, get_conversation_manager
from ollama_client import OllamaClient, get_ollama_client
from summarizer_system import SummarizerSystem, get_summarizer_system

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load configuration from environment
def load_config():
    """Load configuration from environment variables"""
    config = {
        'server_port': int(os.getenv('SERVER_PORT', '8003')),
        'server_host': os.getenv('SERVER_HOST', '0.0.0.0'),
        'debug': os.getenv('DEBUG', 'false').lower() == 'true',
        'cors_origins': os.getenv('CORS_ORIGINS', '*').split(','),
        'ws_max_connections': int(os.getenv('WS_MAX_CONNECTIONS', '100')),
        'ws_heartbeat_interval': int(os.getenv('WS_HEARTBEAT_INTERVAL', '30')),
    }
    return config

config = load_config()

# Initialize FastAPI app
app = FastAPI(
    title="Dreamsmith Standalone",
    version="1.0.0",
    debug=config['debug']
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config['cors_origins'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
conversation_manager: Optional[ConversationManager] = None
ollama_client: Optional[OllamaClient] = None
summarizer_system: Optional[SummarizerSystem] = None

# WebSocket connections
websocket_connections: List[WebSocket] = []

# Pydantic models
class MessageRequest(BaseModel):
    content: str
    conversation_id: Optional[str] = None

class ConversationRequest(BaseModel):
    title: str

class ConversationResponse(BaseModel):
    id: str
    title: str
    created_at: float
    updated_at: float
    message_count: int
    is_current: bool

# WebSocket message types
class WebSocketMessage:
    @staticmethod
    def chat_message(conversation_id: str, role: str, content: str, timestamp: float):
        return {
            "type": "chat_message",
            "data": {
                "conversation_id": conversation_id,
                "role": role,
                "content": content,
                "timestamp": timestamp
            }
        }
    
    @staticmethod
    def summarizer_update(summarizer_id: str, status: str, output: str = None, timestamp: float = None):
        return {
            "type": "summarizer_update",
            "data": {
                "summarizer_id": summarizer_id,
                "status": status,
                "output": output,
                "timestamp": timestamp or datetime.now().timestamp()
            }
        }
    
    @staticmethod
    def system_status(status: str, active_summarizers: int, active_conversations: int):
        return {
            "type": "system_status",
            "data": {
                "status": status,
                "active_summarizers": active_summarizers,
                "active_conversations": active_conversations,
                "timestamp": datetime.now().timestamp()
            }
        }

async def broadcast_to_websockets(message: Dict[str, Any]):
    """Broadcast message to all connected WebSocket clients"""
    if not websocket_connections:
        return
    
    disconnected = []
    for websocket in websocket_connections:
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error(f"Error broadcasting to WebSocket: {e}")
            disconnected.append(websocket)
    
    # Remove disconnected clients
    for ws in disconnected:
        websocket_connections.remove(ws)

# API Routes
@app.get("/")
async def root():
    """Serve the main chat interface"""
    try:
        html_path = Path(__file__).parent / "static" / "index.html"
        if html_path.exists():
            return HTMLResponse(content=html_path.read_text())
        else:
            return HTMLResponse(content="""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Dreamsmith Standalone</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 40px; }
                    .container { max-width: 800px; margin: 0 auto; }
                    .status { padding: 10px; margin: 10px 0; border-radius: 5px; }
                    .success { background-color: #d4edda; color: #155724; }
                    .error { background-color: #f8d7da; color: #721c24; }
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>🎭 Dreamsmith Standalone</h1>
                    <div class="status success">
                        ✅ Server is running! Chat interface will be available soon.
                    </div>
                    <p>API endpoints:</p>
                    <ul>
                        <li><code>GET /api/conversations</code> - List conversations</li>
                        <li><code>POST /api/conversations</code> - Create conversation</li>
                        <li><code>POST /api/conversations/{id}/messages</code> - Send message</li>
                        <li><code>GET /api/summarizers</code> - List summarizers</li>
                        <li><code>WS /ws</code> - WebSocket connection</li>
                    </ul>
                </div>
            </body>
            </html>
            """)
    except Exception as e:
        logger.error(f"Error serving root: {e}")
        raise HTTPException(status_code=500, detail="Error serving interface")

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    try:
        ollama_status = await ollama_client.health_check() if ollama_client else False
        summarizer_count = len(summarizer_system.summarizers) if summarizer_system else 0
        conversation_count = len(conversation_manager.conversations) if conversation_manager else 0
        
        return {
            "status": "healthy" if ollama_status else "degraded",
            "ollama_connected": ollama_status,
            "summarizers_active": summarizer_count,
            "conversations_count": conversation_count,
            "websocket_connections": len(websocket_connections),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return {"status": "error", "error": str(e)}

@app.get("/api/conversations", response_model=List[ConversationResponse])
async def list_conversations():
    """List all conversations"""
    try:
        conversations = conversation_manager.list_conversations()
        return [ConversationResponse(**conv) for conv in conversations]
    except Exception as e:
        logger.error(f"Error listing conversations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/conversations")
async def create_conversation(request: ConversationRequest):
    """Create a new conversation"""
    try:
        conversation_id = conversation_manager.create_conversation(request.title)
        conversation = conversation_manager.get_conversation(conversation_id)
        return {
            "id": conversation.id,
            "title": conversation.title,
            "created_at": conversation.created_at,
            "status": "created"
        }
    except Exception as e:
        logger.error(f"Error creating conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """Get a specific conversation"""
    try:
        conversation = conversation_manager.get_conversation(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        return conversation.to_dict()
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/conversations/{conversation_id}/messages")
async def send_message(conversation_id: str, request: MessageRequest):
    """Send a message to a conversation"""
    try:
        conversation = conversation_manager.get_conversation(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Add user message
        user_message = conversation_manager.add_message(
            conversation_id, "user", request.content
        )
        
        if not user_message:
            raise HTTPException(status_code=500, detail="Failed to add user message")
        
        # Broadcast user message
        await broadcast_to_websockets(WebSocketMessage.chat_message(
            conversation_id, "user", request.content, user_message.timestamp
        ))
        
        # Generate AI response
        messages = conversation.get_messages_for_api()
        response_content = ""
        
        async for chunk in ollama_client.generate_completion(messages):
            response_content += chunk
            # Broadcast streaming chunk (not full content)
            await broadcast_to_websockets({
                "type": "streaming_chunk",
                "data": {
                    "conversation_id": conversation_id,
                    "role": "assistant",
                    "chunk": chunk,
                    "full_content": response_content,
                    "timestamp": datetime.now().timestamp()
                }
            })
        
        # Add assistant message
        assistant_message = conversation_manager.add_message(
            conversation_id, "assistant", response_content
        )
        
        # Broadcast final complete message
        await broadcast_to_websockets(WebSocketMessage.chat_message(
            conversation_id, "assistant", response_content, assistant_message.timestamp
        ))
        
        # Trigger summarizer processing
        if summarizer_system:
            await summarizer_system.process_conversation(conversation_id)
        
        return {
            "response": response_content,
            "conversation_id": conversation_id,
            "message_id": assistant_message.id if assistant_message else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/summarizers")
async def list_summarizers():
    """List all summarizers"""
    try:
        if not summarizer_system:
            return []
        
        return [
            {
                "id": summarizer_id,
                "enabled": config.enabled,
                "system_prompt": config.system_prompt,
                "model": config.model,
                "last_output": summarizer_system.get_last_output(summarizer_id)
            }
            for summarizer_id, config in summarizer_system.summarizers.items()
        ]
    except Exception as e:
        logger.error(f"Error listing summarizers: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/summarizers/{summarizer_id}/save")
async def save_summarizer_state(summarizer_id: str, request: dict):
    """Save summarizer state to disk"""
    try:
        if not summarizer_system:
            raise HTTPException(status_code=404, detail="Summarizer system not available")
        
        # Create storage directory if it doesn't exist
        storage_dir = Path("./storage/summarizer_states")
        storage_dir.mkdir(parents=True, exist_ok=True)
        
        # Prepare data to save
        save_data = {
            "summarizer_id": summarizer_id,
            "display_name": request.get("display_name", summarizer_id),
            "output": request.get("output", ""),
            "timestamp": request.get("timestamp", ""),
            "status": request.get("status", "inactive"),
            "saved_at": datetime.now().isoformat(),
            "config": {
                "enabled": request.get("enabled", True),
                "system_prompt": request.get("system_prompt", ""),
                "model": request.get("model", "llama3.2:latest"),
                "schedule_seconds": request.get("schedule_seconds", 20),
                "max_tokens": request.get("max_tokens", 200),
                "temperature": request.get("temperature", 0.7),
                "inject_output": request.get("inject_output", True)
            }
        }
        
        # Save to JSON file
        file_path = storage_dir / f"{summarizer_id}_state.json"
        with open(file_path, 'w') as f:
            json.dump(save_data, f, indent=2)
        
        logger.info(f"💾 Saved summarizer state for {summarizer_id} to {file_path}")
        
        return {
            "success": True,
            "message": f"Summarizer state saved successfully",
            "file_path": str(file_path),
            "saved_at": save_data["saved_at"]
        }
        
    except Exception as e:
        logger.error(f"Error saving summarizer state: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/summarizers/saved-states")
async def list_saved_states():
    """List all saved summarizer states"""
    try:
        storage_dir = Path("./storage/summarizer_states")
        
        if not storage_dir.exists():
            return []
        
        saved_states = []
        for file_path in storage_dir.glob("*_state.json"):
            try:
                with open(file_path, 'r') as f:
                    data = json.load(f)
                    saved_states.append({
                        "file_name": file_path.name,
                        "summarizer_id": data.get("summarizer_id"),
                        "display_name": data.get("display_name"),
                        "saved_at": data.get("saved_at"),
                        "status": data.get("status"),
                        "output_preview": data.get("output", "")[:100] + "..." if len(data.get("output", "")) > 100 else data.get("output", "")
                    })
            except Exception as e:
                logger.warning(f"Error reading saved state {file_path}: {e}")
                continue
        
        # Sort by saved_at date (newest first)
        saved_states.sort(key=lambda x: x.get("saved_at", ""), reverse=True)
        
        return saved_states
        
    except Exception as e:
        logger.error(f"Error listing saved states: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/summarizers/saved-states/{file_name}")
async def get_saved_state(file_name: str):
    """Get a specific saved summarizer state"""
    try:
        storage_dir = Path("./storage/summarizer_states")
        file_path = storage_dir / file_name
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Saved state not found")
        
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        return data
        
    except Exception as e:
        logger.error(f"Error loading saved state: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/summarizers/save-all")
async def save_all_summarizers(request: dict):
    """Save all current summarizer states to disk"""
    try:
        if not summarizer_system:
            raise HTTPException(status_code=404, detail="Summarizer system not available")
        
        # Create storage directory if it doesn't exist
        storage_dir = Path("./storage/summarizer_states")
        storage_dir.mkdir(parents=True, exist_ok=True)
        
        saved_results = []
        errors = []
        
        # Get all current summarizer states
        for summarizer_id, config in summarizer_system.summarizers.items():
            try:
                # Get current output
                current_output = summarizer_system.get_last_output(summarizer_id) or ""
                
                # Prepare data to save
                save_data = {
                    "summarizer_id": summarizer_id,
                    "display_name": request.get("display_names", {}).get(summarizer_id, summarizer_id),
                    "output": current_output,
                    "timestamp": f"Last updated: {datetime.now().strftime('%I:%M:%S %p')}",
                    "status": "active" if config.enabled else "inactive",
                    "saved_at": datetime.now().isoformat(),
                    "config": {
                        "enabled": config.enabled,
                        "system_prompt": config.system_prompt,
                        "model": config.model,
                        "schedule_seconds": config.schedule_seconds,
                        "max_tokens": config.max_tokens,
                        "temperature": config.temperature,
                        "inject_output": config.inject_output
                    }
                }
                
                # Save to JSON file
                file_path = storage_dir / f"{summarizer_id}_state.json"
                with open(file_path, 'w') as f:
                    json.dump(save_data, f, indent=2)
                
                saved_results.append({
                    "summarizer_id": summarizer_id,
                    "file_path": str(file_path),
                    "success": True
                })
                
                logger.info(f"💾 Saved summarizer state for {summarizer_id} to {file_path}")
                
            except Exception as e:
                logger.error(f"Error saving summarizer {summarizer_id}: {e}")
                errors.append({
                    "summarizer_id": summarizer_id,
                    "error": str(e)
                })
        
        return {
            "success": len(errors) == 0,
            "message": f"Saved {len(saved_results)} summarizers successfully",
            "saved_count": len(saved_results),
            "error_count": len(errors),
            "saved_results": saved_results,
            "errors": errors,
            "saved_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in bulk save operation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/summarizers/{summarizer_id}/toggle")
async def toggle_summarizer(summarizer_id: str):
    """Toggle summarizer enabled/disabled"""
    try:
        if not summarizer_system:
            raise HTTPException(status_code=404, detail="Summarizer system not available")
        
        success = summarizer_system.toggle_summarizer(summarizer_id)
        if not success:
            raise HTTPException(status_code=404, detail="Summarizer not found")
        
        return {"status": "toggled", "summarizer_id": summarizer_id}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error toggling summarizer: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await websocket.accept()
    websocket_connections.append(websocket)
    
    logger.info(f"WebSocket connected. Total connections: {len(websocket_connections)}")
    
    try:
        # Send initial status
        await websocket.send_text(json.dumps(WebSocketMessage.system_status(
            "connected", 
            len(summarizer_system.summarizers) if summarizer_system else 0,
            len(conversation_manager.conversations) if conversation_manager else 0
        )))
        
        # Keep connection alive
        while True:
            try:
                # Wait for ping or timeout
                await asyncio.wait_for(websocket.receive_text(), timeout=config['ws_heartbeat_interval'])
            except asyncio.TimeoutError:
                # Send heartbeat
                await websocket.send_text(json.dumps({"type": "heartbeat", "timestamp": datetime.now().timestamp()}))
            except WebSocketDisconnect:
                break
                
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        websocket_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Total connections: {len(websocket_connections)}")

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global conversation_manager, ollama_client, summarizer_system
    
    logger.info("🎬 Starting Dreamsmith Standalone...")
    
    try:
        # Initialize conversation manager
        conversation_manager = get_conversation_manager()
        logger.info("✅ Conversation manager initialized")
        
        # Initialize Ollama client
        ollama_client = await get_ollama_client()
        ollama_status = await ollama_client.health_check()
        if ollama_status:
            logger.info("✅ Ollama client connected")
        else:
            logger.warning("⚠️ Ollama client not connected")
        
        # Initialize summarizer system
        summarizer_system = get_summarizer_system()
        summarizer_system.set_broadcast_callback(broadcast_to_websockets)
        await summarizer_system.start()
        logger.info("✅ Summarizer system started")
        
        logger.info("🚀 Dreamsmith Standalone started successfully!")
        
    except Exception as e:
        logger.error(f"❌ Startup error: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down Dreamsmith Standalone...")
    
    try:
        if summarizer_system:
            await summarizer_system.stop()
            logger.info("✅ Summarizer system stopped")
        
        if conversation_manager:
            await conversation_manager.shutdown()
            logger.info("✅ Conversation manager shutdown")
        
        logger.info("✅ Shutdown complete")
        
    except Exception as e:
        logger.error(f"❌ Shutdown error: {e}")

if __name__ == "__main__":
    # Load environment configuration
    config_file = Path(__file__).parent / "config.env"
    if config_file.exists():
        # Load environment variables from config file
        with open(config_file) as f:
            for line in f:
                if line.strip() and not line.startswith('#'):
                    key, value = line.strip().split('=', 1)
                    os.environ[key] = value
    
    logger.info(f"🌐 Starting server on {config['server_host']}:{config['server_port']}")
    uvicorn.run(
        app, 
        host=config['server_host'], 
        port=config['server_port'],
        log_level="info"
    )

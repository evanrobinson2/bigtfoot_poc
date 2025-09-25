"""
Main FastAPI application for Dreamsmith backend.
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import json
import time

from app.config import settings
from routes import chat, summarizers


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    print(f"🚀 Starting Dreamsmith backend in {settings.environment} mode")
    print(f"📡 LLM Provider: {settings.llm_provider}")
    print(f"🔗 Supabase URL: {settings.supabase_url}")
    
    yield
    
    # Shutdown
    print("🛑 Shutting down Dreamsmith backend")


# Create FastAPI app
app = FastAPI(
    title="Dreamsmith Backend",
    description="AI-powered conversation summarization platform",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router)
app.include_router(summarizers.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Dreamsmith Backend API",
        "version": "1.0.0",
        "environment": settings.environment,
        "llm_provider": settings.llm_provider
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "environment": settings.environment,
        "llm_provider": settings.llm_provider
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Global WebSocket endpoint for system-wide updates."""
    await websocket.accept()
    
    try:
        while True:
            # Keep connection alive with heartbeat
            data = await websocket.receive_text()
            
            # Echo back heartbeat
            await websocket.send_text(json.dumps({
                "type": "heartbeat",
                "data": {"timestamp": time.time()}
            }))
            
    except WebSocketDisconnect:
        pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.environment == "development"
    )

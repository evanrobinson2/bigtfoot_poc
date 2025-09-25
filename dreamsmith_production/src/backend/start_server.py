#!/usr/bin/env python3
"""
Startup script for Dreamsmith backend server.
"""
import uvicorn
from app.config import settings

if __name__ == "__main__":
    print("🚀 Starting Dreamsmith Backend Server")
    print(f"📡 Environment: {settings.environment}")
    print(f"🤖 LLM Provider: {settings.llm_provider}")
    print(f"🔗 Supabase URL: {settings.supabase_url}")
    print(f"🌐 CORS Origins: {', '.join(settings.cors_origins)}")
    print("-" * 50)
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.environment == "development",
        log_level=settings.log_level.lower(),
        access_log=True
    )

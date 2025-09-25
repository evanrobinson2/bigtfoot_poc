#!/usr/bin/env python3
"""
Minimal test server to verify the setup works.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Create a simple FastAPI app
app = FastAPI(title="Dreamsmith Test Server")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Dreamsmith Test Server", "status": "running"}

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "message": "Server is running"}

@app.get("/test-db")
async def test_database():
    """Test database connection."""
    try:
        from app.database import db
        # Test a simple query
        result = await db._execute_query("SELECT COUNT(*) as count FROM organizations")
        return {"status": "success", "organizations": result[0]["count"]}
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    print("🚀 Starting Dreamsmith Test Server")
    uvicorn.run(
        "test_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

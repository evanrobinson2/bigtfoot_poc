"""
Dreamsmith Agent Interceptor Filter

This filter intercepts completions and routes them to Dreamsmith agents
when the chat contains the Dreamsmith validation token.
"""

import json
import requests
from typing import Dict, Any, Optional

def dreamsmith_interceptor(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    OpenWebUI filter function that intercepts completions and routes to Dreamsmith agents.
    
    Args:
        data: The completion request data from OpenWebUI
        
    Returns:
        Modified data dict (either original or routed to Dreamsmith)
    """
    
    print(f"🔍 Dreamsmith filter called with data keys: {list(data.keys())}")
    
    # Check if this is a Dreamsmith-managed chat
    if not _is_dreamsmith_chat(data):
        print("📤 Passing through to normal OpenWebUI completion")
        return data  # Pass through unchanged
    
    # Route to Dreamsmith orchestrator
    try:
        # Get the orchestrator URL from environment or use default
        orchestrator_url = "http://host.docker.internal:8001/api/process_completion"
        
        # Forward the completion request to Dreamsmith
        response = requests.post(
            orchestrator_url,
            json=data,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        if response.status_code == 200:
            # Return the Dreamsmith-processed response
            return response.json()
        else:
            print(f"Dreamsmith orchestrator error: {response.status_code} - {response.text}")
            return data  # Fallback to original
            
    except Exception as e:
        print(f"Error routing to Dreamsmith: {e}")
        return data  # Fallback to original

def _is_dreamsmith_chat(data: Dict[str, Any]) -> bool:
    """
    Check if this chat should be handled by Dreamsmith.
    
    Args:
        data: The completion request data
        
    Returns:
        True if this is a Dreamsmith-managed chat
    """
    # Look for Dreamsmith validation token in system prompt
    messages = data.get("messages", [])
    for message in messages:
        if message.get("role") == "system":
            content = message.get("content", "")
            if "DREAMSMITH_AGENT_VALIDATION_TOKEN_2024" in content:
                return True
    
    # Also check chat metadata if available
    chat_id = data.get("chat_id")
    if chat_id:
        # You could check against your agent registry here
        # For now, we'll rely on the system prompt check
        pass
    
    return False

# OpenWebUI expects this function to be callable
def filter(data: Dict[str, Any]) -> Dict[str, Any]:
    """Main filter function called by OpenWebUI."""
    return dreamsmith_interceptor(data)

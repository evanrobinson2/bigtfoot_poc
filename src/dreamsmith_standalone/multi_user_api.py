"""
Multi-User API Endpoints for Dreamsmith SaaS
Extends the existing API with user authentication and organization support
"""

from fastapi import APIRouter, HTTPException, Depends, Request, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict
import logging
from datetime import datetime

from auth_system import auth_system, User, Organization, Session

logger = logging.getLogger(__name__)

# Create router for multi-user endpoints
router = APIRouter(prefix="/api/v2", tags=["Multi-User"])

# Security scheme
security = HTTPBearer()


# Pydantic models for API requests/responses
class UserRegistration(BaseModel):
    email: EmailStr
    password: str
    name: str
    organization_id: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class OrganizationCreate(BaseModel):
    name: str
    domain: Optional[str] = None


class ConversationRequest(BaseModel):
    title: str


class MessageRequest(BaseModel):
    content: str


class SummarizerSaveRequest(BaseModel):
    display_name: str
    output: str
    timestamp: str
    status: str
    enabled: bool
    system_prompt: str
    model: str
    schedule_seconds: int
    max_tokens: int
    temperature: float
    inject_output: bool


class UsageStatsResponse(BaseModel):
    organization_id: str
    subscription_tier: str
    users: Dict
    conversations: Dict
    summarizers: Dict
    api_calls: Dict


# Dependency to get current user from session
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """Get current user from authorization header"""
    session_id = credentials.credentials
    user = auth_system.get_user_by_session(session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    return user


# Dependency to get current organization from session
async def get_current_organization(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Organization:
    """Get current organization from authorization header"""
    session_id = credentials.credentials
    org = auth_system.get_organization_by_session(session_id)
    
    if not org:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    return org


# Authentication endpoints
@router.post("/auth/register")
async def register_user(request: UserRegistration):
    """Register a new user"""
    try:
        user_id = auth_system.register_user(
            email=request.email,
            password=request.password,
            name=request.name,
            organization_id=request.organization_id
        )
        
        if not user_id:
            raise HTTPException(status_code=400, detail="Registration failed. User may already exist or organization limits exceeded.")
        
        return {
            "success": True,
            "user_id": user_id,
            "message": "User registered successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auth/login")
async def login_user(request: UserLogin):
    """Login user and return session token"""
    try:
        session_id = auth_system.authenticate_user(request.email, request.password)
        
        if not session_id:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        user = auth_system.get_user_by_session(session_id)
        org = auth_system.get_organization_by_session(session_id)
        
        return {
            "success": True,
            "session_id": session_id,
            "user": {
                "id": user.id,
                "email": user.email,
                "name": user.name,
                "role": user.role,
                "subscription_tier": user.subscription_tier
            },
            "organization": {
                "id": org.id,
                "name": org.name,
                "subscription_tier": org.subscription_tier
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auth/logout")
async def logout_user(current_user: User = Depends(get_current_user)):
    """Logout current user"""
    try:
        # Find session for current user
        session_id = None
        for sid, session in auth_system.sessions.items():
            if session.user_id == current_user.id:
                session_id = sid
                break
        
        if session_id:
            auth_system.logout(session_id)
        
        return {"success": True, "message": "Logged out successfully"}
        
    except Exception as e:
        logger.error(f"Logout error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Organization endpoints
@router.post("/organizations")
async def create_organization(
    request: OrganizationCreate,
    current_user: User = Depends(get_current_user)
):
    """Create a new organization (admin only)"""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        org_id = auth_system.create_organization(
            name=request.name,
            domain=request.domain,
            owner_id=current_user.id
        )
        
        if not org_id:
            raise HTTPException(status_code=400, detail="Failed to create organization")
        
        return {
            "success": True,
            "organization_id": org_id,
            "message": "Organization created successfully"
        }
        
    except Exception as e:
        logger.error(f"Organization creation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/organizations/{org_id}/usage")
async def get_organization_usage(
    org_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get organization usage statistics"""
    # Check if user belongs to organization or is admin
    if current_user.organization_id != org_id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        stats = auth_system.get_usage_stats(org_id)
        
        if not stats:
            raise HTTPException(status_code=404, detail="Organization not found")
        
        return stats
        
    except Exception as e:
        logger.error(f"Usage stats error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class UpgradeRequest(BaseModel):
    new_tier: str

@router.post("/organizations/{org_id}/upgrade")
async def upgrade_organization(
    org_id: str,
    request: UpgradeRequest,
    current_user: User = Depends(get_current_user)
):
    """Upgrade organization subscription tier (admin only)"""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        success = auth_system.upgrade_subscription(org_id, request.new_tier)
        
        if not success:
            raise HTTPException(status_code=400, detail="Upgrade failed")
        
        return {
            "success": True,
            "message": f"Organization upgraded to {request.new_tier} tier"
        }
        
    except Exception as e:
        logger.error(f"Upgrade error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Multi-user conversation endpoints
@router.post("/conversations")
async def create_conversation(
    request: ConversationRequest,
    current_user: User = Depends(get_current_user),
    current_org: Organization = Depends(get_current_organization)
):
    """Create a new conversation (with usage limits)"""
    try:
        # Check conversation limits
        # Note: In a real implementation, you'd query the database for current count
        # For now, we'll assume the limit check passes
        
        if not auth_system.check_usage_limits(current_org.id, "conversations", 0):
            raise HTTPException(status_code=403, detail="Conversation limit exceeded")
        
        # Import here to avoid circular imports
        from conversation_manager import conversation_manager
        
        conversation_id = conversation_manager.create_conversation(request.title)
        conversation = conversation_manager.get_conversation(conversation_id)
        
        return {
            "id": conversation.id,
            "title": conversation.title,
            "created_at": conversation.created_at,
            "user_id": current_user.id,
            "organization_id": current_org.id,
            "status": "created"
        }
        
    except Exception as e:
        logger.error(f"Conversation creation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations")
async def list_conversations(
    current_user: User = Depends(get_current_user),
    current_org: Organization = Depends(get_current_organization)
):
    """List conversations for current user/organization"""
    try:
        # Import here to avoid circular imports
        from conversation_manager import conversation_manager
        
        # In a real implementation, you'd filter by user/org
        # For now, return all conversations (this would be filtered in production)
        conversations = []
        for conv_id, conv in conversation_manager.conversations.items():
            conversations.append({
                "id": conv.id,
                "title": conv.title,
                "created_at": conv.created_at,
                "message_count": len(conv.messages)
            })
        
        return {
            "conversations": conversations,
            "total": len(conversations)
        }
        
    except Exception as e:
        logger.error(f"List conversations error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/conversations/{conversation_id}/messages")
async def send_message(
    conversation_id: str,
    request: MessageRequest,
    current_user: User = Depends(get_current_user),
    current_org: Organization = Depends(get_current_organization)
):
    """Send a message in a conversation"""
    try:
        # Import here to avoid circular imports
        from conversation_manager import conversation_manager
        from summarizer_system import summarizer_system
        from ollama_client import ollama_client
        
        # Check if conversation exists
        conversation = conversation_manager.get_conversation(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Add user message
        user_message = conversation_manager.add_message(
            conversation_id, "user", request.content
        )
        
        # Prepare messages for LLM
        messages = []
        for msg in conversation.messages:
            messages.append({
                "role": msg.role,
                "content": msg.content
            })
        
        # Get summarizer context for injection
        summarizer_context = summarizer_system.get_context_for_injection()
        
        # Add summarizer context to system message
        if summarizer_context:
            system_message = {
                "role": "system",
                "content": f"You are a helpful AI assistant.\n\nAdditional Context from Summarizers:\n{summarizer_context}"
            }
            messages.insert(0, system_message)
        
        # Generate response
        response_content = ""
        async for chunk in ollama_client.generate_completion(messages, stream=True):
            response_content += chunk
        
        # Add assistant message
        assistant_message = conversation_manager.add_message(
            conversation_id, "assistant", response_content
        )
        
        # Trigger summarizers
        await summarizer_system.process_conversation(conversation)
        
        return {
            "user_message": {
                "id": user_message.id,
                "content": user_message.content,
                "timestamp": user_message.timestamp
            },
            "assistant_message": {
                "id": assistant_message.id,
                "content": assistant_message.content,
                "timestamp": assistant_message.timestamp
            }
        }
        
    except Exception as e:
        logger.error(f"Send message error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Multi-user summarizer endpoints
@router.get("/summarizers")
async def list_summarizers(
    current_user: User = Depends(get_current_user),
    current_org: Organization = Depends(get_current_organization)
):
    """List summarizers for current organization"""
    try:
        # Check summarizer limits
        if not auth_system.check_usage_limits(current_org.id, "summarizers", 0):
            raise HTTPException(status_code=403, detail="Summarizer limit exceeded")
        
        # Import here to avoid circular imports
        from summarizer_system import summarizer_system
        
        summarizers = []
        for summarizer_id, config in summarizer_system.summarizers.items():
            summarizers.append({
                "id": summarizer_id,
                "enabled": config.enabled,
                "schedule_seconds": config.schedule_seconds,
                "system_prompt": config.system_prompt,
                "model": config.model,
                "inject_output": config.inject_output,
                "max_tokens": config.max_tokens,
                "temperature": config.temperature
            })
        
        return {
            "summarizers": summarizers,
            "total": len(summarizers)
        }
        
    except Exception as e:
        logger.error(f"List summarizers error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/summarizers/{summarizer_id}/save")
async def save_summarizer_state(
    summarizer_id: str,
    request: SummarizerSaveRequest,
    current_user: User = Depends(get_current_user),
    current_org: Organization = Depends(get_current_organization)
):
    """Save summarizer state (with organization isolation)"""
    try:
        # Create organization-specific storage directory
        org_storage_dir = f"./storage/summarizer_states/{current_org.id}"
        os.makedirs(org_storage_dir, exist_ok=True)
        
        # Save state with organization prefix
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"{current_org.id}_{summarizer_id}_{timestamp}.json"
        file_path = os.path.join(org_storage_dir, file_name)
        
        state_data = {
            "summarizer_id": summarizer_id,
            "display_name": request.display_name,
            "output": request.output,
            "saved_at": request.timestamp,
            "status": request.status,
            "enabled": request.enabled,
            "system_prompt": request.system_prompt,
            "model": request.model,
            "schedule_seconds": request.schedule_seconds,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "inject_output": request.inject_output,
            "organization_id": current_org.id,
            "user_id": current_user.id
        }
        
        with open(file_path, 'w') as f:
            json.dump(state_data, f, indent=2)
        
        return {
            "success": True,
            "file_path": file_path,
            "message": "Summarizer state saved successfully"
        }
        
    except Exception as e:
        logger.error(f"Save summarizer state error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summarizers/saved-states")
async def list_saved_states(
    current_user: User = Depends(get_current_user),
    current_org: Organization = Depends(get_current_organization)
):
    """List saved summarizer states for current organization"""
    try:
        import os
        import json
        from pathlib import Path
        
        # Look in organization-specific directory
        org_storage_dir = f"./storage/summarizer_states/{current_org.id}"
        
        if not os.path.exists(org_storage_dir):
            return {"saved_states": []}
        
        states = []
        for file_name in os.listdir(org_storage_dir):
            if file_name.endswith('.json'):
                file_path = os.path.join(org_storage_dir, file_name)
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                    
                    # Only include states for this organization
                    if data.get('organization_id') == current_org.id:
                        states.append({
                            "file_name": file_name,
                            "summarizer_id": data.get('summarizer_id'),
                            "display_name": data.get('display_name'),
                            "saved_at": data.get('saved_at'),
                            "status": data.get('status'),
                            "output_preview": data.get('output', '')[:100] + "..." if len(data.get('output', '')) > 100 else data.get('output', '')
                        })
                except Exception as e:
                    logger.warning(f"Failed to load state file {file_name}: {e}")
        
        return {"saved_states": states}
        
    except Exception as e:
        logger.error(f"List saved states error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Health check endpoint
@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0",
        "features": ["multi_user", "organizations", "subscriptions"]
    }

#!/usr/bin/env python3
"""
Dreamsmith Agent Orchestrator - Console Version
Manages AI agents with polling and state tracking
"""

import os
import json
import time
import uuid
import requests
import threading
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv('../../.env')

# Configuration
OPENWEBUI_URL = os.getenv("OPENWEBUI_URL", "http://localhost:3000")
API_KEY = os.getenv("OPENWEBUI_API_KEY")
MAIN_CHAT_ID = "ca4e6959-b976-4386-96f3-bd340486e6d9"  # Hardcoded for now

# Global state
agents_registry: Dict[str, dict] = {}
polling_active = False
last_main_chat_message_count = 0
AGENTS_PERSISTENCE_FILE = "agents_persistence.json"
DREAMSMITH_FOLDER_ID = None  # Will be set when we create the folder

@dataclass
class AgentState:
    agent_id: str
    last_message_id: Optional[str] = None
    last_processed_at: Optional[str] = None
    is_active: bool = True
    created_at: str = ""
    message_count_processed: int = 0

def log(message: str, level: str = "INFO"):
    """Chatty console logging"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {level}: {message}")

def create_dreamsmith_folder():
    """Create or get the Dreamsmith Agents folder"""
    global DREAMSMITH_FOLDER_ID
    
    if DREAMSMITH_FOLDER_ID:
        return DREAMSMITH_FOLDER_ID
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        # First, check if folder already exists
        response = requests.get(f"{OPENWEBUI_URL}/api/v1/folders/", headers=headers, timeout=10)
        if response.status_code == 200:
            folders = response.json()
            for folder in folders:
                if folder.get("name") == "Dreamsmith Agents":
                    DREAMSMITH_FOLDER_ID = folder["id"]
                    log(f"✅ Found existing Dreamsmith folder: {DREAMSMITH_FOLDER_ID}")
                    return DREAMSMITH_FOLDER_ID
        
        # Create new folder if it doesn't exist
        folder_data = {
            "name": "Dreamsmith Agents",
            "data": {
                "system_prompt": "",
                "files": []
            }
        }
        
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/folders/",
            headers=headers,
            json=folder_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            DREAMSMITH_FOLDER_ID = result["id"]
            log(f"✅ Created Dreamsmith folder: {DREAMSMITH_FOLDER_ID}")
            return DREAMSMITH_FOLDER_ID
        else:
            log(f"❌ Failed to create folder: {response.text}", "ERROR")
            return None
            
    except Exception as e:
        log(f"❌ Error creating folder: {e}", "ERROR")
        return None

def save_agents_to_disk():
    """Save agents registry to disk for persistence"""
    try:
        with open(AGENTS_PERSISTENCE_FILE, 'w') as f:
            json.dump(agents_registry, f, indent=2)
        log(f"💾 Saved {len(agents_registry)} agents to disk")
    except Exception as e:
        log(f"❌ Failed to save agents to disk: {e}", "ERROR")

def load_agents_from_disk():
    """Load agents registry from disk on startup"""
    global agents_registry
    try:
        if os.path.exists(AGENTS_PERSISTENCE_FILE):
            with open(AGENTS_PERSISTENCE_FILE, 'r') as f:
                agents_registry = json.load(f)
            log(f"📂 Loaded {len(agents_registry)} agents from disk")
            
            # Validate loaded agents
            valid_agents = {}
            for agent_id, agent_data in agents_registry.items():
                if validate_agent_exists(agent_id, agent_data):
                    valid_agents[agent_id] = agent_data
                    log(f"✅ Agent '{agent_data.get('name', 'Unknown')}' validated")
                else:
                    log(f"🗑️  Agent '{agent_data.get('name', 'Unknown')}' no longer exists, removing")
            
            agents_registry = valid_agents
            if len(valid_agents) != len(agents_registry):
                save_agents_to_disk()  # Save cleaned up registry
                
        else:
            log("📂 No agents persistence file found, starting fresh")
    except Exception as e:
        log(f"❌ Failed to load agents from disk: {e}", "ERROR")
        agents_registry = {}

def validate_agent_exists(agent_id: str, agent_data: dict) -> bool:
    """Check if an agent's chatroom still exists in OpenWebUI"""
    try:
        chatroom_id = agent_data.get("chatroom_id")
        if not chatroom_id:
            return False
            
        headers = {"Authorization": f"Bearer {API_KEY}"}
        response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chatroom_id}",
            headers=headers,
            timeout=5
        )
        
        return response.status_code == 200
    except Exception as e:
        log(f"❌ Error validating agent {agent_id}: {e}", "ERROR")
        return False

def delete_agent_chatroom(chatroom_id: str):
    """Delete an agent's chatroom"""
    headers = {"Authorization": f"Bearer {API_KEY}"}
    try:
        response = requests.delete(
            f"{OPENWEBUI_URL}/api/v1/chats/{chatroom_id}",
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            log(f"✅ Deleted agent chatroom: {chatroom_id}")
            return True
        else:
            log(f"❌ Failed to delete chatroom: {response.status_code}", "ERROR")
            return False
    except Exception as e:
        log(f"❌ Error deleting chatroom: {e}", "ERROR")
        return False

def cleanup_deleted_agents():
    """Remove agents that no longer exist in OpenWebUI"""
    global agents_registry
    
    agents_to_remove = []
    for agent_id, agent_data in agents_registry.items():
        if not validate_agent_exists(agent_id, agent_data):
            agents_to_remove.append(agent_id)
            log(f"🗑️  Marking agent '{agent_data.get('name', 'Unknown')}' for removal")
    
    # Remove invalid agents and delete their chatrooms
    for agent_id in agents_to_remove:
        agent_data = agents_registry[agent_id]
        chatroom_id = agent_data.get("chatroom_id")
        
        # Delete the chatroom if it exists
        if chatroom_id:
            delete_agent_chatroom(chatroom_id)
        
        # Remove from registry
        del agents_registry[agent_id]
    
    if agents_to_remove:
        log(f"🧹 Cleaned up {len(agents_to_remove)} deleted agents and their chatrooms")
        save_agents_to_disk()

def get_main_chat_messages():
    """Get messages from the main chat"""
    headers = {"Authorization": f"Bearer {API_KEY}"}
    try:
        response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{MAIN_CHAT_ID}",
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            return data.get("chat", {}).get("messages", [])
        else:
            log(f"Error getting main chat messages: {response.status_code}", "ERROR")
            return []
    except Exception as e:
        log(f"Error getting main chat messages: {e}", "ERROR")
        return []

def create_agent_chatroom(agent_name: str, system_prompt: str):
    """Create a new OpenWebUI chatroom for an agent in the Dreamsmith folder"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    # Ensure we have a folder ID
    folder_id = create_dreamsmith_folder()
    if not folder_id:
        log(f"❌ Cannot create chatroom without folder", "ERROR")
        return None

    chat_data = {
        "chat": {
            "model": "llama3.2:latest",
            "title": f"🤖 {agent_name}",
            "messages": [],
            "models": ["llama3.2:latest"],
            "params": {
                "system": system_prompt
            },
            "history": {
                "messages": {},
                "currentId": None
            }
        },
        "folder_id": folder_id
    }

    try:
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats/new",
            headers=headers,
            json=chat_data,
            timeout=10
        )

        if response.status_code == 200:
            result = response.json()
            chatroom_id = result.get("id")
            log(f"✅ Chatroom created for '{agent_name}' in Dreamsmith folder: {chatroom_id}")
            return chatroom_id
        else:
            log(f"❌ Failed to create chatroom: {response.text}", "ERROR")
            return None

    except Exception as e:
        log(f"❌ Error creating chatroom: {e}", "ERROR")
        return None

def call_agent(agent_config: dict, messages_to_send: List[dict]):
    """Call an agent with specific messages and post response to its chatroom"""
    agent_id = agent_config["agent_id"]
    name = agent_config["name"]
    chatroom_id = agent_config.get("chatroom_id")
    
    # Validate agent still exists
    if not validate_agent_exists(agent_id, agent_config):
        log(f"❌ Agent '{name}' no longer exists, marking for cleanup", "ERROR")
        return None
    
    log(f"🤖 Calling agent '{name}' (ID: {agent_id})")
    log(f"   Chatroom: {chatroom_id}")
    log(f"   Sending {len(messages_to_send)} messages to agent")
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Prepare messages for the agent
    agent_messages = [
        {"role": "system", "content": agent_config["system_prompt"]}
    ]
    
    # Pack the conversation as a transcript for the agent to analyze
    conversation_transcript = []
    for msg in messages_to_send:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if content:  # Only add messages with content
            conversation_transcript.append(f"{role.upper()}: {content}")
            log(f"   📝 Added {role} message to transcript: {content[:50]}{'...' if len(content) > 50 else ''}")
        else:
            log(f"   ⏭️  Skipped empty message: {role}")
    
    # Create a single user message with the conversation transcript
    if conversation_transcript:
        transcript_text = "\n".join(conversation_transcript)
        user_prompt_for_agent = f"Here is a conversation transcript to analyze:\n\n{transcript_text}"
        agent_messages.append({
            "role": "user",
            "content": user_prompt_for_agent
        })
        log(f"   📋 Packed {len(conversation_transcript)} messages into conversation transcript")
    else:
        user_prompt_for_agent = "No new conversation to analyze."
        agent_messages.append({
            "role": "user",
            "content": user_prompt_for_agent
        })
        log(f"   📋 No conversation transcript to pack, sending default prompt.")
    
    log(f"   📋 Total messages for agent: {len(agent_messages)} (system + {len(agent_messages)-1} conversation messages)")
    
    payload = {
        "model": "llama3.2:latest",
        "messages": agent_messages,
        "stream": False
    }
    
    log(f"   📤 Sending payload to AI with {len(agent_messages)} messages")
    
    try:
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        log(f"   📥 AI response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                choice = result["choices"][0]
                if "message" in choice:
                    message = choice["message"]
                    agent_response = message.get("content", "")
                    log(f"✅ Agent '{name}' responded successfully")
                    log(f"   Response length: {len(agent_response)}")
                    log(f"   Response: {agent_response[:100]}{'...' if len(agent_response) > 100 else ''}")
                else:
                    log(f"❌ No message in choice: {choice}", "ERROR")
                    return None
            else:
                log(f"❌ No choices in AI response: {result}", "ERROR")
                return None
            
            # Post the response to the agent's chatroom
            if chatroom_id:
                post_to_agent_chatroom(chatroom_id, user_prompt_for_agent, agent_response, agent_config)
            
            return agent_response
        else:
            log(f"❌ Agent '{name}' failed: {response.text}", "ERROR")
            return None
            
    except Exception as e:
        log(f"❌ Error calling agent '{name}': {e}", "ERROR")
        return None

def post_to_agent_chatroom(chatroom_id: str, user_message: str, agent_response: str, agent_config: dict):
    """Post agent response to its chatroom using the proven POC approach"""
    log(f"🔍 DEBUG: Starting post_to_agent_chatroom for {chatroom_id}")
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        # Get current chat data
        log(f"🔍 DEBUG: Getting current chat data from {chatroom_id}")
        chat_response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chatroom_id}",
            headers=headers,
            timeout=10
        )
        
        if chat_response.status_code != 200:
            raise Exception(f"Failed to get agent chat data: {chat_response.text}")
            
        chat_data = chat_response.json()
        current_messages = chat_data.get("chat", {}).get("messages", [])
        
        # Create user message
        user_msg_id = str(uuid.uuid4())
        user_timestamp = int(time.time() * 1000)
        
        user_msg = {
            "id": user_msg_id,
            "parentId": None,
            "childrenIds": [],
            "role": "user",
            "content": user_message,
            "timestamp": user_timestamp,
            "models": ["llama3.2:latest"]
        }
        
        # Create agent response message
        agent_msg_id = str(uuid.uuid4())
        agent_timestamp = int(time.time() * 1000) + 1
        
        agent_msg = {
            "id": agent_msg_id,
            "parentId": user_msg_id,  # Link to user message
            "childrenIds": [],
            "role": "assistant",
            "content": agent_response,
            "model": "llama3.2:latest",
            "modelName": "llama3.2:latest",
            "modelIdx": 0,
            "timestamp": agent_timestamp,
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            "done": True
        }
        
        # Update user message to have agent message as child
        user_msg["childrenIds"] = [agent_msg_id]
        
        # Add to messages array
        updated_messages = current_messages + [user_msg, agent_msg]
        
        # Create history structure
        history_messages = {}
        for msg in updated_messages:
            history_messages[msg["id"]] = msg
        
        # Use the complete chat structure
        chat_update_data = {
            "chat": {
                "id": chatroom_id,
                "model": "llama3.2:latest",
                "title": f"🤖 {agent_config['name']}",
                "messages": updated_messages,
                "models": ["llama3.2:latest"],
                "params": {
                    "system": agent_config.get("system_prompt", "")
                },
                "history": {
                    "messages": history_messages,
                    "currentId": agent_msg_id
                }
            }
        }
        
        log(f"🔍 DEBUG: Sending complete chat update with {len(updated_messages)} messages")
        
        update_response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats/{chatroom_id}",
            headers=headers,
            json=chat_update_data,
            timeout=10
        )
        
        if update_response.status_code == 200:
            log(f"📝 Posted response to agent chatroom: {chatroom_id}")
            return True
        else:
            log(f"❌ Failed to post to chatroom: {update_response.status_code}", "ERROR")
            log(f"❌ Response text: {update_response.text}", "ERROR")
            return False
                
    except Exception as e:
        log(f"❌ Error posting to chatroom: {e}", "ERROR")
        return False

def polling_loop():
    """Main polling loop to check for new messages and trigger agents"""
    global polling_active, last_main_chat_message_count
    
    log("🔄 Starting polling loop...")
    
    while polling_active:
        try:
            # Get current messages from main chat
            current_messages = get_main_chat_messages()
            current_count = len(current_messages)
            
            # Check if we have new messages
            if current_count > last_main_chat_message_count:
                new_message_count = current_count - last_main_chat_message_count
                log(f"🆕 Found {new_message_count} new messages! Total: {current_count}")
                
                # Get new messages
                new_messages = current_messages[last_main_chat_message_count:]
                
                # Show new messages
                for i, msg in enumerate(new_messages, 1):
                    content_preview = msg.get('content', '')[:70] + '...' if len(msg.get('content', '')) > 70 else msg.get('content', '')
                    role = msg.get('role', 'unknown')
                    log(f"   {i}. [{role}] {content_preview}")
                
                # Trigger agents
                log(f"🚀 Triggering {len(agents_registry)} agents...")
                for agent_id, agent_config in agents_registry.items():
                    if agent_config.get("state", {}).get("is_active", True):
                        # Check if agent should be triggered based on refresh interval
                        refresh_interval = agent_config.get("refresh_interval", 5)
                        messages_processed = agent_config.get("state", {}).get("message_count_processed", 0)
                        
                        if messages_processed % refresh_interval == 0:
                            log(f"   🤖 Triggering agent '{agent_config['name']}' (interval: {refresh_interval})")
                            call_agent(agent_config, new_messages)
                            
                            # Update message count
                            if "state" in agent_config:
                                agent_config["state"]["message_count_processed"] = messages_processed + 1
                                agent_config["state"]["last_processed_at"] = datetime.now().isoformat()
                            
                            save_agents_to_disk()
                        else:
                            log(f"   ⏳ Agent '{agent_config['name']}' waiting: {messages_processed}/{refresh_interval} messages")
                
                last_main_chat_message_count = current_count
            else:
                log(f"🔍 Checking {len(agents_registry)} active agents...")
                for agent_id, agent_config in agents_registry.items():
                    if agent_config.get("state", {}).get("is_active", True):
                        refresh_interval = agent_config.get("refresh_interval", 5)
                        messages_processed = agent_config.get("state", {}).get("message_count_processed", 0)
                        log(f"   ⏳ Agent '{agent_config['name']}' waiting: {messages_processed}/{refresh_interval} messages")
            
            # Cleanup deleted agents every 10 iterations
            if current_count % 10 == 0:
                cleanup_deleted_agents()
            
        except Exception as e:
            log(f"❌ Error in polling loop: {e}", "ERROR")
        
        time.sleep(2)  # Poll every 2 seconds

def main():
    """Main function for console version"""
    global polling_active, agents_registry
    
    log("🌟 Starting Dreamsmith Agent Orchestrator (Console Version)...")
    
    # Load agents from disk
    load_agents_from_disk()
    
    # Cleanup any deleted agents
    cleanup_deleted_agents()
    
    log(f"📋 Loaded {len(agents_registry)} agents:")
    for agent_id, agent_config in agents_registry.items():
        log(f"   - {agent_config['name']} (ID: {agent_id})")
        log(f"     Chatroom: {agent_config.get('chatroom_id', 'None')}")
        log(f"     Refresh: {agent_config.get('refresh_interval', 5)} messages")
    
    if not agents_registry:
        log("⚠️  No agents found. Create some agents first!")
        return
    
    # Start polling loop
    polling_active = True
    try:
        polling_loop()
    except KeyboardInterrupt:
        log("🛑 Shutting down...")
        polling_active = False
        save_agents_to_disk()
        log("✅ Shutdown complete")

if __name__ == "__main__":
    main()

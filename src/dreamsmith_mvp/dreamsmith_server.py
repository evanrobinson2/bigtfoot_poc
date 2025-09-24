"""
Dreamsmith MVP - Single FastAPI server for headless summarizer management
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import json
import os
import time
import asyncio
import requests
from datetime import datetime
import threading
import argparse
from concurrent.futures import ThreadPoolExecutor

app = FastAPI(title="Dreamsmith MVP", version="0.1.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Parse command line arguments
def parse_args():
    parser = argparse.ArgumentParser(description="Dreamsmith MVP - Summarizer Management Server")
    parser.add_argument("--openwebui-url", default="http://localhost:3000", 
                       help="OpenWebUI server URL (default: http://localhost:3000)")
    parser.add_argument("--api-key", default="sk-edc2a095193b4b35838d6cead56fb649",
                       help="OpenWebUI API key")
    parser.add_argument("--chat-id", required=True,
                       help="OpenWebUI chat ID to monitor (required)")
    parser.add_argument("--port", type=int, default=8003,
                       help="Server port (default: 8003)")
    parser.add_argument("--summarizers-folder", default="summarizers",
                       help="Folder containing summarizer configs (default: summarizers)")
    parser.add_argument("--no-conversation-mode", action="store_true",
                       help="Run in standby mode without monitoring any conversation")
    parser.add_argument("--max-threads", type=int, default=4,
                       help="Maximum number of concurrent summarizer threads (default: 4)")
    return parser.parse_args()

# Parse arguments
args = parse_args()

# Configuration
OPENWEBUI_URL = args.openwebui_url
API_KEY = args.api_key
MAIN_CHAT_ID = args.chat_id
SUMMARIZERS_FOLDER = args.summarizers_folder
RESULTS_FOLDER = "results"
WHITEBOARD_FILE = "whiteboard.html"  # Real-time summarizer output display
WHITEBOARD_TEMPLATE = "whiteboard_template.html"  # HTML template
NO_CONVERSATION_MODE = args.no_conversation_mode
MAX_SUMMARIZER_THREADS = args.max_threads

# In-memory storage
summarizers: Dict[str, Dict] = {}
summarizer_results: Dict[str, List[Dict]] = {}
context_cache: str = ""

# WebSocket connections
websocket_connections: List[WebSocket] = []

# Thread pool for concurrent summarizer processing
thread_pool = ThreadPoolExecutor(max_workers=MAX_SUMMARIZER_THREADS)

# Global refresh interval (configurable via WebSocket)
REFRESH_INTERVAL = 20  # Default refresh interval in seconds

class SummarizerConfig(BaseModel):
    summarizer_id: str
    enabled: bool
    schedule_seconds: int
    system_prompt: str
    model: str = "llama3.2:latest"
    inject_output: bool = True

class SummarizerResult(BaseModel):
    summarizer_id: str
    content: str
    timestamp: float
    success: bool

async def broadcast_to_websockets(message: dict):
    """Broadcast message to all connected WebSocket clients"""
    if not websocket_connections:
        return
    
    disconnected = []
    for websocket in websocket_connections:
        try:
            # Ensure proper JSON formatting with newline separator
            json_str = json.dumps(message, separators=(',', ':')) + '\n'
            await websocket.send_text(json_str)
        except:
            disconnected.append(websocket)
    
    # Remove disconnected clients
    for websocket in disconnected:
        websocket_connections.remove(websocket)

async def append_user_message_to_chat(chat_id: str, msg_id: str, content: str):
    """Step 1: Append user message to the chat"""
    try:
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        # First, get the existing chat to preserve history
        chat_response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            timeout=10
        )
        
        if chat_response.status_code != 200:
            print(f"❌ Failed to fetch existing chat: HTTP {chat_response.status_code}")
            return
            
        existing_chat = chat_response.json()
        existing_messages = existing_chat.get("chat", {}).get("history", {}).get("messages", {})
        existing_chat_messages = existing_chat.get("chat", {}).get("messages", [])
        
        # Add the new user message to existing history
        new_user_message = {
            "id": msg_id,
            "role": "user",
            "content": content,
            "timestamp": int(time.time() * 1000),
            "models": ["llama3.2:latest"]
        }
        
        # Preserve existing messages and add new one
        updated_messages = existing_messages.copy()
        updated_messages[msg_id] = new_user_message
        
        updated_chat_messages = existing_chat_messages.copy()
        updated_chat_messages.append(new_user_message)
        
        payload = {
            "chat": {
                "id": chat_id,
                "messages": updated_chat_messages,
                "history": {
                    "current_id": msg_id,
                    "messages": updated_messages
                }
            }
        }
        
        print(f"🔍 DEBUG: Appending user message {msg_id} to chat {chat_id}")
        
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            print(f"✅ Appended user message to chat")
        else:
            print(f"❌ Failed to append user message: HTTP {response.status_code}")
            print(f"❌ Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error appending user message: {e}")

async def create_assistant_placeholder(chat_id: str, msg_id: str, parent_id: str):
    """Step 2: Create assistant placeholder (empty content)"""
    try:
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        # First, get the existing chat to preserve history
        chat_response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            timeout=10
        )
        
        if chat_response.status_code != 200:
            print(f"❌ Failed to fetch existing chat: HTTP {chat_response.status_code}")
            return
            
        existing_chat = chat_response.json()
        existing_messages = existing_chat.get("chat", {}).get("history", {}).get("messages", {})
        existing_chat_messages = existing_chat.get("chat", {}).get("messages", [])
        
        # Add the new assistant message to existing history
        new_assistant_message = {
            "id": msg_id,
            "role": "assistant",
            "content": "",
            "parentId": parent_id,
            "modelName": "llama3.2:latest",
            "modelIdx": 0,
            "timestamp": int(time.time() * 1000)
        }
        
        # Preserve existing messages and add new one
        updated_messages = existing_messages.copy()
        updated_messages[msg_id] = new_assistant_message
        
        updated_chat_messages = existing_chat_messages.copy()
        updated_chat_messages.append(new_assistant_message)
        
        payload = {
            "chat": {
                "id": chat_id,
                "messages": updated_chat_messages,
                "history": {
                    "current_id": msg_id,
                    "messages": updated_messages
                }
            }
        }
        
        print(f"🔍 DEBUG: Creating assistant placeholder {msg_id} in chat {chat_id}")
        
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            print(f"✅ Created assistant placeholder")
        else:
            print(f"❌ Failed to create assistant placeholder: HTTP {response.status_code}")
            print(f"❌ Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error creating assistant placeholder: {e}")

async def update_assistant_message(chat_id: str, msg_id: str, content: str):
    """Update the assistant message with actual content"""
    try:
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        # First, get the existing chat to preserve history
        chat_response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            timeout=10
        )
        
        if chat_response.status_code != 200:
            print(f"❌ Failed to fetch existing chat: HTTP {chat_response.status_code}")
            return
            
        existing_chat = chat_response.json()
        existing_messages = existing_chat.get("chat", {}).get("history", {}).get("messages", {})
        existing_chat_messages = existing_chat.get("chat", {}).get("messages", [])
        
        # Update the assistant message content
        if msg_id in existing_messages:
            existing_messages[msg_id]["content"] = content
        
        # Update the messages array
        for msg in existing_chat_messages:
            if msg["id"] == msg_id:
                msg["content"] = content
                break
        
        payload = {
            "chat": {
                "id": chat_id,
                "messages": existing_chat_messages,
                "history": {
                    "current_id": msg_id,
                    "messages": existing_messages
                }
            }
        }
        
        print(f"🔍 DEBUG: Updating assistant message {msg_id} with content")
        
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            print(f"✅ Updated assistant message")
        else:
            print(f"❌ Failed to update assistant message: HTTP {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error updating assistant message: {e}")

async def notify_chat_completed(chat_id: str, msg_id: str, session_id: str):
    """Step 4: Notify OpenWebUI that chat completion is done"""
    try:
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "chat_id": chat_id,
            "id": msg_id,
            "session_id": session_id,
            "model": "llama3.2:latest"
        }
        
        print(f"🔍 DEBUG: Notifying OpenWebUI chat completed for {chat_id}")
        
        response = requests.post(
            f"{OPENWEBUI_URL}/api/chat/completed",
            headers=headers,
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            print(f"✅ Notified OpenWebUI chat completed")
        else:
            print(f"❌ Failed to notify chat completed: HTTP {response.status_code}")
            print(f"❌ Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error notifying chat completed: {e}")

async def post_summarizer_result_to_conversation(summarizer_id: str, content: str, chat_id: str):
    """Post summarizer result to the OpenWebUI conversation using the completion API"""
    try:
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Create a message that includes the summarizer result
        message_content = f"[{summarizer_id.upper()}] {content}"
        
        # Get existing conversation first
        chat_response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            timeout=10
        )
        
        if chat_response.status_code != 200:
            print(f"❌ Failed to fetch chat for posting {summarizer_id} result: HTTP {chat_response.status_code}")
            return
        
        chat_data = chat_response.json()
        existing_messages = chat_data.get("chat", {}).get("messages", [])
        
        # Add the summarizer result as a new assistant message
        new_messages = existing_messages + [{"role": "assistant", "content": message_content}]
        
        # Use the completion API to add the message
        payload = {
            "messages": new_messages,
            "model": "llama3.2:latest",
            "stream": False,
            "temperature": 0.1
        }
        
        print(f"🔍 DEBUG: Posting summarizer result to conversation: {summarizer_id}")
        
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            print(f"✅ Posted {summarizer_id} result to OpenWebUI conversation")
        else:
            print(f"❌ Failed to post {summarizer_id} result: HTTP {response.status_code}")
            print(f"❌ Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error posting {summarizer_id} result to conversation: {e}")

def load_summarizer_configs():
    """Load summarizer configurations from JSON files"""
    global summarizers
    
    if not os.path.exists(SUMMARIZERS_FOLDER):
        os.makedirs(SUMMARIZERS_FOLDER)
        return
    
    for filename in os.listdir(SUMMARIZERS_FOLDER):
        if filename.endswith('.json'):
            try:
                with open(os.path.join(SUMMARIZERS_FOLDER, filename), 'r') as f:
                    config = json.load(f)
                    summarizer_id = config['summarizer_id']
                    summarizers[summarizer_id] = config
                    print(f"✅ Loaded summarizer: {summarizer_id}")
            except Exception as e:
                print(f"❌ Error loading {filename}: {e}")

def get_latest_conversation():
    """Get latest conversation from OpenWebUI"""
    # If in no-conversation mode, always return empty
    if NO_CONVERSATION_MODE:
        print("🔇 Running in no-conversation mode - agents will be in standby")
        return []
    
    try:
        headers = {"Authorization": f"Bearer {API_KEY}"}
        response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{MAIN_CHAT_ID}",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            chat_data = response.json()
            # The messages are in chat.messages
            messages = chat_data.get("chat", {}).get("messages", [])
            print(f"🌐 Using OpenWebUI conversation: {MAIN_CHAT_ID}")
            print(f"💬 Found {len(messages)} messages")
            return messages
        else:
            print(f"❌ Failed to get conversation: {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ Error getting conversation: {e}")
        return []

def format_conversation_for_summarizer(messages: List[Dict], summarizer_id: str) -> List[Dict]:
    """Format conversation for specific agent - pack into single message"""
    # Pack all conversation into a single user message
    conversation_text = "Chat Transcript:\n"
    for msg in messages:
        if msg.get("role") in ["user", "assistant"]:
            role = msg.get("role", "")
            content = msg.get("content", "")
            conversation_text += f"{role}: {content}\n"
    
    return [{"role": "user", "content": conversation_text.strip()}]

async def call_openwebui_completion(summarizer_config: Dict, conversation: List[Dict]) -> Optional[str]:
    """Call OpenWebUI completion for agent"""
    summarizer_id = summarizer_config.get("summarizer_id", "unknown")
    print(f"🔍 DEBUG: Starting completion for agent: {summarizer_id}")
    
    try:
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Prepare messages
        messages = [{"role": "system", "content": summarizer_config["system_prompt"]}]
        messages.extend(conversation)
        
        payload = {
            "messages": messages,
            "model": summarizer_config.get("model", "llama3.2:latest"),
            "stream": True,  # Enable streaming
            "temperature": 0.7,
            "max_tokens": 500
        }
        
        print(f"🔍 DEBUG: {summarizer_id} - Model: {payload['model']}")
        print(f"🔍 DEBUG: {summarizer_id} - Messages count: {len(messages)}")
        print(f"🔍 DEBUG: {summarizer_id} - System prompt: {summarizer_config['system_prompt'][:50]}...")
        print(f"🔍 DEBUG: {summarizer_id} - Conversation messages: {len(conversation)}")
        print(f"🔍 DEBUG: {summarizer_id} - Full messages being sent:")
        for i, msg in enumerate(messages):
            print(f"🔍 DEBUG: {summarizer_id} -   Message {i}: {msg['role']} - {msg['content'][:100]}...")
        print(f"🔍 DEBUG: {summarizer_id} - Making API call to: {OPENWEBUI_URL}/api/v1/chat/completions")
        
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        print(f"🔍 DEBUG: {summarizer_id} - Response status: {response.status_code}")
        print(f"🔍 DEBUG: {summarizer_id} - Response headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            # Handle streaming response
            content = ""
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        data_str = line_str[6:]  # Remove 'data: ' prefix
                        if data_str.strip() == '[DONE]':
                            break
                        try:
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            if "content" in delta:
                                chunk = delta["content"]
                                content += chunk
                                # Broadcast streaming chunk
                                await broadcast_to_websockets({
                                    "type": "summarizer_streaming",
                                    "summarizer_id": summarizer_id,
                                    "content": content,
                                    "timestamp": time.time()
                                })
                        except json.JSONDecodeError:
                            continue
            
            print(f"🔍 DEBUG: {summarizer_id} - Final content: '{content}'")
            print(f"🔍 DEBUG: {summarizer_id} - Content length: {len(content)}")
            
            if not content:
                print(f"⚠️  WARNING: {summarizer_id} - Empty content returned!")
            else:
                print(f"✅ SUCCESS: {summarizer_id} - Got content: {content[:100]}...")
            
            return content
        else:
            print(f"❌ ERROR: {summarizer_id} - HTTP {response.status_code}")
            print(f"❌ ERROR: {summarizer_id} - Response text: {response.text}")
            return None
            
    except requests.exceptions.Timeout as e:
        print(f"❌ TIMEOUT: {summarizer_id} - Request timed out after 30 seconds: {e}")
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"❌ CONNECTION: {summarizer_id} - Connection error: {e}")
        return None
    except requests.exceptions.RequestException as e:
        print(f"❌ REQUEST: {summarizer_id} - Request error: {e}")
        return None
    except Exception as e:
        print(f"❌ UNEXPECTED: {summarizer_id} - Unexpected error: {e}")
        print(f"❌ UNEXPECTED: {summarizer_id} - Error type: {type(e).__name__}")
        import traceback
        print(f"❌ UNEXPECTED: {summarizer_id} - Traceback: {traceback.format_exc()}")
        return None

def process_summarizer_sync(summarizer_id: str, summarizer_config: Dict):
    """Synchronous version of summarizer processing for thread pool"""
    return asyncio.run(process_summarizer(summarizer_id, summarizer_config))

async def process_summarizer(summarizer_id: str, summarizer_config: Dict):
    """Process a single summarizer"""
    if not summarizer_config.get("enabled", False):
        return
    
    print(f"🔄 Processing summarizer: {summarizer_id}")
    print(f"📋 System prompt: {summarizer_config['system_prompt'][:100]}...")
    
    # Broadcast processing start with recalculating status
    await broadcast_to_websockets({
        "type": "summarizer_processing",
        "summarizer_id": summarizer_id,
        "timestamp": time.time()
    })
    
    # Get latest conversation
    conversation = get_latest_conversation()
    
    # Handle no conversation case
    if not conversation:
        print(f"⚠️  No conversation data for {summarizer_id} - generating standby message")
        
        # Create a standby message that agents can understand
        standby_message = "No active conversation available. Summarizer is in standby mode."
        
        result = {
            "summarizer_id": summarizer_id,
            "content": standby_message,
            "timestamp": time.time(),
            "success": True
        }
        
        if summarizer_id not in summarizer_results:
            summarizer_results[summarizer_id] = []
        
        summarizer_results[summarizer_id].append(result)
        
        # Keep only last 10 results per agent
        if len(summarizer_results[summarizer_id]) > 10:
            summarizer_results[summarizer_id] = summarizer_results[summarizer_id][-10:]
        
        print(f"✅ Summarizer {summarizer_id} standby message generated")
        
        # Broadcast to WebSocket clients
        await broadcast_to_websockets({
            "type": "summarizer_result",
            "summarizer_id": summarizer_id,
            "content": standby_message,
            "timestamp": result['timestamp']
        })
        return
    
    # Format conversation for agent
    formatted_conversation = format_conversation_for_summarizer(conversation, summarizer_id)
    print(f"💬 Conversation length: {len(formatted_conversation)} messages")
    
    # Call OpenWebUI completion
    result_content = await call_openwebui_completion(summarizer_config, formatted_conversation)
    
    if result_content:
        # Store result
        result = {
            "summarizer_id": summarizer_id,
            "content": result_content,
            "timestamp": time.time(),
            "success": True
        }
        
        if summarizer_id not in summarizer_results:
            summarizer_results[summarizer_id] = []
        
        summarizer_results[summarizer_id].append(result)
        
        # Keep only last 10 results per agent
        if len(summarizer_results[summarizer_id]) > 10:
            summarizer_results[summarizer_id] = summarizer_results[summarizer_id][-10:]
        
        print(f"✅ Summarizer {summarizer_id} completed:")
        print(f"   📝 Response: {result_content}")
        print(f"   📏 Length: {len(result_content)} characters")
        print(f"   ⏰ Timestamp: {datetime.fromtimestamp(result['timestamp']).strftime('%H:%M:%S')}")
        
        # Post result to OpenWebUI conversation (disabled for now - need to find correct API endpoint)
        # await post_summarizer_result_to_conversation(summarizer_id, result_content, MAIN_CHAT_ID)
        
        # Broadcast to WebSocket clients
        await broadcast_to_websockets({
            "type": "summarizer_result",
            "summarizer_id": summarizer_id,
            "content": result_content,
            "timestamp": result['timestamp']
        })
    else:
        print(f"❌ Summarizer {summarizer_id} failed")
        await broadcast_to_websockets({
            "type": "summarizer_error",
            "summarizer_id": summarizer_id,
            "error": "Completion failed"
        })

def update_context_cache():
    """Update context cache with latest results from inject_output agents"""
    global context_cache
    
    context_parts = []
    for summarizer_id, results in summarizer_results.items():
        if not results:
            continue
        
        summarizer_config = summarizers.get(summarizer_id, {})
        if not summarizer_config.get("inject_output", False):
            continue
        
        latest_result = results[-1]
        if latest_result.get("success", False):
            context_parts.append(f"[{summarizer_id}]: {latest_result['content']}")
    
    context_cache = "\n".join(context_parts)
    print(f"📝 Updated context cache: {len(context_parts)} agents")
    if context_cache:
        print(f"🎯 Context cache content: {context_cache[:100]}...")
    else:
        print("⚠️  Context cache is empty")

def update_whiteboard():
    """Update the HTML whiteboard with current agent outputs"""
    try:
        # Read the template
        if not os.path.exists(WHITEBOARD_TEMPLATE):
            print(f"❌ Whiteboard template not found: {WHITEBOARD_TEMPLATE}")
            return
        
        with open(WHITEBOARD_TEMPLATE, 'r') as f:
            html_content = f.read()
        
        # Leave agent cards area empty - JavaScript WebSocket will populate dynamically
        # This prevents duplicate cards from being created
        
        # Write the updated HTML file
        with open(WHITEBOARD_FILE, 'w') as f:
            f.write(html_content)
        
        print(f"🎨 Updated whiteboard: {WHITEBOARD_FILE}")
        
    except Exception as e:
        print(f"❌ Error updating whiteboard: {e}")

async def summarizer_processing_loop():
    """Main summarizer processing loop - runs every REFRESH_INTERVAL seconds"""
    global REFRESH_INTERVAL
    REFRESH_INTERVAL = 20  # Default refresh interval in seconds
    
    while True:
        try:
            # Load agent configs
            load_summarizer_configs()
            
            # Get latest conversation
            conversation = get_latest_conversation()
            if not conversation:
                await asyncio.sleep(REFRESH_INTERVAL)
                continue
            
            # Get enabled summarizers
            enabled_summarizers = [
                (summarizer_id, summarizer_config) 
                for summarizer_id, summarizer_config in summarizers.items()
                if summarizer_config.get("enabled", False)
            ]
            
            if enabled_summarizers:
                print(f"🚀 Processing {len(enabled_summarizers)} summarizers with {MAX_SUMMARIZER_THREADS} threads")
                
                # Submit all summarizers to thread pool
                futures = []
                for summarizer_id, summarizer_config in enabled_summarizers:
                    future = thread_pool.submit(process_summarizer_sync, summarizer_id, summarizer_config)
                    futures.append(future)
                
                # Wait for all summarizers to complete
                for future in futures:
                    try:
                        future.result(timeout=30)  # 30 second timeout per summarizer
                    except Exception as e:
                        print(f"❌ Summarizer processing error: {e}")
            
            # Update context cache
            update_context_cache()
            
            # Update whiteboard
            update_whiteboard()
            
        except Exception as e:
            print(f"❌ Error in processing loop: {e}")
        
        await asyncio.sleep(REFRESH_INTERVAL)

# Start background processing
def start_processing():
    """Start the summarizer processing loop in background"""
    def run_loop():
        asyncio.run(summarizer_processing_loop())
    
    thread = threading.Thread(target=run_loop, daemon=True)
    thread.start()
    print(f"🚀 Started summarizer processing loop with {MAX_SUMMARIZER_THREADS} threads")

# API Endpoints
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "dreamsmith-mvp",
        "agents_loaded": len(agents),
        "timestamp": time.time()
    }

@app.get("/context")
async def get_context():
    """Get context for injection into system prompts"""
    return {"context": context_cache}

@app.get("/api/context")
async def get_context_api():
    """Get context for injection into system prompts (API endpoint)"""
    return {"context": context_cache}

@app.get("/config")
async def get_config():
    """Get current server configuration"""
    return {
        "chat_id": MAIN_CHAT_ID,
        "openwebui_url": OPENWEBUI_URL,
        "max_threads": MAX_SUMMARIZER_THREADS,
        "refresh_interval": REFRESH_INTERVAL,
        "no_conversation_mode": NO_CONVERSATION_MODE
    }

@app.get("/agents")
async def list_agents():
    """List all loaded agents"""
    return {"agents": list(summarizers.keys())}

@app.get("/agents/{summarizer_id}")
async def get_agent(summarizer_id: str):
    """Get specific agent details"""
    if summarizer_id not in summarizers:
        raise HTTPException(status_code=404, detail="Summarizer not found")
    
    results = summarizer_results.get(summarizer_id, [])
    return {
        "agent": summarizers[summarizer_id],
        "results_count": len(results),
        "latest_result": results[-1] if results else None
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await websocket.accept()
    websocket_connections.append(websocket)
    print(f"🔌 WebSocket connected. Total connections: {len(websocket_connections)}")
    
    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                
                if message.get("type") == "update_settings":
                    # Handle settings update
                    chat_id = message.get("chat_id")
                    refresh_interval = message.get("refresh_interval")
                    max_threads = message.get("max_threads")
                    
                    if chat_id:
                        global MAIN_CHAT_ID
                        MAIN_CHAT_ID = chat_id
                        print(f"📝 Updated chat ID to: {chat_id}")
                    
                    if refresh_interval:
                        global REFRESH_INTERVAL
                        REFRESH_INTERVAL = refresh_interval
                        print(f"⏰ Updated refresh interval to: {refresh_interval} seconds")
                    
                    if max_threads:
                        global MAX_SUMMARIZER_THREADS
                        MAX_SUMMARIZER_THREADS = max_threads
                        print(f"🧵 Updated max threads to: {max_threads}")
                    
                    await websocket.send_text(json.dumps({
                        "type": "settings_updated",
                        "message": "Settings updated successfully"
                    }))
                
                elif message.get("type") == "trigger_refresh":
                    # Trigger immediate refresh
                    print("⚡ Manual refresh triggered")
                    await broadcast_to_websockets({
                        "type": "manual_refresh_triggered",
                        "timestamp": time.time()
                    })
                    
            except json.JSONDecodeError:
                # Keep connection alive with ping/pong
                pass
                
    except WebSocketDisconnect:
        websocket_connections.remove(websocket)
        print(f"🔌 WebSocket disconnected. Total connections: {len(websocket_connections)}")

@app.post("/agents/trigger")
async def trigger_agents():
    """Manually trigger all agents"""
    try:
        load_summarizer_configs()
        conversation = get_latest_conversation()
        
        if not conversation:
            return {"message": "No conversation data available"}
        
        # Get enabled summarizers
        enabled_summarizers = [
            (summarizer_id, summarizer_config) 
            for summarizer_id, summarizer_config in summarizers.items()
            if summarizer_config.get("enabled", False)
        ]
        
        if enabled_summarizers:
            print(f"🚀 Triggering {len(enabled_summarizers)} summarizers with {MAX_SUMMARIZER_THREADS} threads")
            
            # Submit all summarizers to thread pool
            futures = []
            for summarizer_id, summarizer_config in enabled_summarizers:
                future = thread_pool.submit(process_summarizer_sync, summarizer_id, summarizer_config)
                futures.append(future)
            
            # Wait for all summarizers to complete
            for future in futures:
                try:
                    future.result(timeout=30)  # 30 second timeout per summarizer
                except Exception as e:
                    print(f"❌ Summarizer processing error: {e}")
        
        update_context_cache()
        update_whiteboard()
        return {"message": "Summarizers triggered successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error triggering agents: {e}")

@app.get("/whiteboard")
async def serve_whiteboard():
    """Serve the whiteboard HTML file with current chat ID injected"""
    try:
        # Read the template directly and inject current chat ID
        if not os.path.exists(WHITEBOARD_TEMPLATE):
            raise HTTPException(status_code=500, detail="Whiteboard template not found")
        
        with open(WHITEBOARD_TEMPLATE, 'r') as f:
            html_content = f.read()
        
        # Inject the current chat ID into the template
        html_content = html_content.replace(
            'id="chatId" value=""',
            f'id="chatId" value="{MAIN_CHAT_ID}"'
        )
        
        from fastapi.responses import HTMLResponse
        return HTMLResponse(content=html_content, status_code=200)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error serving whiteboard: {e}")

@app.post("/chat/create")
async def create_chat(request: dict):
    """Create a new chat conversation in OpenWebUI"""
    try:
        title = request.get("title", "Dreamsmith Chat")
        user_id = request.get("user_id", "dreamsmith_user")
        
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Create new conversation in OpenWebUI
        create_response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats",
            headers=headers,
            json={"title": title},
            timeout=10
        )
        
        if create_response.status_code in [200, 201]:
            created_data = create_response.json()
            chat_id = created_data.get("id")
            
            print(f"✅ Created new conversation: {chat_id}")
            return {
                "chat_id": chat_id,
                "title": title,
                "status": "created"
            }
        else:
            print(f"❌ Failed to create conversation: {create_response.status_code}")
            raise HTTPException(status_code=500, detail="Failed to create conversation")
            
    except Exception as e:
        print(f"❌ Error creating chat: {e}")
        raise HTTPException(status_code=500, detail=f"Error creating chat: {e}")

@app.get("/chat/{chat_id}/messages")
async def get_chat_messages(chat_id: str):
    """Get chat message history"""
    try:
        # Use the same method that get_latest_conversation uses
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            chat_data = response.json()
            print(f"🔍 DEBUG: Chat data structure: {chat_data}")
            
            # Use the same structure as get_latest_conversation()
            messages = chat_data.get("chat", {}).get("messages", [])
            
            print(f"🔍 DEBUG: Found {len(messages)} messages")
            
            # Convert to our format
            formatted_messages = []
            for msg in messages:
                if isinstance(msg, dict) and msg.get("role") in ["user", "assistant"]:
                    formatted_messages.append({
                        "role": msg.get("role"),
                        "content": msg.get("content", ""),
                        "timestamp": msg.get("timestamp", time.time())
                    })
            
            print(f"🔍 DEBUG: Formatted {len(formatted_messages)} messages")
            return {"messages": formatted_messages}
        else:
            print(f"❌ Error fetching chat {chat_id}: HTTP {response.status_code}")
            print(f"❌ Response text: {response.text}")
            return {"messages": []}
        
    except Exception as e:
        print(f"❌ Error getting chat messages: {e}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")
        return {"messages": []}

async def ensure_conversation_exists(chat_id: str) -> str:
    """Ensure conversation exists in OpenWebUI, return conversation ID"""
    try:
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        # First, try to get the existing conversation
        response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            print(f"✅ Found existing conversation: {chat_id}")
            return chat_id
        elif response.status_code == 404:
            # Conversation doesn't exist, create it
            print(f"🔍 Creating new conversation: {chat_id}")
            create_response = requests.post(
                f"{OPENWEBUI_URL}/api/v1/chats",
                headers=headers,
                json={"title": f"Dreamsmith Chat {chat_id}"},
                timeout=10
            )
            
            if create_response.status_code in [200, 201]:
                created_data = create_response.json()
                new_chat_id = created_data.get("id", chat_id)
                print(f"✅ Created new conversation: {new_chat_id}")
                return new_chat_id
            else:
                print(f"❌ Failed to create conversation: {create_response.status_code}")
                return chat_id
        else:
            print(f"❌ Error checking conversation: {response.status_code}")
            return chat_id
            
    except Exception as e:
        print(f"❌ Error ensuring conversation exists: {e}")
        return chat_id

async def append_user_message_to_conversation(chat_id: str, user_id: str, message: str):
    """Append user message to OpenWebUI conversation"""
    try:
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Append the user message to the conversation
        message_payload = {
            "role": "user",
            "content": message,
            "user": user_id,
            "timestamp": datetime.now().isoformat()
        }
        
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}/messages",
            headers=headers,
            json=message_payload,
            timeout=10
        )
        
        if response.status_code in [200, 201]:
            print(f"✅ Appended user message to conversation {chat_id}")
        else:
            print(f"❌ Failed to append user message: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ Error appending user message: {e}")

async def verify_assistant_message_persisted(chat_id: str) -> bool:
    """Verify that the assistant message was properly persisted in OpenWebUI"""
    try:
        headers = {"Authorization": f"Bearer {API_KEY}"}
        
        # Wait a moment for OpenWebUI to process
        await asyncio.sleep(1)
        
        response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            chat_data = response.json()
            messages = chat_data.get("chat", {}).get("messages", [])
            
            # Check if the last message is from assistant
            if messages and messages[-1].get("role") == "assistant":
                print(f"✅ Verified assistant message persisted in conversation {chat_id}")
                return True
            else:
                print(f"⚠️ Assistant message not found in conversation {chat_id}")
                return False
        else:
            print(f"❌ Failed to verify message persistence: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error verifying message persistence: {e}")
        return False

@app.post("/chat/{chat_id}/send")
async def send_chat_message(chat_id: str, request: dict):
    """Send a message to the chat using proper OpenWebUI conversation management"""
    try:
        print(f"🔍 DEBUG: Received request for chat {chat_id}")
        print(f"🔍 DEBUG: Request data: {request}")
        
        message = request.get("message", "")
        user_id = request.get("user_id", "dreamsmith_user")
        
        if not message:
            raise HTTPException(status_code=400, detail="Message is required")
        
        # Step 1: Ensure conversation exists
        conversation_id = await ensure_conversation_exists(chat_id)
        
        # Step 2: Append user message to OpenWebUI conversation
        await append_user_message_to_conversation(conversation_id, user_id, message)
        
        # Step 3: Get existing conversation messages for context
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        chat_response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{conversation_id}",
            headers=headers,
            timeout=10
        )
        
        if chat_response.status_code != 200:
            raise HTTPException(status_code=500, detail="Could not fetch chat history")
        
        chat_data = chat_response.json()
        existing_messages = chat_data.get("chat", {}).get("messages", [])
        
        # Step 4: Call OpenWebUI completion API with conversation_id
        completion_payload = {
            "model": "llama3.2:latest",
            "conversation_id": conversation_id,  # This is the key addition!
            "messages": existing_messages,  # Include full conversation history
            "stream": True,
            "temperature": 0.7
        }
        
        print(f"🔍 DEBUG: Sending completion request with conversation_id: {conversation_id}")
        print(f"🔍 DEBUG: Messages count: {len(existing_messages)}")
        
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chat/completions",
            headers=headers,
            json=completion_payload,
            timeout=30,
            stream=True
        )
        
        print(f"🔍 DEBUG: Completion response status: {response.status_code}")
        
        if response.status_code == 200:
            # Step 5: Stream the response while OpenWebUI persists the assistant message
            content = ""
            finished = False
            
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        data_str = line_str[6:]  # Remove 'data: ' prefix
                        if data_str.strip() == '[DONE]':
                            finished = True
                            break
                        try:
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            
                            # Check for finish reason
                            if "finish_reason" in data.get("choices", [{}])[0]:
                                finished = True
                            
                            if "content" in delta:
                                chunk = delta["content"]
                                content += chunk
                                
                                # Stream each chunk to WebSocket clients
                                await broadcast_to_websockets({
                                    "type": "chat_streaming",
                                    "content": content,
                                    "timestamp": time.time(),
                                    "conversation_id": conversation_id
                                })
                        except json.JSONDecodeError:
                            continue
            
            print(f"🔍 DEBUG: Final streaming content: {content}")
            
            # Step 6: Verify assistant message was persisted
            await verify_assistant_message_persisted(conversation_id)
            
        else:
            print(f"❌ OpenWebUI completion error: {response.status_code} - {response.text}")
            content = "Sorry, I couldn't process your message."
            
            # Send error message to WebSocket clients
            await broadcast_to_websockets({
                "type": "chat_streaming",
                "content": content,
                "timestamp": time.time(),
                "conversation_id": conversation_id
            })
        
        return {
            "response": content,
            "conversation_id": conversation_id,
            "message_persisted": True
        }
            
    except Exception as e:
        print(f"❌ Error sending message: {e}")
        raise HTTPException(status_code=500, detail=f"Error sending message: {e}")

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await websocket.accept()
    websocket_connections.append(websocket)
    
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        websocket_connections.remove(websocket)

@app.on_event("startup")
async def startup_event():
    """Startup event - load configs and start processing"""
    print("🎬 Starting Dreamsmith MVP...")
    print(f"📡 OpenWebUI URL: {OPENWEBUI_URL}")
    print(f"💬 Chat ID: {MAIN_CHAT_ID}")
    print(f"📁 Summarizers folder: {SUMMARIZERS_FOLDER}")
    print(f"🧵 Max threads: {MAX_SUMMARIZER_THREADS}")
    if NO_CONVERSATION_MODE:
        print("🔇 Running in no-conversation mode")
    load_summarizer_configs()
    start_processing()
    print("✅ Dreamsmith MVP started!")

if __name__ == "__main__":
    import uvicorn
    print("🎬 Starting Dreamsmith MVP Server...")
    print(f"🌐 Server will run on port {args.port}")
    uvicorn.run(app, host="0.0.0.0", port=args.port)

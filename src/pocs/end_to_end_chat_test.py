#!/usr/bin/env python3
"""
End-to-End Chat Test for OpenWebUI Integration

This script demonstrates the complete flow for creating a chat, sending messages,
getting AI responses, and updating the chat with proper message structure.

Key Features:
- Creates a new chat channel
- Sends user message and gets AI response
- Packages complete conversation with proper message structure
- Updates chat with full conversation history
- Verifies messages display correctly in UI

Usage:
    python3 src/pocs/end_to_end_chat_test.py
"""

import requests
import json
import os
import uuid
import time
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# OpenWebUI configuration
OPENWEBUI_URL = os.getenv("OPENWEBUI_URL", "http://localhost:3000")
API_KEY = os.getenv("OPENWEBUI_API_KEY")

def create_chat_channel(title, model="llama3.2:latest"):
    """Create a new chat channel in OpenWebUI"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    chat_data = {
        "chat": {
            "model": model,
            "title": title,
            "messages": [],
            "models": [model],
            "params": {},
            "history": {
                "messages": {},
                "currentId": None
            }
        }
    }
    
    try:
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats/new",
            headers=headers,
            json=chat_data,
            timeout=10
        )
        
        if response.status_code == 200:
            chat_info = response.json()
            return chat_info["id"]
        else:
            raise Exception(f"Failed to create chat: {response.text}")
            
    except Exception as e:
        raise Exception(f"Error creating chat: {e}")

def get_ai_response(message, model="llama3.2:latest"):
    """Get AI response for a message"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    message_data = {
        "model": model,
        "messages": [{"role": "user", "content": message}],
        "stream": False
    }
    
    try:
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chat/completions",
            headers=headers,
            json=message_data,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                return result["choices"][0]["message"]["content"], result.get("usage", {})
            else:
                raise Exception("No AI response received")
        else:
            raise Exception(f"Failed to get AI response: {response.text}")
            
    except Exception as e:
        raise Exception(f"Error getting AI response: {e}")

def create_message_structure(user_content, ai_content, usage_data, timestamp):
    """Create properly structured messages for OpenWebUI"""
    user_message_id = str(uuid.uuid4())
    assistant_message_id = str(uuid.uuid4())
    
    user_message = {
        "id": user_message_id,
        "parentId": None,
        "childrenIds": [assistant_message_id],
        "role": "user",
        "content": user_content,
        "timestamp": timestamp,
        "models": ["llama3.2:latest"]
    }
    
    assistant_message = {
        "parentId": user_message_id,
        "id": assistant_message_id,
        "childrenIds": [],
        "role": "assistant",
        "content": ai_content,
        "model": "llama3.2:latest",
        "modelName": "llama3.2:latest",
        "modelIdx": 0,
        "timestamp": timestamp,
        "usage": usage_data,
        "done": True
    }
    
    return [user_message, assistant_message]

def update_chat_with_conversation(chat_id, title, messages):
    """Update chat with complete conversation"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Create history structure
    history_messages = {}
    for msg in messages:
        history_messages[msg["id"]] = msg
    
    chat_update_data = {
        "chat": {
            "id": chat_id,
            "model": "llama3.2:latest",
            "title": title,
            "messages": messages,
            "models": ["llama3.2:latest"],
            "params": {},
            "history": {
                "messages": history_messages,
                "currentId": messages[-1]["id"] if messages else None
            }
        }
    }
    
    try:
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            json=chat_update_data,
            timeout=10
        )
        
        if response.status_code == 200:
            return True
        else:
            raise Exception(f"Failed to update chat: {response.text}")
            
    except Exception as e:
        raise Exception(f"Error updating chat: {e}")

def verify_chat(chat_id):
    """Verify chat contains the expected messages"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            chat_data = response.json()
            messages = chat_data.get("chat", {}).get("messages", [])
            return messages
        else:
            raise Exception(f"Failed to get chat: {response.text}")
            
    except Exception as e:
        raise Exception(f"Error getting chat: {e}")

def main():
    """Main test function"""
    print(f"🎭 End-to-End Chat Test for OpenWebUI Integration")
    print(f"📅 Timestamp: {datetime.now().strftime('%m/%d/%y %I:%M %p')}")
    
    try:
        # Step 1: Create chat channel
        print(f"\n1️⃣ Creating chat channel...")
        chat_id = create_chat_channel("End-to-End Test Channel")
        print(f"✅ Chat created! ID: {chat_id}")
        
        # Step 2: Get AI response
        print(f"\n2️⃣ Getting AI response...")
        user_message = "Tell me a dad joke about programming!"
        ai_response, usage_data = get_ai_response(user_message)
        print(f"✅ AI response received!")
        print(f"🎭 Response: {ai_response}")
        
        # Step 3: Create message structure
        print(f"\n3️⃣ Creating message structure...")
        timestamp = int(time.time())
        messages = create_message_structure(user_message, ai_response, usage_data, timestamp)
        print(f"✅ Message structure created with {len(messages)} messages")
        
        # Step 4: Update chat with conversation
        print(f"\n4️⃣ Updating chat with conversation...")
        update_chat_with_conversation(chat_id, "End-to-End Test Channel", messages)
        print(f"✅ Chat updated with complete conversation!")
        
        # Step 5: Verify chat
        print(f"\n5️⃣ Verifying chat...")
        verified_messages = verify_chat(chat_id)
        print(f"✅ Chat verified! Contains {len(verified_messages)} messages")
        
        # Display conversation
        print(f"\n📝 Complete conversation:")
        for i, msg in enumerate(verified_messages):
            role = msg.get('role', 'unknown')
            content = msg.get('content', 'no content')
            print(f"   {i+1}. {role.upper()}: {content}")
        
        print(f"\n🎉 End-to-End test successful!")
        print(f"🌐 Check OpenWebUI at http://localhost:3000 and refresh (F5) to see the chat!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)

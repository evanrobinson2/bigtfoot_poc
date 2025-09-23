#!/usr/bin/env python3
"""
End-to-End Agent POC
Demonstrates the complete flow: main chat -> agent analysis -> agent chatroom
"""

import os
import json
import time
import uuid
import requests
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv('../../.env')

OPENWEBUI_URL = os.getenv("OPENWEBUI_URL", "http://localhost:3000")
API_KEY = os.getenv("OPENWEBUI_API_KEY")

def log(message: str, level: str = "INFO"):
    """Log a message with timestamp"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {level}: {message}")

def create_main_chat():
    """Create the main user chat"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    chat_data = {
        "chat": {
            "model": "llama3.2:latest",
            "title": "Multi-Scribe Main Chat",
            "messages": [],
            "models": ["llama3.2:latest"],
            "params": {
                "system": "You are a helpful AI assistant for story creation."
            },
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
            result = response.json()
            chat_id = result.get("id")
            log(f"✅ Main chat created: {chat_id}")
            return chat_id
        else:
            raise Exception(f"Failed to create main chat: {response.text}")

    except Exception as e:
        raise Exception(f"Error creating main chat: {e}")

def create_agent_chatroom(agent_name: str, system_prompt: str):
    """Create a new OpenWebUI chatroom for an agent"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    chat_data = {
        "chat": {
            "model": "llama3.2:latest",
            "title": f"Agent: {agent_name}",
            "messages": [],
            "models": ["llama3.2:latest"],
            "params": {
                "system": system_prompt
            },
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
            result = response.json()
            chatroom_id = result.get("id")
            log(f"✅ Agent chatroom created: {chatroom_id}")
            return chatroom_id
        else:
            raise Exception(f"Failed to create agent chatroom: {response.text}")

    except Exception as e:
        raise Exception(f"Error creating agent chatroom: {e}")

def simulate_conversation(main_chat_id: str):
    """Simulate a conversation in the main chat"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    # User message
    user_message = "I want to write a story about a detective who discovers that the victim was actually the killer's twin brother."
    
    # Get current chat data
    chat_response = requests.get(
        f"{OPENWEBUI_URL}/api/v1/chats/{main_chat_id}",
        headers=headers,
        timeout=10
    )
    
    if chat_response.status_code != 200:
        raise Exception(f"Failed to get main chat data: {chat_response.text}")
    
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
    
    # Create AI response
    ai_msg_id = str(uuid.uuid4())
    ai_timestamp = int(time.time() * 1000) + 1
    
    ai_response = "That's a fascinating plot twist! A detective discovering the victim was actually the killer's twin brother opens up many possibilities for psychological depth and narrative complexity. This could explore themes of identity, family secrets, and the nature of truth itself."
    
    ai_msg = {
        "id": ai_msg_id,
        "parentId": user_msg_id,
        "childrenIds": [],
        "role": "assistant",
        "content": ai_response,
        "model": "llama3.2:latest",
        "modelName": "llama3.2:latest",
        "modelIdx": 0,
        "timestamp": ai_timestamp,
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        "done": True
    }
    
    # Update user message to have AI message as child
    user_msg["childrenIds"] = [ai_msg_id]
    
    # Add to messages array
    updated_messages = current_messages + [user_msg, ai_msg]
    
    # Create history structure
    history_messages = {}
    for msg in updated_messages:
        history_messages[msg["id"]] = msg
    
    # Update chat
    chat_update_data = {
        "chat": {
            "id": main_chat_id,
            "model": "llama3.2:latest",
            "title": "Multi-Scribe Main Chat",
            "messages": updated_messages,
            "models": ["llama3.2:latest"],
            "params": {
                "system": "You are a helpful AI assistant for story creation."
            },
            "history": {
                "messages": history_messages,
                "currentId": ai_msg_id
            }
        }
    }
    
    update_response = requests.post(
        f"{OPENWEBUI_URL}/api/v1/chats/{main_chat_id}",
        headers=headers,
        json=chat_update_data,
        timeout=10
    )
    
    if update_response.status_code == 200:
        log(f"✅ Conversation simulated in main chat")
        return [user_msg, ai_msg]
    else:
        raise Exception(f"Failed to update main chat: {update_response.text}")

def call_agent_with_conversation(agent_name: str, system_prompt: str, messages: list):
    """Call an agent with the conversation and get response"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Pack the conversation as a transcript
    conversation_transcript = []
    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if content:
            conversation_transcript.append(f"{role.upper()}: {content}")
    
    transcript_text = "\n".join(conversation_transcript)
    user_prompt_for_agent = f"Here is a conversation transcript to analyze:\n\n{transcript_text}"
    
    agent_messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt_for_agent}
    ]
    
    payload = {
        "model": "llama3.2:latest",
        "messages": agent_messages,
        "stream": False
    }
    
    try:
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                choice = result["choices"][0]
                if "message" in choice:
                    agent_response = choice["message"].get("content", "")
                    log(f"✅ Agent '{agent_name}' responded successfully")
                    log(f"   Response: {agent_response[:100]}{'...' if len(agent_response) > 100 else ''}")
                    return agent_response
                else:
                    raise Exception("No message in choice")
            else:
                raise Exception("No choices in AI response")
        else:
            raise Exception(f"Failed to get AI response: {response.text}")
            
    except Exception as e:
        raise Exception(f"Error calling agent: {e}")

def post_to_agent_chatroom(chatroom_id: str, user_message: str, agent_response: str, agent_name: str):
    """Post agent response to its chatroom"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        # Get current chat data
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
        
        # Update chat
        chat_update_data = {
            "chat": {
                "id": chatroom_id,
                "model": "llama3.2:latest",
                "title": f"Agent: {agent_name}",
                "messages": updated_messages,
                "models": ["llama3.2:latest"],
                "params": {
                    "system": f"You are {agent_name}."
                },
                "history": {
                    "messages": history_messages,
                    "currentId": agent_msg_id
                }
            }
        }
        
        update_response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats/{chatroom_id}",
            headers=headers,
            json=chat_update_data,
            timeout=10
        )
        
        if update_response.status_code == 200:
            log(f"✅ Posted response to agent chatroom: {chatroom_id}")
            return True
        else:
            raise Exception(f"Failed to post to chatroom: {update_response.text}")
                
    except Exception as e:
        log(f"❌ Error posting to chatroom: {e}", "ERROR")
        return False

def main():
    """Main POC function"""
    log("🎭 Starting End-to-End Agent POC...")
    
    try:
        # Step 1: Create main chat
        log("\n1️⃣ Creating main chat...")
        main_chat_id = create_main_chat()
        
        # Step 2: Create agent chatroom
        log("\n2️⃣ Creating agent chatroom...")
        agent_name = "Character Analyst"
        system_prompt = "You are a Character Analyst agent. Analyze conversations for character development opportunities, personality traits, and character arcs. Provide insights that help build compelling characters."
        agent_chatroom_id = create_agent_chatroom(agent_name, system_prompt)
        
        # Step 3: Simulate conversation
        log("\n3️⃣ Simulating conversation in main chat...")
        messages = simulate_conversation(main_chat_id)
        
        # Step 4: Call agent with conversation
        log("\n4️⃣ Calling agent with conversation...")
        agent_response = call_agent_with_conversation(agent_name, system_prompt, messages)
        
        # Step 5: Post to agent chatroom
        log("\n5️⃣ Posting to agent chatroom...")
        user_prompt_for_agent = f"Here is a conversation transcript to analyze:\n\nUSER: I want to write a story about a detective who discovers that the victim was actually the killer's twin brother.\nASSISTANT: That's a fascinating plot twist! A detective discovering the victim was actually the killer's twin brother opens up many possibilities for psychological depth and narrative complexity. This could explore themes of identity, family secrets, and the nature of truth itself."
        post_to_agent_chatroom(agent_chatroom_id, user_prompt_for_agent, agent_response, agent_name)
        
        # Step 6: Verify results
        log("\n6️⃣ Verifying results...")
        log(f"✅ Main chat ID: {main_chat_id}")
        log(f"✅ Agent chatroom ID: {agent_chatroom_id}")
        log(f"✅ Agent response length: {len(agent_response)}")
        
        log("\n🎉 POC completed successfully!")
        log(f"🌐 Check main chat: {OPENWEBUI_URL}")
        log(f"🌐 Check agent chatroom: {OPENWEBUI_URL}")
        
    except Exception as e:
        log(f"❌ POC failed: {e}", "ERROR")

if __name__ == "__main__":
    main()


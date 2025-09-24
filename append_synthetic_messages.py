#!/usr/bin/env python3
"""
Script to append synthetic messages to an OpenWebUI chat
"""

import requests
import json
import uuid
import time

# Configuration
OPENWEBUI_URL = "http://localhost:3000"
API_KEY = "sk-edc2a095193b4b35838d6cead56fb649"
CHAT_ID = "2a5d679f-0642-41c1-b8be-a8334eefd13e"

def append_synthetic_messages(chat_id, user_message, assistant_message):
    """Append synthetic user and assistant messages to a chat"""
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Step 1: Get current chat
    print(f"🔍 Fetching current chat: {chat_id}")
    response = requests.get(f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}", headers=headers)
    
    if response.status_code != 200:
        print(f"❌ Failed to fetch chat: {response.status_code}")
        return False
    
    chat_data = response.json()
    print(f"✅ Fetched chat with {len(chat_data['chat']['messages'])} messages")
    
    # Step 2: Generate new message IDs
    user_msg_id = str(uuid.uuid4())
    assistant_msg_id = str(uuid.uuid4())
    current_timestamp = int(time.time())
    
    # Step 3: Get the last message to set proper parent relationships
    last_message = chat_data['chat']['messages'][-1] if chat_data['chat']['messages'] else None
    last_msg_id = last_message['id'] if last_message else None
    
    # Step 4: Create new user message
    new_user_message = {
        "id": user_msg_id,
        "parentId": last_msg_id,
        "childrenIds": [assistant_msg_id],
        "role": "user",
        "content": user_message,
        "timestamp": current_timestamp,
        "models": ["context-p"]
    }
    
    # Step 5: Create new assistant message
    new_assistant_message = {
        "id": assistant_msg_id,
        "parentId": user_msg_id,
        "childrenIds": [],
        "role": "assistant",
        "content": assistant_message,
        "model": "context-p",
        "modelName": "Realtime Context Enhancer",
        "modelIdx": 0,
        "timestamp": current_timestamp + 1,
        "lastSentence": assistant_message,
        "usage": {
            "response_token/s": 0,
            "prompt_token/s": 0,
            "total_duration": 0,
            "load_duration": 0,
            "prompt_eval_count": 0,
            "prompt_tokens": 0,
            "prompt_eval_duration": 0,
            "eval_count": 0,
            "completion_tokens": 0,
            "eval_duration": 0,
            "approximate_total": "0h0m0s",
            "total_tokens": 0,
            "completion_tokens_details": {
                "reasoning_tokens": 0,
                "accepted_prediction_tokens": 0,
                "rejected_prediction_tokens": 0
            }
        },
        "done": True
    }
    
    # Step 6: Update the chat structure
    # Update messages array
    chat_data['chat']['messages'].extend([new_user_message, new_assistant_message])
    
    # Update history messages
    chat_data['chat']['history']['messages'][user_msg_id] = new_user_message
    chat_data['chat']['history']['messages'][assistant_msg_id] = new_assistant_message
    
    # Update current ID to point to the last message
    chat_data['chat']['history']['current_id'] = assistant_msg_id
    
    # Update parent's childrenIds if there was a previous message
    if last_message:
        if 'childrenIds' not in last_message:
            last_message['childrenIds'] = []
        last_message['childrenIds'].append(user_msg_id)
        # Update in history too
        chat_data['chat']['history']['messages'][last_msg_id]['childrenIds'].append(user_msg_id)
    
    # Step 7: POST updated chat back
    print(f"📤 Posting updated chat with {len(chat_data['chat']['messages'])} messages")
    response = requests.post(f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}", headers=headers, json=chat_data)
    
    if response.status_code == 200:
        print(f"✅ Successfully appended synthetic messages!")
        print(f"   User: '{user_message}'")
        print(f"   Assistant: '{assistant_message}'")
        return True
    else:
        print(f"❌ Failed to update chat: {response.status_code}")
        print(f"Response: {response.text}")
        return False

if __name__ == "__main__":
    # Append the synthetic exchange
    success = append_synthetic_messages(
        CHAT_ID,
        "That's cool!",
        "I know right?"
    )
    
    if success:
        print(f"\n🎉 Synthetic messages added successfully!")
    else:
        print(f"\n💥 Failed to add synthetic messages")

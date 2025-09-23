#!/usr/bin/env python3
"""
Simple Polling Test
Tests basic polling functionality to detect new messages in OpenWebUI
"""

import os
import time
import requests
import argparse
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

def create_test_chat():
    """Create a test chat for polling"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    chat_data = {
        "chat": {
            "model": "llama3.2:latest",
            "title": "Polling Test Chat",
            "messages": []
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
            log(f"✅ Test chat created: {chat_id}")
            return chat_id
        else:
            raise Exception(f"Failed to create test chat: {response.text}")

    except Exception as e:
        raise Exception(f"Error creating test chat: {e}")

def get_chat_details(chat_id: str):
    """Get details of a specific chat, including messages"""
    headers = {"Authorization": f"Bearer {API_KEY}"}
    try:
        response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            return response.json()
        else:
            log(f"❌ Failed to get chat details for {chat_id}: {response.text}", "ERROR")
            return None
    except Exception as e:
        log(f"❌ Error getting chat: {e}", "ERROR")
        return None

def simple_polling_test(chat_id=None):
    """Test basic polling functionality"""

    if not API_KEY:
        print("❌ No API key found")
        return

    print("🔍 Simple Polling Test")
    print(f"🌐 URL: {OPENWEBUI_URL}")
    print("=" * 50)

    # Step 1: Use provided chat or create new one
    if chat_id:
        print(f"\n1️⃣ Using existing chat: {chat_id}")
        # Verify the chat exists
        test_chat = get_chat_details(chat_id)
        if not test_chat:
            print(f"❌ Chat {chat_id} not found or inaccessible")
            return
        print(f"✅ Chat verified and accessible")
    else:
        print("\n1️⃣ Creating test chat...")
        chat_id = create_test_chat()
        if not chat_id:
            print("❌ Failed to create test chat")
            return
        print(f"✅ Test chat created: {chat_id}")

    # Step 2: Get initial state
    print("\n2️⃣ Getting initial chat details...")
    initial_chat = get_chat_details(chat_id)
    if not initial_chat:
        print("❌ Failed to get initial chat details")
        return

    initial_message_count = len(initial_chat.get("chat", {}).get("messages", []))
    print(f"✅ Initial message count: {initial_message_count}")

    # Step 3: Polling loop
    print(f"\n3️⃣ Starting polling loop (every 3 seconds)...")
    print("   Send a message in OpenWebUI to test detection!")
    print("   Press Ctrl+C to stop")
    print(f"   Chat URL: {OPENWEBUI_URL}")

    last_count = initial_message_count
    iteration = 0

    try:
        while True:
            time.sleep(3)
            iteration += 1

            current_chat = get_chat_details(chat_id)
            if current_chat:
                current_messages = current_chat.get("chat", {}).get("messages", [])
                current_count = len(current_messages)

                if current_count > last_count:
                    print(f"\n🎉 NEW MESSAGE DETECTED! (Poll #{iteration})")
                    print(f"   Count: {last_count} → {current_count}")

                    # Show new messages
                    new_messages = current_messages[last_count:]
                    for i, msg in enumerate(new_messages, 1):
                        content_preview = msg.get('content', '')[:50] + '...' if len(msg.get('content', '')) > 50 else msg.get('content', '')
                        role = msg.get('role', 'unknown')
                        print(f"   {i}. [{role}] {content_preview}")

                    last_count = current_count
                else:
                    print(f"   Poll #{iteration}: No new messages (count: {current_count})", end='\r')
            else:
                print(f"   Poll #{iteration}: ❌ Failed to get chat details", end='\r')

    except KeyboardInterrupt:
        print(f"\n\n🛑 Polling stopped")
        print(f"📊 Total polls: {iteration}")
        print(f"✅ Test chat ID: {chat_id}")
        print(f"🌐 Check it in OpenWebUI: {OPENWEBUI_URL}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Simple Polling Test')
    parser.add_argument('--channel', help='Chat ID to monitor (creates new if not provided)')
    args = parser.parse_args()
    
    simple_polling_test(args.channel)


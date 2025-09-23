#!/usr/bin/env python3
"""
Chat Deletion POC
Tests creating and deleting chats in OpenWebUI
"""

import os
import json
import requests
import time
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

def create_test_chat(title: str = "Deletion Test Chat"):
    """Create a test chat"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    chat_data = {
        "chat": {
            "model": "llama3.2:latest",
            "title": title,
            "messages": [],
            "models": ["llama3.2:latest"],
            "params": {
                "system": "You are a test chat for deletion testing."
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
            log(f"✅ Created test chat '{title}': {chat_id}")
            return result
        else:
            log(f"❌ Failed to create chat: {response.text}", "ERROR")
            return None
    except Exception as e:
        log(f"❌ Error creating chat: {e}", "ERROR")
        return None

def get_chat_details(chat_id: str):
    """Get details of a specific chat"""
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
            log(f"❌ Failed to get chat details: {response.status_code}", "ERROR")
            return None
    except Exception as e:
        log(f"❌ Error getting chat: {e}", "ERROR")
        return None

def delete_chat(chat_id: str):
    """Delete a chat"""
    headers = {"Authorization": f"Bearer {API_KEY}"}
    try:
        response = requests.delete(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            log(f"✅ Successfully deleted chat: {chat_id}")
            return True
        else:
            log(f"❌ Failed to delete chat: {response.status_code}", "ERROR")
            log(f"   Response: {response.text}", "ERROR")
            return False
    except Exception as e:
        log(f"❌ Error deleting chat: {e}", "ERROR")
        return False

def list_all_chats():
    """List all chats to see what's available"""
    headers = {"Authorization": f"Bearer {API_KEY}"}
    try:
        response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats",
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            chats = response.json()
            log(f"📋 Found {len(chats)} total chats")
            return chats
        else:
            log(f"❌ Failed to list chats: {response.status_code}", "ERROR")
            return []
    except Exception as e:
        log(f"❌ Error listing chats: {e}", "ERROR")
        return []

def test_chat_lifecycle():
    """Test complete chat lifecycle: create -> verify -> delete -> verify"""
    log("🔄 Testing chat lifecycle...")
    
    # Step 1: Create chat
    log("\n1️⃣ Creating test chat...")
    chat = create_test_chat("Lifecycle Test Chat")
    if not chat:
        log("❌ Cannot proceed without creating chat", "ERROR")
        return False
    
    chat_id = chat["id"]
    log(f"   Chat ID: {chat_id}")
    
    # Step 2: Verify chat exists
    log("\n2️⃣ Verifying chat exists...")
    chat_details = get_chat_details(chat_id)
    if chat_details:
        log(f"✅ Chat verified: {chat_details.get('title', 'Unknown')}")
    else:
        log("❌ Chat verification failed", "ERROR")
        return False
    
    # Step 3: Wait a moment
    log("\n3️⃣ Waiting 2 seconds...")
    time.sleep(2)
    
    # Step 4: Delete chat
    log("\n4️⃣ Deleting chat...")
    if delete_chat(chat_id):
        log("✅ Chat deletion successful")
    else:
        log("❌ Chat deletion failed", "ERROR")
        return False
    
    # Step 5: Verify deletion
    log("\n5️⃣ Verifying chat is deleted...")
    deleted_details = get_chat_details(chat_id)
    if deleted_details is None:
        log("✅ Chat successfully deleted (no longer accessible)")
        return True
    else:
        log("❌ Chat still exists after deletion", "ERROR")
        return False

def main():
    """Main POC function"""
    log("🗑️ Starting Chat Deletion POC...")
    
    try:
        # Test 1: List existing chats
        log("\n1️⃣ Listing existing chats...")
        existing_chats = list_all_chats()
        if existing_chats:
            log(f"📋 Found {len(existing_chats)} existing chats")
            for i, chat in enumerate(existing_chats[:5], 1):  # Show first 5
                log(f"   {i}. {chat.get('title', 'Unknown')} (ID: {chat.get('id', 'Unknown')})")
        
        # Test 2: Test chat lifecycle
        log("\n2️⃣ Testing chat lifecycle...")
        if test_chat_lifecycle():
            log("✅ Chat lifecycle test passed")
        else:
            log("❌ Chat lifecycle test failed", "ERROR")
        
        # Test 3: Try different deletion methods
        log("\n3️⃣ Testing different deletion approaches...")
        
        # Create another test chat
        test_chat = create_test_chat("Deletion Method Test")
        if test_chat:
            chat_id = test_chat["id"]
            
            # Try different HTTP methods
            methods_to_try = ["DELETE", "POST", "PUT"]
            for method in methods_to_try:
                log(f"\n   Trying {method} method...")
                headers = {"Authorization": f"Bearer {API_KEY}"}
                try:
                    if method == "DELETE":
                        response = requests.delete(f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}", headers=headers, timeout=10)
                    elif method == "POST":
                        response = requests.post(f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}/delete", headers=headers, timeout=10)
                    elif method == "PUT":
                        response = requests.put(f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}", headers=headers, json={"deleted": True}, timeout=10)
                    
                    log(f"   {method} response: {response.status_code}")
                    if response.status_code == 200:
                        log(f"   ✅ {method} method worked!")
                        break
                    else:
                        log(f"   ❌ {method} method failed: {response.text[:100]}")
                        
                except Exception as e:
                    log(f"   ❌ {method} method error: {e}")
        
        # Test 4: Final status
        log("\n4️⃣ Final chat count...")
        final_chats = list_all_chats()
        log(f"📋 Final chat count: {len(final_chats)}")
        
        log("\n🎉 Chat Deletion POC completed!")
        log(f"🌐 Check OpenWebUI: {OPENWEBUI_URL}")
        
    except Exception as e:
        log(f"❌ POC failed: {e}", "ERROR")

if __name__ == "__main__":
    main()


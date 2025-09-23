#!/usr/bin/env python3
"""
Folder Management POC
Demonstrates creating folders and moving chats between them
"""

import os
import json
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

def list_folders():
    """List all folders"""
    headers = {"Authorization": f"Bearer {API_KEY}"}
    try:
        response = requests.get(f"{OPENWEBUI_URL}/api/v1/folders/", headers=headers, timeout=10)
        if response.status_code == 200:
            folders = response.json()
            log(f"📁 Found {len(folders)} folders:")
            for folder in folders:
                chat_count = len(folder.get('items', {}).get('chats', [])) if folder.get('items') else 0
                log(f"   - {folder['name']} (ID: {folder['id']}) - {chat_count} chats")
            return folders
        else:
            log(f"❌ Failed to list folders: {response.text}", "ERROR")
            return []
    except Exception as e:
        log(f"❌ Error listing folders: {e}", "ERROR")
        return []

def create_folder(name: str, description: str = ""):
    """Create a new folder"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    folder_data = {
        "name": name,
        "data": {
            "system_prompt": "",
            "files": []
        }
    }
    
    try:
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/folders/",
            headers=headers,
            json=folder_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            log(f"✅ Created folder '{name}': {result['id']}")
            return result
        else:
            log(f"❌ Failed to create folder: {response.text}", "ERROR")
            return None
    except Exception as e:
        log(f"❌ Error creating folder: {e}", "ERROR")
        return None

def create_chat_in_folder(title: str, folder_id: str = None):
    """Create a chat in a specific folder"""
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
                "system": "You are a helpful AI assistant."
            },
            "history": {
                "messages": {},
                "currentId": None
            }
        }
    }
    
    # Add folder_id if provided
    if folder_id:
        chat_data["folder_id"] = folder_id
    
    try:
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats/new",
            headers=headers,
            json=chat_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            log(f"✅ Created chat '{title}' in folder: {result.get('folder_id', 'None')}")
            return result
        else:
            log(f"❌ Failed to create chat: {response.text}", "ERROR")
            return None
    except Exception as e:
        log(f"❌ Error creating chat: {e}", "ERROR")
        return None

def move_chat_to_folder(chat_id: str, folder_id: str):
    """Move a chat to a different folder"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    # First get the current chat data
    try:
        get_response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers={"Authorization": f"Bearer {API_KEY}"},
            timeout=10
        )
        
        if get_response.status_code != 200:
            log(f"❌ Failed to get chat data: {get_response.text}", "ERROR")
            return False
        
        chat_data = get_response.json()
        
        # Update the chat with new folder_id
        update_data = {
            "chat": chat_data.get("chat", {}),
            "folder_id": folder_id
        }
        
        response = requests.post(
            f"{OPENWEBUI_URL}/api/v1/chats/{chat_id}",
            headers=headers,
            json=update_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            log(f"✅ Moved chat to folder: {result.get('folder_id', 'None')}")
            return True
        else:
            log(f"❌ Failed to move chat: {response.text}", "ERROR")
            return False
            
    except Exception as e:
        log(f"❌ Error moving chat: {e}", "ERROR")
        return False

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
            log(f"❌ Failed to get chat details: {response.text}", "ERROR")
            return None
    except Exception as e:
        log(f"❌ Error getting chat: {e}", "ERROR")
        return None

def main():
    """Main POC function"""
    log("📁 Starting Folder Management POC...")
    
    try:
        # Step 1: List existing folders
        log("\n1️⃣ Listing existing folders...")
        existing_folders = list_folders()
        
        # Step 2: Create test folders
        log("\n2️⃣ Creating test folders...")
        story_folder = create_folder("Story Development", "Folder for story-related chats")
        character_folder = create_folder("Character Development", "Folder for character-related chats")
        
        if not story_folder or not character_folder:
            log("❌ Failed to create test folders", "ERROR")
            return
        
        # Step 3: Create chats in different folders
        log("\n3️⃣ Creating chats in folders...")
        story_chat = create_chat_in_folder("Main Story Chat", story_folder["id"])
        character_chat = create_chat_in_folder("Character Profiles", character_folder["id"])
        orphan_chat = create_chat_in_folder("Orphan Chat")  # No folder
        
        if not story_chat or not character_chat or not orphan_chat:
            log("❌ Failed to create test chats", "ERROR")
            return
        
        # Step 4: Verify folder assignments
        log("\n4️⃣ Verifying folder assignments...")
        story_details = get_chat_details(story_chat["id"])
        character_details = get_chat_details(character_chat["id"])
        orphan_details = get_chat_details(orphan_chat["id"])
        
        log(f"   Story chat folder: {story_details.get('folder_id', 'None')}")
        log(f"   Character chat folder: {character_details.get('folder_id', 'None')}")
        log(f"   Orphan chat folder: {orphan_details.get('folder_id', 'None')}")
        
        # Step 5: Move orphan chat to story folder
        log("\n5️⃣ Moving orphan chat to story folder...")
        if move_chat_to_folder(orphan_chat["id"], story_folder["id"]):
            # Verify the move
            moved_details = get_chat_details(orphan_chat["id"])
            log(f"   Orphan chat now in folder: {moved_details.get('folder_id', 'None')}")
        
        # Step 6: Final folder status
        log("\n6️⃣ Final folder status...")
        final_folders = list_folders()
        
        # Step 7: Show results
        log("\n🎉 Folder Management POC completed!")
        log(f"🌐 Check OpenWebUI: {OPENWEBUI_URL}")
        log(f"📁 Story folder ID: {story_folder['id']}")
        log(f"📁 Character folder ID: {character_folder['id']}")
        log(f"💬 Story chat ID: {story_chat['id']}")
        log(f"💬 Character chat ID: {character_chat['id']}")
        log(f"💬 Orphan chat ID: {orphan_chat['id']}")
        
    except Exception as e:
        log(f"❌ POC failed: {e}", "ERROR")

if __name__ == "__main__":
    main()


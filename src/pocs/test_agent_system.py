#!/usr/bin/env python3
"""
Test Agent System
Tests the agent orchestrator system by creating agents and monitoring them
"""

import os
import time
import requests
import json
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv('../../.env')

OPENWEBUI_URL = os.getenv("OPENWEBUI_URL", "http://localhost:3000")
API_KEY = os.getenv("OPENWEBUI_API_KEY")
ORCHESTRATOR_URL = "http://localhost:8000"

def log(message: str, level: str = "INFO"):
    """Log a message with timestamp"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {level}: {message}")

def test_orchestrator_connection():
    """Test if orchestrator is running"""
    try:
        response = requests.get(f"{ORCHESTRATOR_URL}/agents", timeout=5)
        if response.status_code == 200:
            data = response.json()
            log(f"✅ Orchestrator connected - {len(data.get('agents', []))} agents")
            return True
        else:
            log(f"❌ Orchestrator returned status {response.status_code}", "ERROR")
            return False
    except Exception as e:
        log(f"❌ Cannot connect to orchestrator: {e}", "ERROR")
        return False

def create_test_agent():
    """Create a test agent"""
    headers = {"Content-Type": "application/json"}
    agent_data = {
        "name": "Test Character Creator",
        "system_prompt": "You are a Character Creator agent. Analyze conversations for character development opportunities, personality traits, and character arcs. Provide insights that help build compelling, three-dimensional characters."
    }
    
    try:
        response = requests.post(
            f"{ORCHESTRATOR_URL}/create_agent",
            headers=headers,
            json=agent_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            log(f"✅ Test agent created: {result['name']} (ID: {result['agent_id']})")
            return result
        else:
            log(f"❌ Failed to create agent: {response.text}", "ERROR")
            return None
    except Exception as e:
        log(f"❌ Error creating agent: {e}", "ERROR")
        return None

def get_agents():
    """Get list of agents"""
    try:
        response = requests.get(f"{ORCHESTRATOR_URL}/agents", timeout=5)
        if response.status_code == 200:
            return response.json()
        else:
            log(f"❌ Failed to get agents: {response.text}", "ERROR")
            return None
    except Exception as e:
        log(f"❌ Error getting agents: {e}", "ERROR")
        return None

def test_agent_chatroom(agent_data):
    """Test if agent chatroom is accessible"""
    chatroom_id = agent_data.get('chatroom_id')
    if not chatroom_id:
        log(f"❌ No chatroom ID for agent {agent_data['name']}", "ERROR")
        return False
    
    headers = {"Authorization": f"Bearer {API_KEY}"}
    try:
        response = requests.get(
            f"{OPENWEBUI_URL}/api/v1/chats/{chatroom_id}",
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            chat_data = response.json()
            message_count = len(chat_data.get("chat", {}).get("messages", []))
            log(f"✅ Agent chatroom accessible: {message_count} messages")
            return True
        else:
            log(f"❌ Agent chatroom not accessible: {response.status_code}", "ERROR")
            return False
    except Exception as e:
        log(f"❌ Error accessing agent chatroom: {e}", "ERROR")
        return False

def main():
    """Main test function"""
    log("🧪 Starting Agent System Test...")
    
    # Test 1: Check orchestrator connection
    log("\n1️⃣ Testing orchestrator connection...")
    if not test_orchestrator_connection():
        log("❌ Cannot proceed without orchestrator", "ERROR")
        return
    
    # Test 2: Get existing agents
    log("\n2️⃣ Getting existing agents...")
    agents_data = get_agents()
    if agents_data:
        agents = agents_data.get('agents', [])
        log(f"📋 Found {len(agents)} existing agents:")
        for agent in agents:
            log(f"   - {agent['name']} (ID: {agent['agent_id']})")
    
    # Test 3: Create new test agent
    log("\n3️⃣ Creating test agent...")
    new_agent = create_test_agent()
    if not new_agent:
        log("❌ Failed to create test agent", "ERROR")
        return
    
    # Test 4: Verify agent chatroom
    log("\n4️⃣ Testing agent chatroom...")
    if test_agent_chatroom(new_agent):
        log("✅ Agent chatroom is working")
    else:
        log("❌ Agent chatroom has issues", "ERROR")
    
    # Test 5: Monitor for a few seconds
    log("\n5️⃣ Monitoring system for 10 seconds...")
    log("   The orchestrator should be polling and processing messages...")
    
    for i in range(10):
        time.sleep(1)
        print(f"   Monitoring... {i+1}/10", end='\r')
    
    print("\n")
    
    # Test 6: Final status
    log("\n6️⃣ Final status check...")
    final_agents = get_agents()
    if final_agents:
        agents = final_agents.get('agents', [])
        log(f"📋 Total agents: {len(agents)}")
        for agent in agents:
            status = "Active" if agent.get('is_active') else "Inactive"
            processed = agent.get('messages_processed', 0)
            log(f"   - {agent['name']}: {status}, {processed} messages processed")
    
    log("\n🎉 Agent system test completed!")
    log(f"🌐 Check OpenWebUI: {OPENWEBUI_URL}")
    log(f"🌐 Check orchestrator: {ORCHESTRATOR_URL}/agents")

if __name__ == "__main__":
    main()


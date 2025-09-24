#!/usr/bin/env python3
"""
Example client demonstrating proper OpenWebUI conversation management
with the improved Dreamsmith MVP server.

This shows how to:
1. Create a new conversation
2. Send messages with proper persistence
3. Stream responses while OpenWebUI persists the conversation
4. Verify the conversation appears in OpenWebUI UI
"""

import asyncio
import aiohttp
import json
import time
from typing import Optional

class DreamsmithClient:
    def __init__(self, server_url: str = "http://localhost:8003"):
        self.server_url = server_url
        self.session: Optional[aiohttp.ClientSession] = None
        self.current_chat_id: Optional[str] = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def create_chat(self, title: str = "Dreamsmith Chat") -> str:
        """Create a new chat conversation"""
        async with self.session.post(
            f"{self.server_url}/chat/create",
            json={"title": title}
        ) as response:
            if response.status == 200:
                data = await response.json()
                self.current_chat_id = data["chat_id"]
                print(f"✅ Created chat: {self.current_chat_id}")
                return self.current_chat_id
            else:
                raise Exception(f"Failed to create chat: {response.status}")
    
    async def send_message_streaming(self, message: str, user_id: str = "example_user"):
        """Send a message and stream the response"""
        if not self.current_chat_id:
            raise Exception("No chat created. Call create_chat() first.")
        
        print(f"📤 Sending message: {message}")
        
        async with self.session.post(
            f"{self.server_url}/chat/{self.current_chat_id}/send",
            json={
                "message": message,
                "user_id": user_id
            }
        ) as response:
            if response.status == 200:
                data = await response.json()
                print(f"📥 Response: {data['response']}")
                print(f"💾 Conversation ID: {data['conversation_id']}")
                print(f"✅ Message persisted: {data['message_persisted']}")
                return data
            else:
                error_text = await response.text()
                raise Exception(f"Failed to send message: {response.status} - {error_text}")
    
    async def get_chat_messages(self) -> list:
        """Get all messages from the current chat"""
        if not self.current_chat_id:
            raise Exception("No chat created. Call create_chat() first.")
        
        async with self.session.get(
            f"{self.server_url}/chat/{self.current_chat_id}/messages"
        ) as response:
            if response.status == 200:
                data = await response.json()
                return data["messages"]
            else:
                raise Exception(f"Failed to get messages: {response.status}")
    
    async def connect_websocket(self):
        """Connect to WebSocket for real-time updates"""
        ws_url = f"{self.server_url.replace('http', 'ws')}/ws"
        
        async with self.session.ws_connect(ws_url) as ws:
            print("🔌 Connected to WebSocket")
            
            async for msg in ws:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                        if data.get("type") == "chat_streaming":
                            print(f"📡 Streaming: {data['content'][-50:]}...")  # Show last 50 chars
                    except json.JSONDecodeError:
                        print(f"📡 Raw message: {msg.data}")

async def demonstrate_conversation_flow():
    """Demonstrate the complete conversation flow"""
    print("🎬 Starting Dreamsmith conversation demonstration...")
    
    async with DreamsmithClient() as client:
        # Step 1: Create a new conversation
        chat_id = await client.create_chat("Example Dreamsmith Chat")
        
        # Step 2: Send a few messages
        messages = [
            "Hello! I'd like to create a story about a brave knight.",
            "Can you help me develop the character's background?",
            "What should happen in the first scene?"
        ]
        
        for i, message in enumerate(messages, 1):
            print(f"\n--- Message {i} ---")
            await client.send_message_streaming(message)
            
            # Show current conversation
            messages_history = await client.get_chat_messages()
            print(f"📚 Conversation now has {len(messages_history)} messages")
            
            # Small delay between messages
            await asyncio.sleep(1)
        
        print(f"\n✅ Complete! Check OpenWebUI UI to see conversation: {chat_id}")
        print("🔍 The conversation should now appear in OpenWebUI with full history")

async def demonstrate_websocket_streaming():
    """Demonstrate WebSocket streaming"""
    print("🎬 Starting WebSocket streaming demonstration...")
    
    async with DreamsmithClient() as client:
        # Create chat
        await client.create_chat("WebSocket Demo Chat")
        
        # Start WebSocket connection in background
        ws_task = asyncio.create_task(client.connect_websocket())
        
        # Send a message while WebSocket is connected
        await asyncio.sleep(1)  # Let WebSocket connect
        await client.send_message_streaming("Tell me a short story about a dragon.")
        
        # Wait a bit to see streaming
        await asyncio.sleep(3)
        
        # Cancel WebSocket task
        ws_task.cancel()
        try:
            await ws_task
        except asyncio.CancelledError:
            pass
        
        print("✅ WebSocket demonstration complete")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "websocket":
        asyncio.run(demonstrate_websocket_streaming())
    else:
        asyncio.run(demonstrate_conversation_flow())

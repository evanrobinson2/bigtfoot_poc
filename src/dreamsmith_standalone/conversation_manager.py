"""
Conversation Manager for storing conversations in memory and on disk
Handles conversation persistence, retrieval, and management
"""

import json
import os
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
import logging
import asyncio
from dataclasses import dataclass, asdict
from threading import Lock

logger = logging.getLogger(__name__)

@dataclass
class Message:
    id: str
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: float
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

@dataclass
class Conversation:
    id: str
    title: str
    created_at: float
    updated_at: float
    messages: List[Message]
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
    
    def add_message(self, role: str, content: str, metadata: Dict[str, Any] = None) -> Message:
        """Add a new message to the conversation"""
        message = Message(
            id=str(uuid.uuid4()),
            role=role,
            content=content,
            timestamp=datetime.now().timestamp(),
            metadata=metadata or {}
        )
        self.messages.append(message)
        self.updated_at = datetime.now().timestamp()
        return message
    
    def get_messages_for_api(self) -> List[Dict[str, str]]:
        """Get messages in format suitable for API calls"""
        return [
            {"role": msg.role, "content": msg.content}
            for msg in self.messages
        ]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert conversation to dictionary"""
        return {
            "id": self.id,
            "title": self.title,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "messages": [asdict(msg) for msg in self.messages],
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Conversation':
        """Create conversation from dictionary"""
        messages = [
            Message(
                id=msg_data["id"],
                role=msg_data["role"],
                content=msg_data["content"],
                timestamp=msg_data["timestamp"],
                metadata=msg_data.get("metadata", {})
            )
            for msg_data in data.get("messages", [])
        ]
        
        return cls(
            id=data["id"],
            title=data["title"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            messages=messages,
            metadata=data.get("metadata", {})
        )

class ConversationManager:
    def __init__(self, storage_dir: str = "./storage/conversations"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        # In-memory storage
        self.conversations: Dict[str, Conversation] = {}
        self.current_conversation_id: Optional[str] = None
        
        # Thread safety
        self._lock = Lock()
        
        # Auto-save settings
        self.auto_save_interval = int(os.getenv('AUTO_SAVE_INTERVAL', '30'))
        self.max_history = int(os.getenv('MAX_CONVERSATION_HISTORY', '1000'))
        
        # Load existing conversations
        self._load_conversations()
        
        # Start auto-save task
        self._auto_save_task = None
        self._start_auto_save()
    
    def _load_conversations(self):
        """Load conversations from disk"""
        try:
            for file_path in self.storage_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        conversation = Conversation.from_dict(data)
                        self.conversations[conversation.id] = conversation
                        logger.info(f"Loaded conversation: {conversation.id} ({conversation.title})")
                except Exception as e:
                    logger.error(f"Failed to load conversation from {file_path}: {e}")
            
            logger.info(f"Loaded {len(self.conversations)} conversations from disk")
            
        except Exception as e:
            logger.error(f"Failed to load conversations: {e}")
    
    def load_conversations(self):
        """Load conversations from disk (public method for testing)"""
        self._load_conversations()
    
    def save_conversation_manually(self, conversation_id: str):
        """Manually save a conversation to disk (for testing)"""
        conversation = self.conversations.get(conversation_id)
        if conversation:
            file_path = self.storage_dir / f"{conversation_id}.json"
            with open(file_path, 'w') as f:
                json.dump(conversation.to_dict(), f, indent=2)
            logger.info(f"Manually saved conversation {conversation_id}")
    
    def _start_auto_save(self):
        """Start auto-save task"""
        if self.auto_save_interval > 0:
            try:
                self._auto_save_task = asyncio.create_task(self._auto_save_loop())
            except RuntimeError:
                # No event loop running, skip auto-save for now
                logger.warning("No event loop running, auto-save disabled")
                self._auto_save_task = None
    
    async def _auto_save_loop(self):
        """Auto-save loop"""
        while True:
            try:
                await asyncio.sleep(self.auto_save_interval)
                await self.save_all_conversations()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Auto-save error: {e}")
    
    async def save_all_conversations(self):
        """Save all conversations to disk"""
        with self._lock:
            for conversation in self.conversations.values():
                await self._save_conversation_to_disk(conversation)
    
    async def _save_conversation_to_disk(self, conversation: Conversation):
        """Save a single conversation to disk"""
        try:
            file_path = self.storage_dir / f"{conversation.id}.json"
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(conversation.to_dict(), f, indent=2, ensure_ascii=False)
            logger.debug(f"Saved conversation {conversation.id} to disk")
        except Exception as e:
            logger.error(f"Failed to save conversation {conversation.id}: {e}")
    
    def create_conversation(self, title: str = None) -> Conversation:
        """Create a new conversation"""
        conversation_id = str(uuid.uuid4())
        title = title or f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        
        conversation = Conversation(
            id=conversation_id,
            title=title,
            created_at=datetime.now().timestamp(),
            updated_at=datetime.now().timestamp(),
            messages=[]
        )
        
        with self._lock:
            self.conversations[conversation_id] = conversation
            self.current_conversation_id = conversation_id
        
        logger.info(f"Created new conversation: {conversation_id} ({title})")
        return conversation_id
    
    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """Get a conversation by ID"""
        with self._lock:
            return self.conversations.get(conversation_id)
    
    def get_current_conversation(self) -> Optional[Conversation]:
        """Get the current active conversation"""
        if self.current_conversation_id:
            return self.get_conversation(self.current_conversation_id)
        return None
    
    def set_current_conversation(self, conversation_id: str) -> bool:
        """Set the current active conversation"""
        with self._lock:
            if conversation_id in self.conversations:
                self.current_conversation_id = conversation_id
                return True
            return False
    
    def list_conversations(self) -> List[Dict[str, Any]]:
        """List all conversations with metadata"""
        with self._lock:
            conversations = []
            for conv in self.conversations.values():
                conversations.append({
                    "id": conv.id,
                    "title": conv.title,
                    "created_at": conv.created_at,
                    "updated_at": conv.updated_at,
                    "message_count": len(conv.messages),
                    "is_current": conv.id == self.current_conversation_id
                })
            
            # Sort by updated_at descending
            conversations.sort(key=lambda x: x["updated_at"], reverse=True)
            return conversations
    
    def add_message(self, conversation_id: str, role: str, content: str, metadata: Dict[str, Any] = None) -> Optional[Message]:
        """Add a message to a conversation"""
        with self._lock:
            conversation = self.conversations.get(conversation_id)
            if conversation:
                message = conversation.add_message(role, content, metadata)
                
                # Limit message history
                if len(conversation.messages) > self.max_history:
                    conversation.messages = conversation.messages[-self.max_history:]
                
                logger.debug(f"Added {role} message to conversation {conversation_id}")
                return message
            return None
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation"""
        with self._lock:
            if conversation_id in self.conversations:
                # Remove from memory
                del self.conversations[conversation_id]
                
                # Remove from disk
                file_path = self.storage_dir / f"{conversation_id}.json"
                if file_path.exists():
                    file_path.unlink()
                
                # Clear current if it was deleted
                if self.current_conversation_id == conversation_id:
                    self.current_conversation_id = None
                
                logger.info(f"Deleted conversation: {conversation_id}")
                return True
            return False
    
    def update_conversation_title(self, conversation_id: str, title: str) -> bool:
        """Update conversation title"""
        with self._lock:
            conversation = self.conversations.get(conversation_id)
            if conversation:
                conversation.title = title
                conversation.updated_at = datetime.now().timestamp()
                logger.info(f"Updated conversation title: {conversation_id} -> {title}")
                return True
            return False
    
    async def cleanup_old_conversations(self, max_age_days: int = 30):
        """Clean up old conversations"""
        cutoff_time = datetime.now().timestamp() - (max_age_days * 24 * 60 * 60)
        
        with self._lock:
            to_delete = []
            for conv_id, conversation in self.conversations.items():
                if conversation.updated_at < cutoff_time:
                    to_delete.append(conv_id)
            
            for conv_id in to_delete:
                self.delete_conversation(conv_id)
            
            logger.info(f"Cleaned up {len(to_delete)} old conversations")
    
    async def shutdown(self):
        """Shutdown the conversation manager"""
        if self._auto_save_task:
            self._auto_save_task.cancel()
            try:
                await self._auto_save_task
            except asyncio.CancelledError:
                pass
        
        # Final save
        await self.save_all_conversations()
        logger.info("Conversation manager shutdown complete")

# Global conversation manager instance
_conversation_manager: Optional[ConversationManager] = None

def get_conversation_manager() -> ConversationManager:
    """Get or create global conversation manager instance"""
    global _conversation_manager
    if _conversation_manager is None:
        storage_dir = os.getenv('CONVERSATIONS_DIR', './storage/conversations')
        _conversation_manager = ConversationManager(storage_dir)
    return _conversation_manager

if __name__ == "__main__":
    # Test the conversation manager
    async def test():
        manager = ConversationManager("./test_conversations")
        
        # Create a conversation
        conv = manager.create_conversation("Test Chat")
        print(f"Created conversation: {conv.id}")
        
        # Add messages
        manager.add_message(conv.id, "user", "Hello!")
        manager.add_message(conv.id, "assistant", "Hi there!")
        
        # List conversations
        conversations = manager.list_conversations()
        print(f"Conversations: {conversations}")
        
        # Save and cleanup
        await manager.save_all_conversations()
        await manager.shutdown()
    
    asyncio.run(test())

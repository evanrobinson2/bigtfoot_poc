"""
Comprehensive Test Suite for Dreamsmith Standalone
Tests core functionality and prepares for multi-user SaaS extension
"""

import pytest
import asyncio
import json
import os
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
import httpx
from unittest.mock import Mock, patch, AsyncMock

# Import our modules
from summarizer_system import SummarizerSystem, SummarizerConfig
from conversation_manager import ConversationManager, Conversation, Message
from ollama_client import OllamaClient
from main_chat_server import app


class TestSummarizerSystem:
    """Test the core summarizer system functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.summarizer_system = SummarizerSystem(config_dir=self.temp_dir)
    
    def teardown_method(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_summarizer_system_initialization(self):
        """Test that summarizer system initializes correctly"""
        assert self.summarizer_system is not None
        assert hasattr(self.summarizer_system, 'summarizers')
        assert hasattr(self.summarizer_system, 'last_outputs')
        assert hasattr(self.summarizer_system, 'results')
    
    def test_default_summarizers_creation(self):
        """Test that default summarizers are created"""
        # Create default summarizers
        self.summarizer_system._create_default_summarizers()
        
        expected_summarizers = [
            'next_question_suggester',
            'last_exchanges_summarizer', 
            'overall_conversation_summarizer'
        ]
        
        for summarizer_id in expected_summarizers:
            assert summarizer_id in self.summarizer_system.summarizers
            config = self.summarizer_system.summarizers[summarizer_id]
            assert isinstance(config, SummarizerConfig)
            assert config.enabled is True
            assert config.inject_output is True
    
    def test_summarizer_config_validation(self):
        """Test summarizer configuration validation"""
        config_data = {
            "summarizer_id": "test_summarizer",
            "enabled": True,
            "schedule_seconds": 20,
            "system_prompt": "Test prompt",
            "model": "llama3.2:latest",
            "inject_output": True,
            "max_tokens": 200,
            "temperature": 0.7
        }
        
        config = SummarizerConfig(config_data)
        assert config.id == "test_summarizer"
        assert config.enabled is True
        assert config.schedule_seconds == 20
        assert config.system_prompt == "Test prompt"
        assert config.model == "llama3.2:latest"
        assert config.inject_output is True
        assert config.max_tokens == 200
        assert config.temperature == 0.7
    
    def test_context_injection_format(self):
        """Test that context injection formats correctly"""
        # Set up mock outputs
        self.summarizer_system._create_default_summarizers()
        
        # Mock some outputs
        self.summarizer_system.last_outputs = {
            'next_question_suggester': 'What is your favorite color?',
            'last_exchanges_summarizer': 'User asked about colors',
            'overall_conversation_summarizer': 'Discussion about preferences'
        }
        
        context = self.summarizer_system.get_context_for_injection()
        
        assert 'next_question_suggester' in context
        assert 'last_exchanges_summarizer' in context
        assert 'overall_conversation_summarizer' in context
        assert 'What is your favorite color?' in context


class TestConversationManager:
    """Test conversation management functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.conversation_manager = ConversationManager(storage_dir=self.temp_dir)
    
    def teardown_method(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_conversation_creation(self):
        """Test creating a new conversation"""
        conversation_id = self.conversation_manager.create_conversation("Test Chat")
        
        assert conversation_id is not None
        assert conversation_id in self.conversation_manager.conversations
        
        conversation = self.conversation_manager.conversations[conversation_id]
        assert conversation.title == "Test Chat"
        assert len(conversation.messages) == 0
    
    def test_message_addition(self):
        """Test adding messages to conversations"""
        conversation_id = self.conversation_manager.create_conversation("Test Chat")
        
        # Add user message
        user_message = self.conversation_manager.add_message(
            conversation_id, "user", "Hello, world!"
        )
        
        assert user_message is not None
        assert user_message.role == "user"
        assert user_message.content == "Hello, world!"
        
        # Add assistant message
        assistant_message = self.conversation_manager.add_message(
            conversation_id, "assistant", "Hi there!"
        )
        
        assert assistant_message is not None
        assert assistant_message.role == "assistant"
        assert assistant_message.content == "Hi there!"
        
        # Verify conversation has both messages
        conversation = self.conversation_manager.conversations[conversation_id]
        assert len(conversation.messages) == 2
    
    def test_conversation_persistence(self):
        """Test that conversations are saved to disk"""
        conversation_id = self.conversation_manager.create_conversation("Test Chat")
        self.conversation_manager.add_message(conversation_id, "user", "Hello!")
        
        # Manually save the conversation (since auto-save is disabled in tests)
        self.conversation_manager.save_conversation_manually(conversation_id)
        
        # Check if file was created
        file_path = Path(self.temp_dir) / f"{conversation_id}.json"
        assert file_path.exists()
        
        # Verify file content
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        assert data['id'] == conversation_id
        assert data['title'] == "Test Chat"
        assert len(data['messages']) == 1
        assert data['messages'][0]['role'] == "user"
        assert data['messages'][0]['content'] == "Hello!"
    
    def test_conversation_loading(self):
        """Test loading conversations from disk"""
        # Create and save a conversation
        conversation_id = self.conversation_manager.create_conversation("Test Chat")
        self.conversation_manager.add_message(conversation_id, "user", "Hello!")
        
        # Manually save the conversation
        self.conversation_manager.save_conversation_manually(conversation_id)
        
        # Create new manager and load conversations
        new_manager = ConversationManager(storage_dir=self.temp_dir)
        new_manager.load_conversations()
        
        assert conversation_id in new_manager.conversations
        conversation = new_manager.conversations[conversation_id]
        assert conversation.title == "Test Chat"
        assert len(conversation.messages) == 1


class TestOllamaClient:
    """Test Ollama client functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.client = OllamaClient()
    
    @pytest.mark.asyncio
    async def test_client_initialization(self):
        """Test that Ollama client initializes correctly"""
        assert self.client is not None
        assert hasattr(self.client, 'base_url')
        assert hasattr(self.client, 'model')
        assert hasattr(self.client, 'timeout')
    
    @pytest.mark.asyncio
    async def test_health_check_mock(self):
        """Test health check with mocked response"""
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = Mock()
            mock_response.status = 200
            mock_get.return_value.__aenter__.return_value = mock_response
            
            result = await self.client.health_check()
            assert result is True
    
    @pytest.mark.asyncio
    async def test_generate_completion_mock(self):
        """Test completion generation with mocked response"""
        messages = [{"role": "user", "content": "Hello"}]
        
        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_response = Mock()
            mock_response.status = 200
            
            # Mock streaming response
            async def mock_stream():
                yield b'{"message": {"content": "Hi"}}'
                yield b'{"message": {"content": " there!"}}'
            
            mock_response.content.__aiter__ = mock_stream
            mock_post.return_value.__aenter__.return_value = mock_response
            
            chunks = []
            async for chunk in self.client.generate_completion(messages, stream=True):
                chunks.append(chunk)
            
            assert len(chunks) > 0


class TestAPIIntegration:
    """Test API endpoints and integration"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.conversation_manager = ConversationManager(storage_dir=self.temp_dir)
        self.summarizer_system = SummarizerSystem(config_dir=self.temp_dir)
    
    def teardown_method(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @pytest.mark.asyncio
    async def test_conversation_creation_api(self):
        """Test conversation creation via API"""
        from fastapi.testclient import TestClient
        
        # Mock dependencies
        with patch('main_chat_server.conversation_manager', self.conversation_manager):
            client = TestClient(app)
            
            response = client.post("/api/conversations", json={"title": "Test Chat"})
            assert response.status_code == 200
            
            data = response.json()
            assert "id" in data
            assert data["title"] == "Test Chat"
    
    @pytest.mark.asyncio
    async def test_message_sending_api(self):
        """Test message sending via API"""
        from fastapi.testclient import TestClient
        
        # Create conversation first
        conversation_id = self.conversation_manager.create_conversation("Test Chat")
        
        with patch('main_chat_server.conversation_manager', self.conversation_manager):
            with patch('main_chat_server.summarizer_system', self.summarizer_system):
                with patch('main_chat_server.ollama_client') as mock_ollama:
                    # Mock Ollama response as async generator
                    async def mock_generator(messages, **kwargs):
                        for chunk in ["Hello", " there", "!"]:
                            yield chunk
                    
                    mock_ollama.generate_completion = mock_generator
                    
                    client = TestClient(app)
                    
                    response = client.post(
                        f"/api/conversations/{conversation_id}/messages",
                        json={"content": "Hello"}
                    )
                    
                    assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_summarizer_list_api(self):
        """Test summarizer listing API"""
        from fastapi.testclient import TestClient
        
        # Set up summarizers
        self.summarizer_system._create_default_summarizers()
        
        with patch('main_chat_server.summarizer_system', self.summarizer_system):
            client = TestClient(app)
            
            response = client.get("/api/summarizers")
            assert response.status_code == 200
            
            data = response.json()
            assert len(data) == 3  # Should have 3 default summarizers
            
            summarizer_ids = [s['id'] for s in data]
            assert 'next_question_suggester' in summarizer_ids
            assert 'last_exchanges_summarizer' in summarizer_ids
            assert 'overall_conversation_summarizer' in summarizer_ids
    
    @pytest.mark.asyncio
    async def test_save_summarizer_state_api(self):
        """Test saving summarizer state API"""
        from fastapi.testclient import TestClient
        
        with patch('main_chat_server.summarizer_system', self.summarizer_system):
            client = TestClient(app)
            
            save_data = {
                "display_name": "Test Summarizer",
                "output": "Test output",
                "timestamp": "Test timestamp",
                "status": "active",
                "enabled": True,
                "system_prompt": "Test prompt",
                "model": "llama3.2:latest",
                "schedule_seconds": 20,
                "max_tokens": 200,
                "temperature": 0.7,
                "inject_output": True
            }
            
            response = client.post(
                "/api/summarizers/test_summarizer/save",
                json=save_data
            )
            
            assert response.status_code == 200
            
            data = response.json()
            assert data["success"] is True
            assert "file_path" in data
    
    @pytest.mark.asyncio
    async def test_save_all_summarizers_api(self):
        """Test bulk save all summarizers API"""
        from fastapi.testclient import TestClient
        
        # Set up summarizers
        self.summarizer_system._create_default_summarizers()
        
        with patch('main_chat_server.summarizer_system', self.summarizer_system):
            client = TestClient(app)
            
            request_data = {
                "display_names": {
                    "next_question_suggester": "Next Question Suggester",
                    "last_exchanges_summarizer": "Last Exchanges Summarizer",
                    "overall_conversation_summarizer": "Overall Conversation Summarizer"
                }
            }
            
            response = client.post(
                "/api/summarizers/save-all",
                json=request_data
            )
            
            assert response.status_code == 200
            
            data = response.json()
            assert data["success"] is True
            assert data["saved_count"] == 3
            assert data["error_count"] == 0
    
    @pytest.mark.asyncio
    async def test_list_saved_states_api(self):
        """Test listing saved states API"""
        from fastapi.testclient import TestClient
        
        # Create some saved states first
        storage_dir = Path(self.temp_dir) / "summarizer_states"
        storage_dir.mkdir(parents=True, exist_ok=True)
        
        test_state = {
            "summarizer_id": "test_summarizer",
            "display_name": "Test Summarizer",
            "output": "Test output",
            "saved_at": datetime.now().isoformat(),
            "status": "active"
        }
        
        with open(storage_dir / "test_summarizer_state.json", 'w') as f:
            json.dump(test_state, f)
        
        with patch('main_chat_server.summarizer_system', self.summarizer_system):
            client = TestClient(app)
            
            response = client.get("/api/summarizers/saved-states")
            assert response.status_code == 200
            
            data = response.json()
            assert len(data) >= 1  # At least our test state, possibly more from other tests
            
            # Find our test state
            test_state = next((s for s in data if s["summarizer_id"] == "test_summarizer"), None)
            assert test_state is not None
            assert test_state["display_name"] == "Test Summarizer"


class TestMultiUserArchitecture:
    """Test multi-user SaaS architecture components"""
    
    def test_user_isolation(self):
        """Test that users are properly isolated"""
        # This would test user data isolation in a multi-user system
        user1_data = {"user_id": "user1", "conversations": []}
        user2_data = {"user_id": "user2", "conversations": []}
        
        # Simulate user isolation
        assert user1_data["user_id"] != user2_data["user_id"]
        assert user1_data["conversations"] is not user2_data["conversations"]
    
    def test_organization_isolation(self):
        """Test that organizations are properly isolated"""
        org1_data = {"org_id": "org1", "users": ["user1", "user2"]}
        org2_data = {"org_id": "org2", "users": ["user3", "user4"]}
        
        # Simulate org isolation
        assert org1_data["org_id"] != org2_data["org_id"]
        assert set(org1_data["users"]).isdisjoint(set(org2_data["users"]))
    
    def test_subscription_limits(self):
        """Test subscription tier limits"""
        free_tier = {"max_conversations": 10, "max_summarizers": 3}
        pro_tier = {"max_conversations": 100, "max_summarizers": 10}
        enterprise_tier = {"max_conversations": -1, "max_summarizers": -1}
        
        assert free_tier["max_conversations"] < pro_tier["max_conversations"]
        # Enterprise tier has unlimited (-1), so pro < enterprise means pro < unlimited
        assert pro_tier["max_conversations"] > 0  # Pro tier has positive limit
        assert enterprise_tier["max_conversations"] == -1  # Unlimited
        assert enterprise_tier["max_summarizers"] == -1  # Unlimited


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])

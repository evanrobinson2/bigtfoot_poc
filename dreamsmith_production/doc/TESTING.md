# Dreamsmith Production Testing Strategy

## 🎯 **Testing Overview**

This document outlines the comprehensive testing strategy for the Dreamsmith Production system, covering unit tests, integration tests, end-to-end tests, and performance testing.

## 🏗️ **Testing Architecture**

### **Test Pyramid**
```
                    ┌─────────────────┐
                    │   E2E Tests     │ ← Few, Critical Paths
                    │   (Playwright)   │
                    └─────────────────┘
                ┌─────────────────────────┐
                │   Integration Tests     │ ← Some, API & DB
                │   (FastAPI + Supabase)  │
                └─────────────────────────┘
        ┌─────────────────────────────────────────┐
        │           Unit Tests                   │ ← Many, Fast
        │    (Core Logic & Components)           │
        └─────────────────────────────────────────┘
```

## 🧪 **Unit Testing**

### **Core Components to Test**

#### **Chat System**
```python
# test_chat_system.py
import pytest
from dreamsmith.core.chat import Chat, ChatTurn, APICallTrace

class TestChatSystem:
    def test_chat_creation(self):
        """Test basic chat creation"""
        chat = Chat(
            user_id="user123",
            organization_id="org456",
            title="Test Chat"
        )
        assert chat.user_id == "user123"
        assert chat.organization_id == "org456"
        assert chat.title == "Test Chat"
    
    def test_chat_turn_traceability(self):
        """Test complete API call traceability"""
        turn = ChatTurn(
            chat_id="chat123",
            turn_number=1,
            role="user",
            content="Hello",
            api_call=APICallTrace(
                model="llama3.2:latest",
                temperature=0.7,
                max_tokens=150,
                system_prompt="You are a helpful assistant",
                user_prompt="Hello",
                response_time_ms=1200,
                tokens_used={"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
            )
        )
        assert turn.api_call.model == "llama3.2:latest"
        assert turn.api_call.tokens_used["total_tokens"] == 15
    
    def test_system_prompt_context(self):
        """Test system prompt context injection"""
        context = SystemPromptContext(
            base_system_prompt="You are helpful",
            injected_summaries={
                "next_question": "What would you like to know?",
                "conversation_summary": "Discussion about AI"
            }
        )
        assert "next_question" in context.injected_summaries
        assert context.base_system_prompt == "You are helpful"
```

#### **Summarizer System**
```python
# test_summarizer_system.py
import pytest
from dreamsmith.core.summarizer import Summarizer, SummarizerConfig, SummarizerTarget

class TestSummarizerSystem:
    def test_summarizer_creation(self):
        """Test summarizer creation with config"""
        config = SummarizerConfig(
            target=SummarizerTarget(
                type="recent_turns",
                turn_count=5
            ),
            execution={
                "model": "llama3.2:latest",
                "temperature": 0.7,
                "max_tokens": 150,
                "schedule": "on_message"
            },
            output={
                "format": "text",
                "max_length": 200
            },
            integration={
                "inject_into_system_prompt": True,
                "injection_key": "next_question"
            }
        )
        
        summarizer = Summarizer(
            id="next_question_suggester",
            organization_id="org123",
            name="Next Question Suggester",
            system_prompt="Suggest the next question",
            config=config
        )
        
        assert summarizer.config.target.turn_count == 5
        assert summarizer.config.execution["model"] == "llama3.2:latest"
    
    def test_summarizer_target_types(self):
        """Test different summarizer target types"""
        # Full conversation target
        full_target = SummarizerTarget(type="full_conversation")
        assert full_target.type == "full_conversation"
        
        # Recent turns target
        recent_target = SummarizerTarget(
            type="recent_turns",
            turn_count=3,
            include_roles=["user", "assistant"]
        )
        assert recent_target.turn_count == 3
        assert "user" in recent_target.include_roles
        
        # Summary of summaries target
        meta_target = SummarizerTarget(
            type="summary_of_summaries",
            source_summarizers=["sum1", "sum2"]
        )
        assert meta_target.source_summarizers == ["sum1", "sum2"]
    
    def test_summarizer_config_validation(self):
        """Test summarizer config validation"""
        with pytest.raises(ValueError):
            SummarizerConfig(
                target=SummarizerTarget(type="invalid_type")
            )
        
        with pytest.raises(ValueError):
            SummarizerConfig(
                target=SummarizerTarget(type="recent_turns"),
                execution={"temperature": 3.0}  # Invalid temperature
            )
```

### **Test Coverage Requirements**
- **Minimum Coverage**: 90% for core components
- **Critical Paths**: 100% coverage for chat and summarizer logic
- **Edge Cases**: Test all error conditions and boundary values
- **Performance**: Test with large datasets and concurrent operations

## 🔗 **Integration Testing**

### **API Integration Tests**
```python
# test_api_integration.py
import pytest
from httpx import AsyncClient
from dreamsmith.main import app

class TestAPIIntegration:
    @pytest.fixture
    async def client(self):
        async with AsyncClient(app=app, base_url="http://test") as ac:
            yield ac
    
    @pytest.fixture
    async def auth_headers(self, client):
        # Create test user and get auth token
        response = await client.post("/auth/register", json={
            "email": "test@example.com",
            "password": "testpass",
            "name": "Test User"
        })
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    async def test_chat_creation_api(self, client, auth_headers):
        """Test chat creation via API"""
        response = await client.post(
            "/chats",
            json={"title": "Test Chat"},
            headers=auth_headers
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Chat"
        assert "id" in data
    
    async def test_message_sending_api(self, client, auth_headers):
        """Test message sending with summarizer integration"""
        # Create chat
        chat_response = await client.post(
            "/chats",
            json={"title": "Test Chat"},
            headers=auth_headers
        )
        chat_id = chat_response.json()["id"]
        
        # Send message
        response = await client.post(
            f"/chats/{chat_id}/messages",
            json={"content": "Hello, how are you?"},
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "user_message" in data
        assert "assistant_message" in data
        assert "system_prompt_context" in data["assistant_message"]
    
    async def test_summarizer_management_api(self, client, auth_headers):
        """Test summarizer CRUD operations"""
        # Create summarizer
        response = await client.post(
            "/summarizers",
            json={
                "id": "test_summarizer",
                "name": "Test Summarizer",
                "system_prompt": "Test prompt",
                "config": {
                    "target": {"type": "recent_turns", "turn_count": 3},
                    "execution": {"model": "llama3.2:latest", "temperature": 0.7},
                    "output": {"format": "text"},
                    "integration": {"inject_into_system_prompt": True}
                }
            },
            headers=auth_headers
        )
        assert response.status_code == 201
        
        # Get summarizer
        response = await client.get(
            "/summarizers/test_summarizer",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Test Summarizer"
        
        # Update summarizer
        response = await client.put(
            "/summarizers/test_summarizer",
            json={"name": "Updated Summarizer"},
            headers=auth_headers
        )
        assert response.status_code == 200
        
        # Delete summarizer
        response = await client.delete(
            "/summarizers/test_summarizer",
            headers=auth_headers
        )
        assert response.status_code == 200
```

### **Database Integration Tests**
```python
# test_database_integration.py
import pytest
from dreamsmith.database import get_db
from dreamsmith.models import Chat, ChatTurn, Summarizer

class TestDatabaseIntegration:
    @pytest.fixture
    async def db_session(self):
        async with get_db() as session:
            yield session
    
    async def test_chat_persistence(self, db_session):
        """Test chat persistence and retrieval"""
        # Create chat
        chat = Chat(
            user_id="user123",
            organization_id="org456",
            title="Test Chat"
        )
        db_session.add(chat)
        await db_session.commit()
        
        # Retrieve chat
        retrieved_chat = await db_session.get(Chat, chat.id)
        assert retrieved_chat.title == "Test Chat"
        assert retrieved_chat.user_id == "user123"
    
    async def test_chat_turn_persistence(self, db_session):
        """Test chat turn with API trace persistence"""
        # Create chat
        chat = Chat(
            user_id="user123",
            organization_id="org456",
            title="Test Chat"
        )
        db_session.add(chat)
        await db_session.commit()
        
        # Create turn with API trace
        turn = ChatTurn(
            chat_id=chat.id,
            turn_number=1,
            role="user",
            content="Hello",
            api_call={
                "model": "llama3.2:latest",
                "temperature": 0.7,
                "tokens_used": {"total_tokens": 15}
            }
        )
        db_session.add(turn)
        await db_session.commit()
        
        # Retrieve turn
        retrieved_turn = await db_session.get(ChatTurn, turn.id)
        assert retrieved_turn.content == "Hello"
        assert retrieved_turn.api_call["model"] == "llama3.2:latest"
    
    async def test_summarizer_persistence(self, db_session):
        """Test summarizer with config persistence"""
        config = {
            "target": {"type": "recent_turns", "turn_count": 5},
            "execution": {"model": "llama3.2:latest", "temperature": 0.7},
            "output": {"format": "text"},
            "integration": {"inject_into_system_prompt": True}
        }
        
        summarizer = Summarizer(
            id="test_summarizer",
            organization_id="org123",
            name="Test Summarizer",
            system_prompt="Test prompt",
            config=config
        )
        db_session.add(summarizer)
        await db_session.commit()
        
        # Retrieve summarizer
        retrieved_summarizer = await db_session.get(Summarizer, "test_summarizer")
        assert retrieved_summarizer.name == "Test Summarizer"
        assert retrieved_summarizer.config["target"]["turn_count"] == 5
```

## 🎭 **End-to-End Testing**

### **Playwright E2E Tests**
```typescript
// tests/e2e/chat-flow.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Chat Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login and setup
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'testpass');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/dashboard');
  });

  test('complete chat flow with summarizers', async ({ page }) => {
    // Create new chat
    await page.click('[data-testid="new-chat-button"]');
    await page.fill('[data-testid="chat-title"]', 'E2E Test Chat');
    await page.click('[data-testid="create-chat-button"]');
    
    // Verify chat created
    await expect(page.locator('[data-testid="chat-title"]')).toHaveText('E2E Test Chat');
    
    // Send message
    await page.fill('[data-testid="message-input"]', 'Hello, tell me about AI');
    await page.click('[data-testid="send-button"]');
    
    // Wait for response
    await expect(page.locator('[data-testid="assistant-message"]')).toBeVisible();
    
    // Verify summarizer tiles are populated
    await expect(page.locator('[data-testid="next-question-tile"]')).toBeVisible();
    await expect(page.locator('[data-testid="conversation-summary-tile"]')).toBeVisible();
    
    // Check system prompt context
    await page.click('[data-testid="system-prompt-button"]');
    await expect(page.locator('[data-testid="system-prompt-popup"]')).toBeVisible();
    await expect(page.locator('[data-testid="injected-summaries"]')).toBeVisible();
    
    // Send another message
    await page.fill('[data-testid="message-input"]', 'What are the applications?');
    await page.click('[data-testid="send-button"]');
    
    // Verify summarizers updated
    await expect(page.locator('[data-testid="next-question-tile"]')).toContainText('Next question:');
    await expect(page.locator('[data-testid="recent-context-tile"]')).toContainText('Recent discussion:');
  });

  test('summarizer management', async ({ page }) => {
    // Navigate to summarizer management
    await page.click('[data-testid="summarizer-management"]');
    
    // Create new summarizer
    await page.click('[data-testid="add-summarizer-button"]');
    await page.fill('[data-testid="summarizer-name"]', 'Custom Summarizer');
    await page.fill('[data-testid="system-prompt"]', 'You are a custom summarizer');
    
    // Configure target
    await page.selectOption('[data-testid="target-type"]', 'recent_turns');
    await page.fill('[data-testid="turn-count"]', '3');
    
    // Configure execution
    await page.selectOption('[data-testid="model"]', 'llama3.2:latest');
    await page.fill('[data-testid="temperature"]', '0.7');
    
    // Save summarizer
    await page.click('[data-testid="save-summarizer"]');
    
    // Verify summarizer created
    await expect(page.locator('[data-testid="summarizer-list"]')).toContainText('Custom Summarizer');
    
    // Test summarizer execution
    await page.click('[data-testid="test-summarizer"]');
    await expect(page.locator('[data-testid="test-output"]')).toBeVisible();
  });
});
```

### **E2E Test Scenarios**
1. **Complete Chat Flow**: User registration → Chat creation → Message exchange → Summarizer updates
2. **Summarizer Management**: Create → Configure → Test → Update → Delete summarizers
3. **Multi-user Scenarios**: Multiple users → Organization isolation → Role-based access
4. **Error Handling**: Network failures → Invalid inputs → Rate limiting
5. **Performance**: Large conversations → Multiple concurrent users → High message volume

## ⚡ **Performance Testing**

### **Load Testing with Locust**
```python
# tests/performance/load_test.py
from locust import HttpUser, task, between
import json
import uuid

class DreamsmithUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        """Login and get auth token"""
        response = self.client.post("/auth/login", json={
            "email": "test@example.com",
            "password": "testpass"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.chat_id = None
    
    @task(3)
    def create_chat(self):
        """Create new chat"""
        response = self.client.post(
            "/chats",
            json={"title": f"Load Test Chat {uuid.uuid4()}"},
            headers=self.headers
        )
        if response.status_code == 201:
            self.chat_id = response.json()["id"]
    
    @task(10)
    def send_message(self):
        """Send message to chat"""
        if self.chat_id:
            response = self.client.post(
                f"/chats/{self.chat_id}/messages",
                json={"content": f"Load test message {uuid.uuid4()}"},
                headers=self.headers
            )
            assert response.status_code == 200
    
    @task(1)
    def get_chats(self):
        """Get chat list"""
        response = self.client.get("/chats", headers=self.headers)
        assert response.status_code == 200
    
    @task(1)
    def get_summarizers(self):
        """Get summarizer list"""
        response = self.client.get("/summarizers", headers=self.headers)
        assert response.status_code == 200
```

### **Performance Benchmarks**
- **Response Time**: < 200ms for API endpoints
- **Throughput**: > 1000 requests/minute
- **Concurrent Users**: > 100 simultaneous users
- **Database Queries**: < 50ms average query time
- **WebSocket Latency**: < 100ms for real-time updates

## 🔍 **Test Data Management**

### **Test Fixtures**
```python
# tests/fixtures/test_data.py
import pytest
from dreamsmith.models import Chat, ChatTurn, Summarizer

@pytest.fixture
def sample_chat():
    return Chat(
        user_id="test_user",
        organization_id="test_org",
        title="Test Chat",
        metadata={
            "model": "llama3.2:latest",
            "temperature": 0.7
        }
    )

@pytest.fixture
def sample_turn(sample_chat):
    return ChatTurn(
        chat_id=sample_chat.id,
        turn_number=1,
        role="user",
        content="Hello, how are you?",
        api_call={
            "model": "llama3.2:latest",
            "temperature": 0.7,
            "max_tokens": 150,
            "system_prompt": "You are a helpful assistant",
            "user_prompt": "Hello, how are you?",
            "response_time_ms": 1200,
            "tokens_used": {
                "prompt_tokens": 10,
                "completion_tokens": 5,
                "total_tokens": 15
            }
        }
    )

@pytest.fixture
def sample_summarizer():
    return Summarizer(
        id="test_summarizer",
        organization_id="test_org",
        name="Test Summarizer",
        system_prompt="You are a test summarizer",
        config={
            "target": {"type": "recent_turns", "turn_count": 3},
            "execution": {"model": "llama3.2:latest", "temperature": 0.7},
            "output": {"format": "text"},
            "integration": {"inject_into_system_prompt": True}
        }
    )
```

### **Test Database**
```python
# tests/conftest.py
import pytest
from dreamsmith.database import get_test_db
from dreamsmith.models import Base

@pytest.fixture(scope="session")
async def test_db():
    """Create test database"""
    async with get_test_db() as db:
        await db.create_all()
        yield db
        await db.drop_all()

@pytest.fixture
async def db_session(test_db):
    """Create database session for tests"""
    async with test_db.begin() as session:
        yield session
        await session.rollback()
```

## 🚀 **CI/CD Integration**

### **GitHub Actions Workflow**
```yaml
# .github/workflows/test.yml
name: Test Suite

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-asyncio pytest-cov
      - name: Run unit tests
        run: |
          pytest tests/unit/ --cov=dreamsmith --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v3

  integration-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:13
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: test_db
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-asyncio
      - name: Run integration tests
        run: pytest tests/integration/
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost/test_db

  e2e-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
      - name: Install dependencies
        run: |
          cd frontend
          npm install
          npm install -D @playwright/test
      - name: Install Playwright
        run: npx playwright install
      - name: Run E2E tests
        run: npx playwright test
        env:
          VITE_API_URL: http://localhost:8000/v1
```

## 📊 **Test Reporting**

### **Coverage Reports**
- **Unit Tests**: HTML and XML coverage reports
- **Integration Tests**: API endpoint coverage
- **E2E Tests**: User journey coverage
- **Performance Tests**: Response time and throughput metrics

### **Test Metrics**
- **Test Coverage**: Minimum 90% for core components
- **Test Execution Time**: < 5 minutes for full suite
- **Flaky Test Rate**: < 1% of tests
- **Test Maintenance**: Automated test updates where possible

---

**This comprehensive testing strategy ensures the Dreamsmith Production system is reliable, performant, and maintainable.** 🚀

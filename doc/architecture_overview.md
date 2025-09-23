# Dreamsmith Multi-Agent Architecture

## System Components

### 1. **Tool Server** (`tool_server.py`)
- **Purpose**: Provides API endpoints for agent management
- **Runs on**: `http://localhost:8000`
- **Functions**:
  - `POST /create_agent` - Create specialized agents
  - `POST /ask_agent` - Ask agents questions
  - `GET /agents` - List active agents

### 2. **Expert Orchestrator** (`expert_orchestrator.py`)
- **Purpose**: Monitors main chat and routes messages to experts
- **Functions**:
  - Enable/disable expert mode
  - Route user messages to all active experts
  - Coordinate expert responses back to main chat
  - Manage expert conversation histories

### 3. **OpenWebUI Integration**
- **Purpose**: User interface and main chat
- **Functions**:
  - User interacts with main chat
  - Calls tool server to create agents
  - Expert mode routes messages to orchestrator

## Message Flow

```
User Message → Main Chat → Expert Orchestrator → Tool Server → Expert Agents
                ↑                                                    ↓
                ← Coordinated Response ← Tool Server ← Expert Responses
```

## Token Management Strategy

### Problem: Token Explosion
- If we send full conversation history to each expert, tokens grow exponentially
- 10 messages × 5 experts = 50 API calls with growing context

### Solution: Current Message Only
- Each expert only sees the current user message
- Each expert maintains its own conversation history
- Prevents token explosion while maintaining context

## Example Workflow

### 1. Setup Phase
```python
# Start tool server
python tool_server.py

# Start expert orchestrator  
python expert_orchestrator.py

# Create experts via tool server
POST /create_agent {"agent_name": "Character Creator", "expertise": "..."}
POST /create_agent {"agent_name": "Image Generator", "expertise": "..."}
```

### 2. Expert Mode Activation
```python
# Enable expert mode
orchestrator.enable_expert_mode(
    main_chat_id="chat_123",
    experts=["Character Creator", "Image Generator", "Plot Developer"]
)
```

### 3. Message Processing
```
User: "I want to create a magical forest story"

Expert Orchestrator:
- Routes message to Character Creator
- Routes message to Image Generator  
- Routes message to Plot Developer
- Coordinates responses
- Sends back to main chat

Main Chat: "I've consulted with my team of experts..."
```

## Key Benefits

1. **Token Efficiency**: Only current message sent to experts
2. **Scalable**: Easy to add/remove experts
3. **Reliable**: Simple architecture, less likely to break
4. **Testable**: Each component can be tested independently
5. **Flexible**: LLM can create any experts it wants

## Implementation Steps

1. **Start Tool Server**: `python tool_server.py`
2. **Start Expert Orchestrator**: `python expert_orchestrator.py`
3. **Create Experts**: Via tool server API
4. **Enable Expert Mode**: Route messages to experts
5. **Process Messages**: Orchestrator handles routing and coordination

This architecture gives you a working multi-agent system with minimal complexity!

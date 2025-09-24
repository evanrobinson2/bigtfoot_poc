# Dreamsmith Self-Contained Architecture Specifications

## Overview
Migrate from OpenWebUI dependency to a fully self-contained system with local API completions and conversation storage.

## Core Components

### 1. **Main Chat Server** (`main_chat_server.py`)
- **Port**: 8003 (same as current)
- **Purpose**: Main chat interface and conversation management
- **Features**:
  - WebSocket-based chat interface
  - Conversation storage (memory + disk)
  - Real-time message streaming
  - User session management

### 2. **Conversation Storage System**
- **Memory Storage**: Active conversations in RAM
- **Disk Storage**: Persistent conversation history
- **Format**: JSON files with conversation metadata
- **Structure**:
  ```json
  {
    "conversation_id": "uuid",
    "title": "Chat Title",
    "created_at": "timestamp",
    "updated_at": "timestamp",
    "messages": [
      {
        "id": "message_id",
        "role": "user|assistant",
        "content": "message content",
        "timestamp": "timestamp",
        "metadata": {}
      }
    ]
  }
  ```

### 3. **Local API Integration**
- **Ollama Server**: Configurable via .env
- **Model Selection**: Dynamic model switching
- **Streaming Support**: Real-time response streaming
- **Error Handling**: Graceful fallbacks

### 4. **Summarizer System** (Enhanced)
- **Parallel Processing**: Threaded execution
- **Independent Operation**: No dependency on external filters
- **Output Tiles**: Real-time display of results
- **Configurable**: JSON-based configuration

### 5. **WebSocket Communication**
- **Chat Messages**: Real-time chat updates
- **Summarizer Updates**: Live tile updates
- **System Status**: Connection health

## User Interface Flow

### Main Chat Window
1. **User Input**: Type message in chat input
2. **Message Display**: Show user message immediately
3. **AI Response**: Stream assistant response in real-time
4. **Conversation History**: Maintain scrollable chat history
5. **Save Indicator**: Show when conversation is saved

### Summarizer Tiles
1. **Real-time Updates**: Tiles update as summarizers complete
2. **Status Indicators**: Show processing/complete/error states
3. **Output Display**: Show summarizer results
4. **Configurable**: Enable/disable specific summarizers

## Technical Specifications

### Environment Configuration (.env)
```env
# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:latest
OLLAMA_TIMEOUT=30

# Server Configuration
SERVER_PORT=8003
SERVER_HOST=0.0.0.0

# Storage Configuration
CONVERSATIONS_DIR=./conversations
MAX_CONVERSATION_HISTORY=1000

# Summarizer Configuration
SUMMARIZER_THREADS=4
SUMMARIZER_INTERVAL=20
SUMMARIZER_CONFIG_DIR=./summarizers

# WebSocket Configuration
WS_HEARTBEAT_INTERVAL=30
WS_MAX_CONNECTIONS=100
```

### API Endpoints
```
GET  /api/conversations          # List conversations
POST /api/conversations          # Create new conversation
GET  /api/conversations/{id}     # Get conversation
POST /api/conversations/{id}/messages  # Send message
GET  /api/summarizers           # List summarizers
POST /api/summarizers/{id}/toggle # Enable/disable summarizer
GET  /api/health                # Health check
WS   /ws                        # WebSocket connection
```

### WebSocket Message Types
```json
{
  "type": "chat_message",
  "data": {
    "conversation_id": "uuid",
    "message": "content",
    "role": "user|assistant",
    "timestamp": "iso_timestamp"
  }
}

{
  "type": "summarizer_update",
  "data": {
    "summarizer_id": "id",
    "status": "processing|complete|error",
    "output": "result",
    "timestamp": "iso_timestamp"
  }
}

{
  "type": "system_status",
  "data": {
    "status": "healthy|degraded|error",
    "active_summarizers": 3,
    "active_conversations": 1
  }
}
```

## Migration Plan

### Phase 1: Core Infrastructure
1. Create .env configuration
2. Implement conversation storage system
3. Set up local API integration
4. Create basic WebSocket server

### Phase 2: Chat Interface
1. Build main chat UI
2. Implement message streaming
3. Add conversation management
4. Create user session handling

### Phase 3: Summarizer Integration
1. Migrate summarizer system
2. Implement parallel processing
3. Create tile display system
4. Add real-time updates

### Phase 4: Testing & Polish
1. End-to-end testing
2. Performance optimization
3. Error handling improvements
4. Documentation updates

## Benefits of New Architecture

### Independence
- No external dependencies (OpenWebUI)
- Self-contained conversation management
- Configurable model selection

### Performance
- Direct API calls (no proxy overhead)
- Optimized conversation storage
- Efficient parallel processing

### Flexibility
- Easy model switching
- Configurable summarizers
- Extensible architecture

### Reliability
- No external service dependencies
- Local conversation storage
- Graceful error handling

## File Structure
```
src/dreamsmith_standalone/
├── main_chat_server.py      # Main server
├── conversation_manager.py   # Conversation storage
├── ollama_client.py         # Local API integration
├── summarizer_system.py     # Summarizer management
├── websocket_handler.py     # WebSocket management
├── config/
│   ├── .env                 # Environment configuration
│   └── summarizers/         # Summarizer configs
├── storage/
│   └── conversations/       # Conversation files
├── static/
│   ├── index.html          # Main chat UI
│   ├── style.css           # Styling
│   └── app.js              # Frontend logic
└── templates/
    └── whiteboard.html     # Summarizer tiles
```

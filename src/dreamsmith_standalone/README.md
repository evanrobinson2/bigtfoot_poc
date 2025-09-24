# Dreamsmith Standalone

A self-contained AI chat system with real-time summarizer agents, built without external dependencies like OpenWebUI.

## 🎯 Overview

Dreamsmith Standalone is a complete chat application that:
- Provides a beautiful web-based chat interface
- Stores conversations in memory and on disk
- Runs parallel summarizer agents that process conversations in real-time
- Uses local Ollama models for AI completions
- Updates summarizer tiles in real-time via WebSocket

## 🚀 Quick Start

### Prerequisites

1. **Python 3.9+** with virtual environment
2. **Ollama** running locally with at least one model
3. **Required Python packages**: `fastapi`, `uvicorn`, `aiohttp`

### Installation

```bash
# Navigate to the standalone directory
cd src/dreamsmith_standalone

# Make the startup script executable
chmod +x start_standalone.sh

# Start the system
./start_standalone.sh
```

The startup script will:
- ✅ Activate the virtual environment
- ✅ Check and install dependencies
- ✅ Verify Ollama connection
- ✅ Create necessary directories
- ✅ Start the server

### Access the Interface

Open your browser to: **http://localhost:8003**

## 🏗️ Architecture

### Core Components

1. **Main Chat Server** (`main_chat_server.py`)
   - FastAPI web server
   - WebSocket handling
   - API endpoints
   - Static file serving

2. **Conversation Manager** (`conversation_manager.py`)
   - In-memory conversation storage
   - Disk persistence
   - Message management
   - Auto-save functionality

3. **Ollama Client** (`ollama_client.py`)
   - Local API integration
   - Streaming completions
   - Model management
   - Health checking

4. **Summarizer System** (`summarizer_system.py`)
   - Parallel agent processing
   - Configurable summarizers
   - Real-time updates
   - Independent operation

### Data Flow

```
User Input → Chat Interface → Conversation Storage → Ollama API
     ↓
Summarizer Agents ← Conversation History ← Memory/Disk Storage
     ↓
Real-time Updates → WebSocket → UI Tiles
```

## ⚙️ Configuration

### Environment Variables

Edit `config.env` to customize:

```env
# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:latest
OLLAMA_TIMEOUT=30

# Server Configuration
SERVER_PORT=8003
SERVER_HOST=0.0.0.0

# Storage Configuration
CONVERSATIONS_DIR=./storage/conversations
MAX_CONVERSATION_HISTORY=1000

# Summarizer Configuration
SUMMARIZER_THREADS=4
SUMMARIZER_INTERVAL=20
```

### Summarizer Configuration

Summarizers are configured in `config/summarizers/*.json`:

```json
{
  "summarizer_id": "color_extractor",
  "enabled": true,
  "schedule_seconds": 20,
  "system_prompt": "Extract the user's favorite color from the conversation...",
  "model": "llama3.2:latest",
  "inject_output": true,
  "max_tokens": 100,
  "temperature": 0.3
}
```

## 📡 API Endpoints

### REST API

- `GET /api/health` - System health check
- `GET /api/conversations` - List conversations
- `POST /api/conversations` - Create conversation
- `GET /api/conversations/{id}` - Get conversation
- `POST /api/conversations/{id}/messages` - Send message
- `GET /api/summarizers` - List summarizers
- `POST /api/summarizers/{id}/toggle` - Toggle summarizer

### WebSocket

- `WS /ws` - Real-time updates
  - `chat_message` - New chat messages
  - `summarizer_update` - Summarizer results
  - `system_status` - System status

## 🎨 User Interface

### Chat Panel
- **Real-time messaging** with streaming responses
- **Conversation history** with scrollable chat
- **Typing indicators** for AI responses
- **Message persistence** across sessions

### Summarizer Tiles
- **Real-time updates** as agents complete
- **Status indicators** (Ready/Processing/Complete/Error)
- **Output display** with agent results
- **Visual feedback** with color-coded states

## 🔧 Development

### Project Structure

```
src/dreamsmith_standalone/
├── main_chat_server.py      # Main FastAPI server
├── conversation_manager.py   # Conversation storage
├── ollama_client.py         # Ollama API integration
├── summarizer_system.py     # Summarizer management
├── config.env              # Environment configuration
├── start_standalone.sh     # Startup script
├── static/
│   └── index.html          # Chat interface
├── config/
│   └── summarizers/        # Summarizer configs
├── storage/
│   └── conversations/      # Conversation files
└── logs/                   # Log files
```

### Adding New Summarizers

1. Create a new JSON config in `config/summarizers/`:

```json
{
  "summarizer_id": "my_analyzer",
  "enabled": true,
  "schedule_seconds": 30,
  "system_prompt": "Analyze the conversation for...",
  "model": "llama3.2:latest",
  "inject_output": true,
  "max_tokens": 200,
  "temperature": 0.5
}
```

2. Restart the server - the new summarizer will be automatically loaded

### Customizing the UI

Edit `static/index.html` to modify:
- Chat interface styling
- Summarizer tile layout
- WebSocket message handling
- User experience features

## 🐛 Troubleshooting

### Common Issues

**Ollama Connection Failed**
```bash
# Check if Ollama is running
ollama serve

# Verify models are available
ollama list

# Test connection
curl http://localhost:11434/api/tags
```

**Port Already in Use**
```bash
# Change port in config.env
SERVER_PORT=8004

# Or kill existing process
lsof -ti:8003 | xargs kill
```

**Missing Dependencies**
```bash
# Install required packages
pip install fastapi uvicorn aiohttp

# Or use the startup script which handles this
./start_standalone.sh
```

**WebSocket Connection Issues**
- Check browser console for errors
- Verify server is running on correct port
- Ensure no firewall blocking WebSocket connections

### Logs

Check the console output for detailed logging:
- `INFO` - Normal operation
- `ERROR` - Issues requiring attention
- `DEBUG` - Detailed debugging information

## 🔄 Migration from OpenWebUI

This standalone version replaces the previous OpenWebUI-dependent system:

### What Changed
- ❌ **Removed**: OpenWebUI dependency
- ❌ **Removed**: External conversation management
- ❌ **Removed**: Filter-based context injection
- ✅ **Added**: Self-contained conversation storage
- ✅ **Added**: Direct Ollama integration
- ✅ **Added**: Independent summarizer processing
- ✅ **Added**: Real-time WebSocket updates

### Benefits
- **Independence**: No external service dependencies
- **Performance**: Direct API calls, no proxy overhead
- **Flexibility**: Easy model switching and configuration
- **Reliability**: Local storage, graceful error handling

## 📈 Performance

### Optimization Tips

1. **Model Selection**: Use smaller models for summarizers
2. **Threading**: Adjust `SUMMARIZER_THREADS` based on CPU cores
3. **Storage**: Monitor disk usage for conversation files
4. **Memory**: Limit `MAX_CONVERSATION_HISTORY` for large deployments

### Monitoring

- **Health Check**: `GET /api/health`
- **System Status**: WebSocket `system_status` messages
- **Logs**: Console output and log files
- **Storage**: Check `storage/conversations/` directory

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is part of the Dreamsmith system. See the main project for licensing information.

---

**Need Help?** Check the troubleshooting section or create an issue in the repository.

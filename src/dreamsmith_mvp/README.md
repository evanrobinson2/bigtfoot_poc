# Dreamsmith MVP

Minimal headless agent management system for OpenWebUI.

## Architecture

- **Single FastAPI server** (port 8003) manages all agents
- **JSON config files** in `agents/` folder define agents
- **OpenWebUI filter** injects agent context into prompts
- **5-second processing cycle** for real-time updates

## Quick Start

1. **Start the server:**
   ```bash
   cd src/dreamsmith_mvp
   python dreamsmith_server.py
   ```

2. **Add the filter to OpenWebUI:**
   - Copy `my-filters/dreamsmith_context_filter.py` to OpenWebUI
   - Enable it in Admin Panel → Functions

3. **Add agents:**
   - Drop JSON configs in `agents/` folder
   - Server auto-loads them every 5 seconds

## Agent Config Format

```json
{
  "agent_id": "summarizer",
  "enabled": true,
  "schedule_seconds": 5,
  "system_prompt": "You are a conversation summarizer...",
  "model": "llama3.2:latest",
  "inject_output": true
}
```

## API Endpoints

- `GET /health` - Health check
- `GET /context` - Get agent context for injection
- `GET /agents` - List loaded agents
- `POST /agents/trigger` - Manually trigger all agents

## How It Works

1. **Server scans** `agents/` folder every 5 seconds
2. **Gets conversation** from OpenWebUI main chat
3. **Processes each agent** with their system prompt
4. **Stores results** in memory
5. **Filter injects** context into user prompts
6. **User sees** enhanced responses with agent insights

## Adding New Agents

Just drop a JSON file in `agents/` folder:

```json
{
  "agent_id": "character_analyzer",
  "enabled": true,
  "schedule_seconds": 10,
  "system_prompt": "Analyze the characters in this conversation...",
  "model": "llama3.2:latest",
  "inject_output": true
}
```

The server will automatically load and start processing it!




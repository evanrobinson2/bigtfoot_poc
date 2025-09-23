# Dreamsmith MVP Filters

This directory contains the OpenWebUI filter needed for the Dreamsmith MVP system.

## 📁 Files

- **`dreamsmith_context_filter.py`** - Injects agent context into system prompts

## 🎯 What This Filter Does

The `dreamsmith_context_filter.py` filter:
1. **Calls the MVP server** at `http://host.docker.internal:8003/api/context`
2. **Gets latest agent outputs** from all enabled agents
3. **Injects context** into system prompts as `[Agent Context]` blocks
4. **Updates automatically** every time you send a message

## 🚀 How to Set Up in OpenWebUI GUI

### Step 1: Copy the Filter File

Copy the filter file to OpenWebUI's functions directory:

```bash
# If using Docker (recommended)
docker cp dreamsmith_context_filter.py openwebui:/app/backend/data/functions/

# Or if you have direct access to the container
cp dreamsmith_context_filter.py /path/to/openwebui/backend/data/functions/
```

### Step 2: Enable in OpenWebUI GUI

1. **Open OpenWebUI** in your browser (usually `http://localhost:3000`)

2. **Navigate to Functions**:
   - Click **Workspace** in the left sidebar
   - Click **Functions** in the workspace menu

3. **Find the Filter**:
   - Look for `dreamsmith_context_filter` in the list
   - It should appear as a toggleable function

4. **Enable the Filter**:
   - Toggle the switch **ON** for `dreamsmith_context_filter`
   - The filter will now be active

### Step 3: Verify Setup

1. **Start the MVP server**:
   ```bash
   cd src/dreamsmith_mvp
   python dreamsmith_server.py
   ```

2. **Check the whiteboard**:
   - Open `http://localhost:8003/whiteboard`
   - You should see agents updating in real-time

3. **Test in a chat**:
   - Start a new conversation in OpenWebUI
   - Send a message
   - The system prompt should now include `[Agent Context]` blocks with agent outputs

## 🔧 Configuration

### Filter Settings

The filter has these configurable settings:

- **`dreamsmith_url`**: URL of the MVP server context endpoint
  - Default: `http://host.docker.internal:8003/api/context`
  - Change this if your MVP server runs on a different port/host

### MVP Server Settings

In `dreamsmith_server.py`, you can configure:

- **`OPENWEBUI_URL`**: URL of your OpenWebUI instance
- **`API_KEY`**: Your OpenWebUI API key
- **`MAIN_CHAT_ID`**: Chat ID to monitor for agent processing

## 🎨 How It Works

```
User sends message in OpenWebUI
    ↓
dreamsmith_context_filter.py intercepts
    ↓
Calls MVP server: GET /api/context
    ↓
MVP server returns latest agent outputs
    ↓
Filter injects context into system prompt
    ↓
OpenWebUI processes with enhanced context
    ↓
User sees response with agent insights
```

## 🐛 Troubleshooting

### Filter Not Appearing

- **Check file location**: Ensure `dreamsmith_context_filter.py` is in `/app/backend/data/functions/`
- **Restart OpenWebUI**: Sometimes requires a restart to detect new filters
- **Check logs**: Look for filter loading errors in OpenWebUI logs

### Filter Not Working

- **Check MVP server**: Ensure `dreamsmith_server.py` is running on port 8003
- **Check URL**: Verify the `dreamsmith_url` setting points to the correct endpoint
- **Check agents**: Ensure you have agents configured in the `agents/` folder
- **Check whiteboard**: Open `http://localhost:8003/whiteboard` to see if agents are processing

### Context Not Injecting

- **Check API endpoint**: Visit `http://localhost:8003/api/context` directly
- **Check agent configs**: Ensure agents have `"inject_output": true`
- **Check conversation**: Ensure there's conversation data for agents to process

## 📊 Monitoring

- **Whiteboard**: `http://localhost:8003/whiteboard` - Real-time agent outputs
- **Health check**: `http://localhost:8003/health` - Server status
- **Agent list**: `http://localhost:8003/agents` - List of loaded agents

## 🔄 Updates

When you update the filter:
1. Copy the new version to OpenWebUI's functions directory
2. Restart OpenWebUI or wait for auto-reload
3. The filter will automatically use the new version

## 📝 Example Agent Config

For agents to contribute to context, ensure they have `"inject_output": true`:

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

## 🎯 Next Steps

1. **Add more agents** to the `agents/` folder
2. **Customize system prompts** for different agent behaviors
3. **Monitor the whiteboard** to see agents working in real-time
4. **Experiment with different models** for different agent types


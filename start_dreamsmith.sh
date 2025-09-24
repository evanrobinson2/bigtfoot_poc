#!/bin/bash

echo "🚀 Starting Dreamsmith Multi-Agent System (OpenWebUI Version)..."
echo "   This version requires OpenWebUI and Docker"
echo "   For the standalone version, use: ./start_standalone.sh"
echo ""

# Start OpenWebUI Docker container
echo "🐳 Starting OpenWebUI Docker container..."
docker-compose up -d

# Wait for OpenWebUI to be ready
echo "⏳ Waiting for OpenWebUI to be ready..."
sleep 5

# Check if OpenWebUI is running
if ! curl -s http://localhost:3000 > /dev/null; then
    echo "❌ OpenWebUI failed to start. Check Docker logs:"
    echo "docker-compose logs openwebui"
    exit 1
fi

echo "✅ OpenWebUI is running at http://localhost:3000"

# Start the OpenWebUI Tool (what GPT calls) - if it exists
if [ -f "src/simple_openwebui_tool.py" ]; then
    echo "📱 Starting OpenWebUI Tool Server..."
    cd src
    python3 simple_openwebui_tool.py &
    TOOL_PID=$!
    cd ..
else
    echo "⚠️  OpenWebUI Tool Server not found - skipping"
    TOOL_PID=""
fi

# Start the Chat Orchestrator (monitors and routes messages) - if it exists
if [ -f "src/chat_orchestrator.py" ]; then
    echo "🎭 Starting Chat Orchestrator..."
    cd src
    python3 chat_orchestrator.py &
    ORCHESTRATOR_PID=$!
    cd ..
else
    echo "⚠️  Chat Orchestrator not found - skipping"
    ORCHESTRATOR_PID=""
fi

# Start the Dreamsmith MVP Server (agent management + whiteboard)
echo "🎨 Starting Dreamsmith MVP Server..."
echo "⚠️  Note: You need to provide a chat ID to monitor a specific conversation"
echo "   Example: ./start_dreamsmith.sh --chat-id 304e6635-bb88-48fa-8baa-0ab2b16773cc"
echo "   Or run in standalone mode: ./start_dreamsmith.sh --no-conversation-mode"
echo ""

# Check if chat-id is provided or if running in no-conversation mode
HAS_CHAT_ID=false
HAS_NO_CONVERSATION_MODE=false

for arg in "$@"; do
    if [[ "$arg" == "--chat-id" ]]; then
        HAS_CHAT_ID=true
    elif [[ "$arg" == "--no-conversation-mode" ]]; then
        HAS_NO_CONVERSATION_MODE=true
    fi
done

if [ "$HAS_CHAT_ID" = false ] && [ "$HAS_NO_CONVERSATION_MODE" = false ]; then
    echo "❌ Error: Either --chat-id or --no-conversation-mode is required"
    echo ""
    echo "Usage: $0 [options]"
    echo ""
    echo "Examples:"
    echo "  $0 --chat-id 304e6635-bb88-48fa-8baa-0ab2b16773cc"
    echo "  $0 --chat-id 304e6635-bb88-48fa-8baa-0ab2b16773cc --port 8004"
    echo "  $0 --no-conversation-mode"
    echo ""
    echo "Options:"
    echo "  --chat-id ID            OpenWebUI chat ID to monitor (required unless using --no-conversation-mode)"
    echo "  --openwebui-url URL     OpenWebUI server URL (default: http://localhost:3000)"
    echo "  --api-key KEY           OpenWebUI API key"
    echo "  --port PORT             Server port (default: 8003)"
    echo "  --agents-folder FOLDER  Folder containing agent configs (default: agents)"
    echo "  --no-conversation-mode  Run in standby mode without monitoring any conversation"
    echo ""
    echo "To get a chat ID:"
    echo "  1. Open OpenWebUI in your browser"
    echo "  2. Start a conversation"
    echo "  3. Look at the URL - the chat ID is the long string after /chat/"
    echo "  4. Example: http://localhost:3000/chat/304e6635-bb88-48fa-8baa-0ab2b16773cc"
    echo "     Chat ID: 304e6635-bb88-48fa-8baa-0ab2b16773cc"
    exit 1
fi

cd src/dreamsmith_mvp
python3 dreamsmith_server.py "$@" &
MVP_PID=$!
cd ../..

echo "✅ Dreamsmith system started!"
echo "🌐 OpenWebUI: http://localhost:3000"
echo "📱 OpenWebUI Tool: http://localhost:8000"
echo "🎭 Chat Orchestrator: http://localhost:8002"
echo "🎨 Dreamsmith MVP: http://localhost:8003"
echo "🎨 Whiteboard: http://localhost:8003/whiteboard"
echo ""
echo "To stop the system:"
if [ -n "$TOOL_PID" ] && [ -n "$ORCHESTRATOR_PID" ]; then
    echo "kill $TOOL_PID $ORCHESTRATOR_PID $MVP_PID && docker-compose down"
elif [ -n "$TOOL_PID" ]; then
    echo "kill $TOOL_PID $MVP_PID && docker-compose down"
elif [ -n "$ORCHESTRATOR_PID" ]; then
    echo "kill $ORCHESTRATOR_PID $MVP_PID && docker-compose down"
else
    echo "kill $MVP_PID && docker-compose down"
fi

# Wait for both processes
wait
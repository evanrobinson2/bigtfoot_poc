#!/bin/bash

echo "🚀 Starting Dreamsmith MVP Server"
echo ""

# Check if chat-id is provided
if [ -z "$1" ]; then
    echo "❌ Error: Chat ID is required"
    echo ""
    echo "Usage: $0 <chat-id> [options]"
    echo ""
    echo "Examples:"
    echo "  $0 304e6635-bb88-48fa-8baa-0ab2b16773cc"
    echo "  $0 304e6635-bb88-48fa-8baa-0ab2b16773cc --port 8004"
    echo "  $0 304e6635-bb88-48fa-8baa-0ab2b16773cc --no-conversation-mode"
    echo ""
    echo "Options:"
    echo "  --openwebui-url URL    OpenWebUI server URL (default: http://localhost:3000)"
    echo "  --api-key KEY          OpenWebUI API key"
    echo "  --port PORT            Server port (default: 8003)"
    echo "  --agents-folder FOLDER Folder containing agent configs (default: agents)"
    echo "  --no-conversation-mode Run in standby mode without monitoring any conversation"
    echo ""
    echo "To get a chat ID:"
    echo "  1. Open OpenWebUI in your browser"
    echo "  2. Start a conversation"
    echo "  3. Look at the URL - the chat ID is the long string after /chat/"
    echo "  4. Example: http://localhost:3000/chat/304e6635-bb88-48fa-8baa-0ab2b16773cc"
    echo "     Chat ID: 304e6635-bb88-48fa-8baa-0ab2b16773cc"
    exit 1
fi

CHAT_ID="$1"
shift  # Remove first argument, pass rest to python

echo "💬 Chat ID: $CHAT_ID"
echo "🎨 Whiteboard will be available at: http://localhost:8003/whiteboard"
echo ""

# Start the server
python3 dreamsmith_server.py --chat-id "$CHAT_ID" "$@"


# OpenWebUI Conversation Management - Complete Guide

## Overview

This document explains the proper way to use OpenWebUI's completions API to control user actions and ensure conversation persistence. The Dreamsmith MVP now implements a complete proxy pattern that allows your frontend to seamlessly interact with OpenWebUI while maintaining full conversation history.

## Key Concepts

### The Problem We Solved

Previously, the Dreamsmith server was calling OpenWebUI's completion API without proper conversation management, which meant:

1. **No Conversation Persistence**: Assistant responses weren't attached to specific conversations
2. **Missing User Messages**: User input wasn't being recorded in OpenWebUI's conversation history
3. **Filter Integration Issues**: The context filter couldn't see newly added messages
4. **UI Sync Problems**: OpenWebUI's UI wouldn't show the complete conversation history

### The Solution: Proper Conversation Management

The improved implementation follows this 6-step pattern:

1. **Ensure Conversation Exists** - Create or retrieve the conversation
2. **Append User Message** - Add the user's input to OpenWebUI's conversation
3. **Get Conversation Context** - Retrieve full message history
4. **Call Completion API** - Use `conversation_id` parameter for proper attachment
5. **Stream Response** - Forward chunks while OpenWebUI persists the assistant message
6. **Verify Persistence** - Confirm the assistant message was saved

## API Endpoints

### 1. Create New Conversation

```http
POST /chat/create
Content-Type: application/json

{
  "title": "My Dreamsmith Chat",
  "user_id": "optional_user_id"
}
```

**Response:**
```json
{
  "chat_id": "conv_12345",
  "title": "My Dreamsmith Chat",
  "status": "created"
}
```

### 2. Send Message with Streaming

```http
POST /chat/{chat_id}/send
Content-Type: application/json

{
  "message": "Hello, I want to create a story",
  "user_id": "dreamsmith_user"
}
```

**Response:**
```json
{
  "response": "I'd be happy to help you create a story! What kind of story are you thinking about?",
  "conversation_id": "conv_12345",
  "message_persisted": true
}
```

### 3. Get Conversation Messages

```http
GET /chat/{chat_id}/messages
```

**Response:**
```json
{
  "messages": [
    {
      "role": "user",
      "content": "Hello, I want to create a story",
      "timestamp": 1703123456.789
    },
    {
      "role": "assistant", 
      "content": "I'd be happy to help you create a story! What kind of story are you thinking about?",
      "timestamp": 1703123457.123
    }
  ]
}
```

## Implementation Details

### Conversation Management Functions

#### `ensure_conversation_exists(chat_id: str) -> str`
- Checks if conversation exists in OpenWebUI
- Creates new conversation if it doesn't exist
- Returns the conversation ID for use in subsequent calls

#### `append_user_message_to_conversation(chat_id: str, user_id: str, message: str)`
- Adds the user's message to OpenWebUI's conversation
- Uses proper message format with role, content, user, and timestamp
- Ensures the message is visible to filters and other OpenWebUI components

#### `verify_assistant_message_persisted(chat_id: str) -> bool`
- Checks that the assistant response was properly saved
- Verifies the last message in the conversation is from the assistant
- Provides confirmation that the conversation is complete

### Key Implementation Changes

#### 1. Conversation ID Parameter
```python
completion_payload = {
    "model": "llama3.2:latest",
    "conversation_id": conversation_id,  # This is the key addition!
    "messages": existing_messages,
    "stream": True,
    "temperature": 0.7
}
```

#### 2. Proper Message Persistence
```python
# Append user message BEFORE calling completion
await append_user_message_to_conversation(conversation_id, user_id, message)

# Then call completion with conversation_id
response = requests.post(
    f"{OPENWEBUI_URL}/api/v1/chat/completions",
    headers=headers,
    json=completion_payload,
    stream=True
)
```

#### 3. Finish Detection
```python
# Check for finish reason in streaming response
if "finish_reason" in data.get("choices", [{}])[0]:
    finished = True
```

## Filter Integration

The improved implementation ensures that your context filter (`dreamsmith_context_filter.py`) works correctly:

1. **User message is appended first** - Filter can see the new user input
2. **Completion API is called with conversation_id** - Filter runs with full context
3. **Assistant response is persisted** - Complete conversation is available for future filters

### Filter Execution Order
```
User sends message → Append to OpenWebUI → Call completion API → Filter runs → Model responds → Assistant message persisted
```

## WebSocket Streaming

The server broadcasts streaming updates to connected WebSocket clients:

```python
await broadcast_to_websockets({
    "type": "chat_streaming",
    "content": content,
    "timestamp": time.time(),
    "conversation_id": conversation_id
})
```

### WebSocket Connection
```javascript
const ws = new WebSocket('ws://localhost:8003/ws');
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'chat_streaming') {
        // Update UI with streaming content
        updateChatUI(data.content);
    }
};
```

## Testing the Implementation

### 1. Start the Dreamsmith Server
```bash
cd src/dreamsmith_mvp
python dreamsmith_server.py --chat-id test_chat_123
```

### 2. Run the Example Client
```bash
python example_client.py
```

### 3. Verify in OpenWebUI
- Open OpenWebUI in your browser
- Look for the conversation with ID `test_chat_123`
- Verify it shows the complete message history

### 4. Test WebSocket Streaming
```bash
python example_client.py websocket
```

## Error Handling

The implementation includes comprehensive error handling:

- **Conversation Creation Failures**: Graceful fallback to existing chat ID
- **Message Append Failures**: Logged but doesn't stop completion
- **Streaming Interruptions**: Proper cleanup and error reporting
- **Persistence Verification**: Confirms messages were saved correctly

## Best Practices

### 1. Always Use Conversation ID
Never call the completion API without a `conversation_id` parameter.

### 2. Append User Messages First
Always append the user message to OpenWebUI before calling the completion API.

### 3. Verify Persistence
Check that assistant messages are properly saved after streaming completes.

### 4. Handle Streaming Properly
- Watch for `finish_reason` in streaming responses
- Handle `[DONE]` sentinel properly
- Clean up resources on errors

### 5. Use Consistent User IDs
Use the same `user_id` for all messages in a conversation to maintain proper attribution.

## Troubleshooting

### Conversation Not Appearing in OpenWebUI UI
- Check that `conversation_id` is being passed to completion API
- Verify user message was appended before completion call
- Confirm assistant message persistence verification passed

### Filter Not Getting New Messages
- Ensure user message is appended before completion API call
- Check that conversation_id is included in completion request
- Verify filter is enabled in OpenWebUI

### Streaming Not Working
- Check WebSocket connection is established
- Verify server is broadcasting streaming updates
- Confirm client is handling WebSocket messages correctly

### Messages Not Persisting
- Check OpenWebUI API key permissions
- Verify conversation exists before appending messages
- Confirm completion API response includes conversation_id

## Migration from Old Implementation

If you're upgrading from the previous implementation:

1. **Update API calls** to include `conversation_id` parameter
2. **Add user message persistence** before completion calls
3. **Implement finish detection** in streaming responses
4. **Add persistence verification** after completion
5. **Update WebSocket handling** to include conversation_id

The new implementation is backward compatible, but you'll get the full benefits only by using the new conversation management functions.

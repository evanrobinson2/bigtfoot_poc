# Dreamsmith Production API Specification

## 🎯 **API Overview**

The Dreamsmith Production API provides a comprehensive RESTful interface for multi-user conversation summarization and management. The API is built with FastAPI and follows OpenAPI 3.0 standards.

## 🔗 **Base URLs**

- **Production**: `https://api.dreamsmith.ai/v1`
- **Staging**: `https://staging-api.dreamsmith.ai/v1`
- **Development**: `http://localhost:8000/v1`

## 🔐 **Authentication**

All API endpoints require authentication using Bearer tokens in the Authorization header:

```http
Authorization: Bearer <jwt_token>
```

### **Token Format**
- **Type**: JWT (JSON Web Token)
- **Algorithm**: HS256
- **Expiration**: 24 hours
- **Refresh**: Available via `/auth/refresh`

## 📚 **API Endpoints**

### **Authentication Endpoints**

#### **POST** `/auth/register`
Register a new user account.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "secure_password",
  "name": "John Doe",
  "organization_id": "optional_org_id"
}
```

**Response:**
```json
{
  "user_id": "uuid",
  "email": "user@example.com",
  "name": "John Doe",
  "organization_id": "uuid",
  "role": "member",
  "created_at": "2025-01-01T00:00:00Z"
}
```

#### **POST** `/auth/login`
Authenticate user and receive JWT token.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "secure_password"
}
```

**Response:**
```json
{
  "access_token": "jwt_token",
  "refresh_token": "refresh_token",
  "token_type": "bearer",
  "expires_in": 86400,
  "user": {
    "user_id": "uuid",
    "email": "user@example.com",
    "name": "John Doe",
    "organization_id": "uuid",
    "role": "member"
  },
  "organization": {
    "org_id": "uuid",
    "name": "Organization Name",
    "subscription_tier": "pro",
    "max_users": 10,
    "max_conversations": 100,
    "max_summarizers": 10
  }
}
```

#### **POST** `/auth/logout`
Logout user and invalidate token.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "message": "Successfully logged out"
}
```

#### **POST** `/auth/refresh`
Refresh expired JWT token.

**Request Body:**
```json
{
  "refresh_token": "refresh_token"
}
```

**Response:**
```json
{
  "access_token": "new_jwt_token",
  "token_type": "bearer",
  "expires_in": 86400
}
```

### **User Management Endpoints**

#### **GET** `/users/me`
Get current user information.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "user_id": "uuid",
  "email": "user@example.com",
  "name": "John Doe",
  "organization_id": "uuid",
  "role": "member",
  "created_at": "2025-01-01T00:00:00Z",
  "last_login": "2025-01-01T12:00:00Z"
}
```

#### **PUT** `/users/me`
Update current user information.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Request Body:**
```json
{
  "name": "John Updated",
  "email": "newemail@example.com"
}
```

**Response:**
```json
{
  "user_id": "uuid",
  "email": "newemail@example.com",
  "name": "John Updated",
  "organization_id": "uuid",
  "role": "member",
  "updated_at": "2025-01-01T12:00:00Z"
}
```

### **Organization Management Endpoints**

#### **GET** `/organizations`
List organizations accessible to current user.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "organizations": [
    {
      "org_id": "uuid",
      "name": "Organization Name",
      "subscription_tier": "pro",
      "max_users": 10,
      "max_conversations": 100,
      "max_summarizers": 10,
      "created_at": "2025-01-01T00:00:00Z"
    }
  ]
}
```

#### **POST** `/organizations`
Create a new organization.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Request Body:**
```json
{
  "name": "New Organization",
  "subscription_tier": "free"
}
```

**Response:**
```json
{
  "org_id": "uuid",
  "name": "New Organization",
  "subscription_tier": "free",
  "max_users": 1,
  "max_conversations": 10,
  "max_summarizers": 3,
  "created_at": "2025-01-01T00:00:00Z"
}
```

#### **GET** `/organizations/{org_id}/usage`
Get organization usage statistics.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "organization_id": "uuid",
  "subscription_tier": "pro",
  "usage": {
    "users": {
      "current": 5,
      "limit": 10
    },
    "conversations": {
      "current": 25,
      "limit": 100
    },
    "summarizers": {
      "current": 7,
      "limit": 10
    }
  },
  "billing_period": {
    "start": "2025-01-01T00:00:00Z",
    "end": "2025-02-01T00:00:00Z"
  }
}
```

#### **POST** `/organizations/{org_id}/upgrade`
Upgrade organization subscription tier.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Request Body:**
```json
{
  "new_tier": "enterprise"
}
```

**Response:**
```json
{
  "org_id": "uuid",
  "name": "Organization Name",
  "subscription_tier": "enterprise",
  "max_users": -1,
  "max_conversations": -1,
  "max_summarizers": -1,
  "upgraded_at": "2025-01-01T12:00:00Z"
}
```

### **Conversation Management Endpoints**

#### **GET** `/conversations`
List conversations for current user's organization.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Query Parameters:**
- `limit` (optional): Number of conversations to return (default: 20)
- `offset` (optional): Number of conversations to skip (default: 0)
- `search` (optional): Search term for conversation titles

**Response:**
```json
{
  "conversations": [
    {
      "id": "uuid",
      "title": "Conversation Title",
      "created_at": "2025-01-01T00:00:00Z",
      "updated_at": "2025-01-01T12:00:00Z",
      "message_count": 15,
      "last_message": "Last message content..."
    }
  ],
  "total": 50,
  "limit": 20,
  "offset": 0
}
```

#### **POST** `/conversations`
Create a new conversation.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Request Body:**
```json
{
  "title": "New Conversation"
}
```

**Response:**
```json
{
  "id": "uuid",
  "title": "New Conversation",
  "created_at": "2025-01-01T00:00:00Z",
  "updated_at": "2025-01-01T00:00:00Z",
  "message_count": 0,
  "last_message": null
}
```

#### **GET** `/conversations/{conversation_id}`
Get conversation details and messages.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "id": "uuid",
  "title": "Conversation Title",
  "created_at": "2025-01-01T00:00:00Z",
  "updated_at": "2025-01-01T12:00:00Z",
  "messages": [
    {
      "id": "uuid",
      "role": "user",
      "content": "User message content",
      "timestamp": "2025-01-01T00:00:00Z"
    },
    {
      "id": "uuid",
      "role": "assistant",
      "content": "Assistant response content",
      "timestamp": "2025-01-01T00:01:00Z",
      "system_prompt_context": {
        "summarizers": {
          "next_question_suggester": "Next question: What would you like to explore next?",
          "overall_conversation_summarizer": "Overall conversation: Discussion about AI and machine learning..."
        }
      }
    }
  ]
}
```

#### **POST** `/conversations/{conversation_id}/messages`
Send a message to a conversation.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Request Body:**
```json
{
  "content": "User message content"
}
```

**Response:**
```json
{
  "user_message": {
    "id": "uuid",
    "role": "user",
    "content": "User message content",
    "timestamp": "2025-01-01T00:00:00Z"
  },
  "assistant_message": {
    "id": "uuid",
    "role": "assistant",
    "content": "Assistant response content",
    "timestamp": "2025-01-01T00:01:00Z",
    "system_prompt_context": {
      "summarizers": {
        "next_question_suggester": "Next question: What would you like to explore next?",
        "overall_conversation_summarizer": "Overall conversation: Discussion about AI and machine learning..."
      }
    }
  }
}
```

#### **DELETE** `/conversations/{conversation_id}`
Delete a conversation.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "message": "Conversation deleted successfully"
}
```

### **Summarizer Management Endpoints**

#### **GET** `/summarizers`
List available summarizers for current user's organization.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "summarizers": [
    {
      "id": "next_question_suggester",
      "name": "Next Question Suggester",
      "enabled": true,
      "system_prompt": "You are a helpful assistant focused on suggesting the next question...",
      "model": "llama3.2:latest",
      "max_tokens": 150,
      "temperature": 0.7,
      "schedule": "on_message",
      "inject_output": true,
      "last_output": "Next question: What would you like to explore next?",
      "created_at": "2025-01-01T00:00:00Z",
      "updated_at": "2025-01-01T12:00:00Z"
    }
  ]
}
```

#### **POST** `/summarizers`
Create a new summarizer.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Request Body:**
```json
{
  "id": "custom_summarizer",
  "name": "Custom Summarizer",
  "system_prompt": "You are a custom summarizer...",
  "model": "llama3.2:latest",
  "max_tokens": 200,
  "temperature": 0.5,
  "schedule": "on_message",
  "inject_output": true,
  "enabled": true
}
```

**Response:**
```json
{
  "id": "custom_summarizer",
  "name": "Custom Summarizer",
  "enabled": true,
  "system_prompt": "You are a custom summarizer...",
  "model": "llama3.2:latest",
  "max_tokens": 200,
  "temperature": 0.5,
  "schedule": "on_message",
  "inject_output": true,
  "created_at": "2025-01-01T00:00:00Z"
}
```

#### **PUT** `/summarizers/{summarizer_id}`
Update a summarizer.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Request Body:**
```json
{
  "name": "Updated Summarizer Name",
  "system_prompt": "Updated system prompt...",
  "enabled": false
}
```

**Response:**
```json
{
  "id": "custom_summarizer",
  "name": "Updated Summarizer Name",
  "enabled": false,
  "system_prompt": "Updated system prompt...",
  "model": "llama3.2:latest",
  "max_tokens": 200,
  "temperature": 0.5,
  "schedule": "on_message",
  "inject_output": true,
  "updated_at": "2025-01-01T12:00:00Z"
}
```

#### **DELETE** `/summarizers/{summarizer_id}`
Delete a summarizer.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "message": "Summarizer deleted successfully"
}
```

#### **POST** `/summarizers/{summarizer_id}/save`
Save summarizer state to disk.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Request Body:**
```json
{
  "name": "Saved State Name",
  "description": "Description of this saved state"
}
```

**Response:**
```json
{
  "file_name": "saved_state_20250101_120000.json",
  "message": "Summarizer state saved successfully"
}
```

#### **GET** `/summarizers/saved-states`
List saved summarizer states.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "saved_states": [
    {
      "file_name": "saved_state_20250101_120000.json",
      "name": "Saved State Name",
      "description": "Description of this saved state",
      "summarizer_id": "custom_summarizer",
      "created_at": "2025-01-01T12:00:00Z",
      "output_preview": "Preview of the summarizer output..."
    }
  ]
}
```

#### **GET** `/summarizers/saved-states/{file_name}`
Get a specific saved summarizer state.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "file_name": "saved_state_20250101_120000.json",
  "name": "Saved State Name",
  "description": "Description of this saved state",
  "summarizer_id": "custom_summarizer",
  "config": {
    "system_prompt": "You are a custom summarizer...",
    "model": "llama3.2:latest",
    "max_tokens": 200,
    "temperature": 0.5
  },
  "output": "Full summarizer output content...",
  "created_at": "2025-01-01T12:00:00Z"
}
```

#### **POST** `/summarizers/save-all`
Save all current summarizer states to disk.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "saved_files": [
    "saved_state_20250101_120000.json",
    "saved_state_20250101_120001.json"
  ],
  "message": "All summarizer states saved successfully"
}
```

### **WebSocket Endpoints**

#### **WebSocket** `/ws`
Real-time WebSocket connection for live updates.

**Connection:**
```javascript
const ws = new WebSocket('wss://api.dreamsmith.ai/v1/ws?token=jwt_token');
```

**Message Types:**

1. **Chat Message**
```json
{
  "type": "chat_message",
  "data": {
    "conversation_id": "uuid",
    "role": "user",
    "content": "Message content",
    "timestamp": "2025-01-01T00:00:00Z"
  }
}
```

2. **Streaming Chunk**
```json
{
  "type": "streaming_chunk",
  "data": {
    "conversation_id": "uuid",
    "role": "assistant",
    "content": "Streaming content chunk",
    "timestamp": "2025-01-01T00:00:00Z"
  }
}
```

3. **Summarizer Update**
```json
{
  "type": "summarizer_update",
  "data": {
    "summarizer_id": "next_question_suggester",
    "output": "Next question: What would you like to explore next?",
    "conversation_id": "uuid",
    "timestamp": "2025-01-01T00:00:00Z"
  }
}
```

4. **Summarizer Streaming**
```json
{
  "type": "summarizer_streaming",
  "data": {
    "summarizer_id": "next_question_suggester",
    "full_content": "Streaming summarizer output...",
    "conversation_id": "uuid",
    "timestamp": "2025-01-01T00:00:00Z"
  }
}
```

5. **System Status**
```json
{
  "type": "system_status",
  "data": {
    "status": "healthy",
    "timestamp": "2025-01-01T00:00:00Z"
  }
}
```

6. **Heartbeat**
```json
{
  "type": "heartbeat",
  "data": {
    "timestamp": "2025-01-01T00:00:00Z"
  }
}
```

## 📊 **Error Handling**

### **Standard Error Response**
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input data",
    "details": {
      "field": "email",
      "issue": "Invalid email format"
    }
  }
}
```

### **HTTP Status Codes**
- `200` - Success
- `201` - Created
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `422` - Validation Error
- `429` - Rate Limited
- `500` - Internal Server Error

### **Error Codes**
- `VALIDATION_ERROR` - Input validation failed
- `AUTHENTICATION_ERROR` - Invalid credentials
- `AUTHORIZATION_ERROR` - Insufficient permissions
- `NOT_FOUND` - Resource not found
- `RATE_LIMITED` - Too many requests
- `SUBSCRIPTION_LIMIT` - Subscription limit exceeded
- `INTERNAL_ERROR` - Server error

## 🔒 **Rate Limiting**

- **Authentication endpoints**: 5 requests per minute
- **General API endpoints**: 100 requests per minute
- **WebSocket connections**: 10 concurrent connections per user
- **File uploads**: 10MB maximum file size

## 📝 **Request/Response Examples**

### **Complete Conversation Flow**
```bash
# 1. Register user
curl -X POST https://api.dreamsmith.ai/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password","name":"John Doe"}'

# 2. Login
curl -X POST https://api.dreamsmith.ai/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password"}'

# 3. Create conversation
curl -X POST https://api.dreamsmith.ai/v1/conversations \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"title":"My Conversation"}'

# 4. Send message
curl -X POST https://api.dreamsmith.ai/v1/conversations/{id}/messages \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"content":"Hello, how are you?"}'
```

---

**This API specification provides a complete reference for integrating with the Dreamsmith Production system.** 🚀

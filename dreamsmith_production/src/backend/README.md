# Dreamsmith Backend

FastAPI backend for the Dreamsmith AI conversation summarization platform.

## 🏗️ Architecture

- **FastAPI**: Modern Python web framework
- **Supabase**: PostgreSQL database with real-time features
- **OpenAI-Compatible**: Supports Llama, GPT, Grok, Claude via unified API
- **WebSockets**: Real-time streaming for chat and summarizers
- **Multi-tenant Ready**: Row Level Security (RLS) for organization isolation

## 🚀 Quick Start

### 1. Setup Environment

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy example environment file
cp env.example .env

# Edit .env with your configuration
nano .env
```

Required environment variables:
- `SUPABASE_URL`: Your Supabase project URL
- `SUPABASE_ANON_KEY`: Your Supabase anonymous key
- `SUPABASE_SERVICE_ROLE_KEY`: Your Supabase service role key
- `JWT_SECRET`: Secret key for JWT tokens
- `LLM_API_KEY`: API key for your LLM provider

### 3. Setup Database

```bash
# Run the schema.sql in your Supabase SQL editor
# This creates all tables, indexes, and RLS policies
```

### 4. Start Server

```bash
# Development mode with auto-reload
python start_server.py

# Or directly with uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📡 API Endpoints

### Chat Management
- `GET /chats/` - List user's chats
- `POST /chats/` - Create new chat
- `GET /chats/{id}` - Get chat with messages
- `POST /chats/{id}/messages` - Send message
- `DELETE /chats/{id}` - Delete chat

### Summarizer Management
- `GET /summarizers/` - List summarizers
- `POST /summarizers/` - Create summarizer
- `GET /summarizers/{id}` - Get summarizer
- `PUT /summarizers/{id}` - Update summarizer
- `DELETE /summarizers/{id}` - Delete summarizer

### Summarizer Execution
- `POST /summarizers/{id}/execute` - Execute summarizer
- `POST /summarizers/{id}/execute/stream` - Stream summarizer execution

### Summarizer States
- `POST /summarizers/{id}/save` - Save summarizer state
- `GET /summarizers/saved-states` - List saved states
- `GET /summarizers/saved-states/{file}` - Get saved state
- `POST /summarizers/save-all` - Save all states

### WebSockets
- `WS /ws` - System-wide updates
- `WS /chats/{id}/ws` - Chat streaming
- `WS /summarizers/{id}/ws` - Summarizer streaming

## 🤖 LLM Provider Configuration

The backend supports multiple LLM providers through OpenAI-compatible APIs:

### Ollama (Local)
```env
LLM_PROVIDER=ollama
LLM_API_KEY=your-api-key
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2:latest
```

### OpenAI
```env
LLM_PROVIDER=openai
LLM_API_KEY=sk-your-openai-key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4
```

### Groq
```env
LLM_PROVIDER=groq
LLM_API_KEY=gsk-your-groq-key
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=llama3-70b-8192
```

### Anthropic (Claude)
```env
LLM_PROVIDER=anthropic
LLM_API_KEY=sk-ant-your-anthropic-key
LLM_BASE_URL=https://api.anthropic.com/v1
LLM_MODEL=claude-3-sonnet-20240229
```

## 🏢 Multi-tenancy

The system is designed to be "extensible to multi-tenant":

- **Single-tenant by default**: Uses default organization for simplicity
- **RLS enabled**: Row Level Security policies isolate data by organization
- **Easy migration**: Add organization management when needed
- **Supabase RLS**: Automatic data isolation when enabled

## 🔒 Security

- **Row Level Security**: Database-level access control
- **JWT Authentication**: Secure token-based auth
- **CORS Configuration**: Configurable cross-origin policies
- **Input Validation**: Pydantic models for all data validation

## 📊 Database Schema

Key tables:
- `organizations` - Multi-tenant organization management
- `users` - User accounts with organization membership
- `chats` - Conversation threads
- `chat_turns` - Individual messages with complete API traceability
- `summarizers` - Summarizer configurations
- `summarizer_states` - Saved summarizer states
- `summarizer_results` - Execution history and results

## 🧪 Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=app

# Run specific test file
pytest tests/test_chat.py
```

## 🚀 Deployment

### Railway
```bash
# Install Railway CLI
npm install -g @railway/cli

# Deploy
railway login
railway init
railway up
```

### Docker
```bash
# Build image
docker build -t dreamsmith-backend .

# Run container
docker run -p 8000:8000 --env-file .env dreamsmith-backend
```

## 📝 Development

### Project Structure
```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app
│   ├── config.py        # Configuration
│   └── database.py      # Supabase client
├── models/
│   ├── chat.py          # Chat models
│   └── summarizer.py    # Summarizer models
├── routes/
│   ├── chat.py          # Chat endpoints
│   └── summarizers.py    # Summarizer endpoints
├── services/
│   └── llm_service.py    # LLM integration
├── database/
│   └── schema.sql        # Database schema
├── requirements.txt
├── env.example
└── start_server.py
```

### Adding New Features

1. **Models**: Define Pydantic models in `models/`
2. **Routes**: Add API endpoints in `routes/`
3. **Services**: Add business logic in `services/`
4. **Database**: Update schema in `database/schema.sql`
5. **Tests**: Add tests in `tests/`

## 🔧 Troubleshooting

### Common Issues

1. **Supabase Connection**: Verify URL and keys in `.env`
2. **LLM Provider**: Check API key and base URL
3. **CORS Errors**: Update `CORS_ORIGINS` in `.env`
4. **Database Permissions**: Ensure RLS policies are correct

### Logs

```bash
# View logs
tail -f logs/app.log

# Debug mode
LOG_LEVEL=DEBUG python start_server.py
```

## 📚 API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

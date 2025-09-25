# Dreamsmith Production Deployment Guide

## 🚀 **Deployment Overview**

This guide covers deploying the Dreamsmith Production system to various environments, from development to production. The system is designed for cloud-native deployment with horizontal scalability.

## 🏗️ **Architecture Components**

### **Frontend (React/Chakra UI)**
- **Platform**: Vercel (recommended) or Netlify
- **Framework**: React with Chakra UI
- **Build**: Vite or Create React App
- **Environment**: Node.js 18+

### **Backend (FastAPI)**
- **Platform**: Railway (recommended) or AWS/GCP
- **Framework**: FastAPI with Python 3.9+
- **Database**: Supabase PostgreSQL
- **AI Service**: Ollama (self-hosted or cloud)

### **Database (Supabase)**
- **Platform**: Supabase Cloud
- **Type**: PostgreSQL with real-time features
- **Security**: Row-level security for multi-tenancy

## 🔧 **Prerequisites**

### **Development Environment**
```bash
# Required software
- Node.js 18+
- Python 3.9+
- Git
- Docker (optional, for Ollama)

# Required accounts
- Supabase account
- Vercel account (for frontend)
- Railway account (for backend)
```

### **Production Environment**
```bash
# Required services
- Supabase Pro plan
- Vercel Pro plan
- Railway Pro plan
- Domain name
- SSL certificates (handled by platforms)
```

## 📋 **Environment Setup**

### **1. Supabase Database Setup**

#### **Create Supabase Project**
1. Go to [Supabase Dashboard](https://supabase.com/dashboard)
2. Click "New Project"
3. Choose organization and enter project details
4. Wait for project creation (2-3 minutes)

#### **Database Schema**
```sql
-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Organizations table
CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    subscription_tier VARCHAR(50) NOT NULL DEFAULT 'free',
    max_users INTEGER NOT NULL DEFAULT 1,
    max_conversations INTEGER NOT NULL DEFAULT 10,
    max_summarizers INTEGER NOT NULL DEFAULT 3,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL DEFAULT 'member',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Conversations table
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Messages table
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    system_prompt_context JSONB,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Summarizers table
CREATE TABLE summarizers (
    id VARCHAR(255) PRIMARY KEY,
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT true,
    system_prompt TEXT NOT NULL,
    model VARCHAR(255) NOT NULL DEFAULT 'llama3.2:latest',
    max_tokens INTEGER NOT NULL DEFAULT 150,
    temperature DECIMAL(3,2) NOT NULL DEFAULT 0.7,
    schedule VARCHAR(50) NOT NULL DEFAULT 'on_message',
    inject_output BOOLEAN NOT NULL DEFAULT true,
    last_output TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Summarizer states table
CREATE TABLE summarizer_states (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    summarizer_id VARCHAR(255) REFERENCES summarizers(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    config JSONB NOT NULL,
    output TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Sessions table
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_users_organization_id ON users(organization_id);
CREATE INDEX idx_conversations_organization_id ON conversations(organization_id);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_summarizers_organization_id ON summarizers(organization_id);
CREATE INDEX idx_summarizer_states_organization_id ON summarizer_states(organization_id);
CREATE INDEX idx_sessions_user_id ON sessions(user_id);
CREATE INDEX idx_sessions_expires_at ON sessions(expires_at);

-- Row Level Security (RLS)
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE summarizers ENABLE ROW LEVEL SECURITY;
ALTER TABLE summarizer_states ENABLE ROW LEVEL SECURITY;
ALTER TABLE sessions ENABLE ROW LEVEL SECURITY;

-- RLS Policies
CREATE POLICY "Users can view their organization" ON organizations
    FOR SELECT USING (id IN (SELECT organization_id FROM users WHERE id = auth.uid()));

CREATE POLICY "Users can view users in their organization" ON users
    FOR SELECT USING (organization_id IN (SELECT organization_id FROM users WHERE id = auth.uid()));

CREATE POLICY "Users can view conversations in their organization" ON conversations
    FOR SELECT USING (organization_id IN (SELECT organization_id FROM users WHERE id = auth.uid()));

CREATE POLICY "Users can view messages in their organization" ON messages
    FOR SELECT USING (conversation_id IN (SELECT id FROM conversations WHERE organization_id IN (SELECT organization_id FROM users WHERE id = auth.uid())));

CREATE POLICY "Users can view summarizers in their organization" ON summarizers
    FOR SELECT USING (organization_id IN (SELECT organization_id FROM users WHERE id = auth.uid()));

CREATE POLICY "Users can view summarizer states in their organization" ON summarizer_states
    FOR SELECT USING (organization_id IN (SELECT organization_id FROM users WHERE id = auth.uid()));

CREATE POLICY "Users can view their own sessions" ON sessions
    FOR SELECT USING (user_id = auth.uid());
```

#### **Environment Variables**
```bash
# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
SUPABASE_JWT_SECRET=your-jwt-secret
```

### **2. Backend Deployment (Railway)**

#### **Create Railway Project**
1. Go to [Railway Dashboard](https://railway.app/dashboard)
2. Click "New Project"
3. Choose "Deploy from GitHub repo"
4. Connect your GitHub repository

#### **Railway Configuration**
```bash
# railway.toml
[build]
builder = "nixpacks"

[deploy]
startCommand = "uvicorn main:app --host 0.0.0.0 --port $PORT"
healthcheckPath = "/health"
healthcheckTimeout = 300
restartPolicyType = "on_failure"
restartPolicyMaxRetries = 3
```

#### **Environment Variables**
```bash
# Database
DATABASE_URL=postgresql://user:password@host:port/database
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key

# Authentication
JWT_SECRET=your-jwt-secret-key
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# Ollama
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=llama3.2:latest

# Application
ENVIRONMENT=production
LOG_LEVEL=INFO
CORS_ORIGINS=https://your-frontend-domain.com
```

#### **Dockerfile**
```dockerfile
FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd --create-home --shell /bin/bash app
RUN chown -R app:app /app
USER app

# Expose port
EXPOSE 8000

# Start application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### **3. Frontend Deployment (Vercel)**

#### **Create Vercel Project**
1. Go to [Vercel Dashboard](https://vercel.com/dashboard)
2. Click "New Project"
3. Import your GitHub repository
4. Configure build settings

#### **Vercel Configuration**
```json
// vercel.json
{
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "framework": "vite",
  "env": {
    "VITE_API_URL": "https://your-backend-domain.com/v1",
    "VITE_WS_URL": "wss://your-backend-domain.com/v1/ws"
  }
}
```

#### **Environment Variables**
```bash
# API Configuration
VITE_API_URL=https://your-backend-domain.com/v1
VITE_WS_URL=wss://your-backend-domain.com/v1/ws

# Supabase (for client-side auth)
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

#### **Package.json Scripts**
```json
{
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview",
    "test": "vitest",
    "test:coverage": "vitest --coverage"
  }
}
```

### **4. Ollama Service Setup**

#### **Self-Hosted Ollama**
```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull required model
ollama pull llama3.2:latest

# Start Ollama service
ollama serve
```

#### **Docker Ollama**
```yaml
# docker-compose.yml
version: '3.8'
services:
  ollama:
    image: ollama/ollama:latest
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    environment:
      - OLLAMA_HOST=0.0.0.0
    restart: unless-stopped

volumes:
  ollama_data:
```

## 🚀 **Deployment Steps**

### **1. Database Deployment**
```bash
# 1. Create Supabase project
# 2. Run database schema migration
# 3. Set up RLS policies
# 4. Configure environment variables
```

### **2. Backend Deployment**
```bash
# 1. Push code to GitHub
# 2. Connect Railway to GitHub repo
# 3. Configure environment variables
# 4. Deploy application
# 5. Test API endpoints
```

### **3. Frontend Deployment**
```bash
# 1. Push code to GitHub
# 2. Connect Vercel to GitHub repo
# 3. Configure build settings
# 4. Set environment variables
# 5. Deploy application
# 6. Test frontend functionality
```

### **4. Ollama Service**
```bash
# 1. Set up Ollama server
# 2. Pull required models
# 3. Configure network access
# 4. Test API connectivity
```

## 🔧 **Configuration Management**

### **Environment-Specific Configs**

#### **Development**
```bash
# Backend
DATABASE_URL=postgresql://localhost:5432/dreamsmith_dev
ENVIRONMENT=development
LOG_LEVEL=DEBUG
CORS_ORIGINS=http://localhost:3000

# Frontend
VITE_API_URL=http://localhost:8000/v1
VITE_WS_URL=ws://localhost:8000/v1/ws
```

#### **Staging**
```bash
# Backend
DATABASE_URL=postgresql://staging-db-url
ENVIRONMENT=staging
LOG_LEVEL=INFO
CORS_ORIGINS=https://staging-frontend.vercel.app

# Frontend
VITE_API_URL=https://staging-backend.railway.app/v1
VITE_WS_URL=wss://staging-backend.railway.app/v1/ws
```

#### **Production**
```bash
# Backend
DATABASE_URL=postgresql://production-db-url
ENVIRONMENT=production
LOG_LEVEL=WARNING
CORS_ORIGINS=https://dreamsmith.ai

# Frontend
VITE_API_URL=https://api.dreamsmith.ai/v1
VITE_WS_URL=wss://api.dreamsmith.ai/v1/ws
```

## 📊 **Monitoring & Observability**

### **Application Monitoring**
```bash
# Sentry for error tracking
SENTRY_DSN=your-sentry-dsn

# Logging
LOG_FORMAT=json
LOG_LEVEL=INFO
```

### **Health Checks**
```bash
# Backend health check
GET /health
{
  "status": "healthy",
  "timestamp": "2025-01-01T00:00:00Z",
  "version": "1.0.0",
  "database": "connected",
  "ollama": "connected"
}
```

### **Metrics Collection**
- **Response times** for API endpoints
- **Error rates** by endpoint
- **Database connection** pool status
- **WebSocket connection** counts
- **User activity** metrics

## 🔒 **Security Configuration**

### **SSL/TLS**
- **Frontend**: Handled by Vercel
- **Backend**: Handled by Railway
- **Database**: Handled by Supabase

### **CORS Configuration**
```python
# Backend CORS settings
CORS_ORIGINS = [
    "https://dreamsmith.ai",
    "https://www.dreamsmith.ai",
    "https://staging.dreamsmith.ai"
]
```

### **Rate Limiting**
```python
# API rate limiting
RATE_LIMIT_PER_MINUTE = 100
RATE_LIMIT_BURST = 10
```

## 🚨 **Troubleshooting**

### **Common Issues**

#### **Database Connection**
```bash
# Check database connectivity
psql $DATABASE_URL -c "SELECT 1;"

# Check Supabase status
curl https://your-project.supabase.co/rest/v1/
```

#### **Ollama Connection**
```bash
# Test Ollama API
curl http://ollama:11434/api/tags

# Check model availability
ollama list
```

#### **Frontend Build Issues**
```bash
# Clear build cache
rm -rf node_modules/.vite
npm run build

# Check environment variables
echo $VITE_API_URL
```

### **Log Analysis**
```bash
# Backend logs (Railway)
railway logs

# Frontend logs (Vercel)
vercel logs

# Database logs (Supabase)
# Check Supabase dashboard
```

## 📈 **Scaling Considerations**

### **Horizontal Scaling**
- **Frontend**: Vercel handles automatically
- **Backend**: Railway supports multiple instances
- **Database**: Supabase handles scaling
- **Ollama**: Consider multiple instances for high load

### **Performance Optimization**
- **Database**: Connection pooling, indexes
- **API**: Response caching, compression
- **Frontend**: Code splitting, lazy loading
- **WebSocket**: Connection management

## 🔄 **CI/CD Pipeline**

### **GitHub Actions**
```yaml
# .github/workflows/deploy.yml
name: Deploy to Production

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run tests
        run: |
          cd backend
          pip install -r requirements.txt
          pytest
          
  deploy-backend:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to Railway
        run: railway deploy
        
  deploy-frontend:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to Vercel
        run: vercel --prod
```

---

**This deployment guide provides a complete roadmap for deploying Dreamsmith to production with enterprise-grade reliability and scalability.** 🚀

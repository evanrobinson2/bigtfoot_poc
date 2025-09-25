-- Dreamsmith Database Schema for Supabase
-- This schema supports multi-tenancy with Row Level Security (RLS)

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Organizations table (for multi-tenancy)
CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    tier TEXT NOT NULL DEFAULT 'free', -- free, pro, enterprise
    max_users INTEGER DEFAULT 1, -- -1 for unlimited
    max_conversations INTEGER DEFAULT 10, -- -1 for unlimited
    max_summarizers INTEGER DEFAULT 3, -- -1 for unlimited
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    first_name TEXT,
    last_name TEXT,
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    role TEXT NOT NULL DEFAULT 'user', -- user, admin, owner
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Chats table
CREATE TABLE chats (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Chat turns table (for complete traceability)
CREATE TABLE chat_turns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    chat_id UUID REFERENCES chats(id) ON DELETE CASCADE,
    turn_number INTEGER NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    api_call JSONB NOT NULL, -- Complete API call traceability
    system_prompt_context JSONB NOT NULL, -- What was injected into system prompt
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(chat_id, turn_number)
);

-- Summarizers table
CREATE TABLE summarizers (
    id TEXT PRIMARY KEY, -- Custom ID for easier management
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT,
    enabled BOOLEAN DEFAULT TRUE,
    system_prompt TEXT NOT NULL,
    config JSONB NOT NULL, -- Complete summarizer configuration
    last_run_at TIMESTAMP WITH TIME ZONE,
    last_output TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Summarizer states table (for save/load functionality)
CREATE TABLE summarizer_states (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    summarizer_id TEXT REFERENCES summarizers(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT,
    config JSONB NOT NULL,
    output TEXT,
    file_name TEXT UNIQUE, -- For file-based storage
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Summarizer results table (for execution history)
CREATE TABLE summarizer_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    summarizer_id TEXT REFERENCES summarizers(id) ON DELETE CASCADE,
    chat_id UUID REFERENCES chats(id) ON DELETE CASCADE,
    output TEXT NOT NULL,
    execution_time_ms INTEGER NOT NULL,
    tokens_used JSONB NOT NULL,
    success BOOLEAN DEFAULT TRUE,
    error TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_chats_user_id ON chats(user_id);
CREATE INDEX idx_chats_organization_id ON chats(organization_id);
CREATE INDEX idx_chat_turns_chat_id ON chat_turns(chat_id);
CREATE INDEX idx_summarizers_organization_id ON summarizers(organization_id);
CREATE INDEX idx_summarizer_states_organization_id ON summarizer_states(organization_id);
CREATE INDEX idx_summarizer_results_summarizer_id ON summarizer_results(summarizer_id);
CREATE INDEX idx_summarizer_results_chat_id ON summarizer_results(chat_id);

-- Row Level Security (RLS) Policies
-- Enable RLS on all tables
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE chats ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_turns ENABLE ROW LEVEL SECURITY;
ALTER TABLE summarizers ENABLE ROW LEVEL SECURITY;
ALTER TABLE summarizer_states ENABLE ROW LEVEL SECURITY;
ALTER TABLE summarizer_results ENABLE ROW LEVEL SECURITY;

-- Organizations: Users can only see their own organization
CREATE POLICY "Users can view own organization" ON organizations
    FOR SELECT USING (
        id IN (
            SELECT organization_id FROM users WHERE id = auth.uid()
        )
    );

-- Users: Users can only see users in their organization
CREATE POLICY "Users can view organization members" ON users
    FOR SELECT USING (
        organization_id IN (
            SELECT organization_id FROM users WHERE id = auth.uid()
        )
    );

-- Chats: Users can only see their own chats
CREATE POLICY "Users can view own chats" ON chats
    FOR SELECT USING (user_id = auth.uid());

CREATE POLICY "Users can create own chats" ON chats
    FOR INSERT WITH CHECK (user_id = auth.uid());

CREATE POLICY "Users can update own chats" ON chats
    FOR UPDATE USING (user_id = auth.uid());

CREATE POLICY "Users can delete own chats" ON chats
    FOR DELETE USING (user_id = auth.uid());

-- Chat turns: Users can only see turns from their chats
CREATE POLICY "Users can view own chat turns" ON chat_turns
    FOR SELECT USING (
        chat_id IN (
            SELECT id FROM chats WHERE user_id = auth.uid()
        )
    );

CREATE POLICY "Users can create own chat turns" ON chat_turns
    FOR INSERT WITH CHECK (
        chat_id IN (
            SELECT id FROM chats WHERE user_id = auth.uid()
        )
    );

-- Summarizers: Users can only see summarizers from their organization
CREATE POLICY "Users can view organization summarizers" ON summarizers
    FOR SELECT USING (
        organization_id IN (
            SELECT organization_id FROM users WHERE id = auth.uid()
        )
    );

CREATE POLICY "Users can create organization summarizers" ON summarizers
    FOR INSERT WITH CHECK (
        organization_id IN (
            SELECT organization_id FROM users WHERE id = auth.uid()
        )
    );

CREATE POLICY "Users can update organization summarizers" ON summarizers
    FOR UPDATE USING (
        organization_id IN (
            SELECT organization_id FROM users WHERE id = auth.uid()
        )
    );

CREATE POLICY "Users can delete organization summarizers" ON summarizers
    FOR DELETE USING (
        organization_id IN (
            SELECT organization_id FROM users WHERE id = auth.uid()
        )
    );

-- Summarizer states: Users can only see states from their organization
CREATE POLICY "Users can view organization summarizer states" ON summarizer_states
    FOR SELECT USING (
        organization_id IN (
            SELECT organization_id FROM users WHERE id = auth.uid()
        )
    );

CREATE POLICY "Users can create organization summarizer states" ON summarizer_states
    FOR INSERT WITH CHECK (
        organization_id IN (
            SELECT organization_id FROM users WHERE id = auth.uid()
        )
    );

-- Summarizer results: Users can only see results from their organization
CREATE POLICY "Users can view organization summarizer results" ON summarizer_results
    FOR SELECT USING (
        organization_id IN (
            SELECT organization_id FROM users WHERE id = auth.uid()
        )
    );

-- Insert default organization for single-tenant mode
INSERT INTO organizations (id, name, slug, tier, max_users, max_conversations, max_summarizers)
VALUES (
    '00000000-0000-0000-0000-000000000000',
    'Default Organization',
    'default',
    'enterprise',
    -1, -- unlimited users
    -1, -- unlimited conversations
    -1  -- unlimited summarizers
);

-- Insert default admin user
INSERT INTO users (id, email, password_hash, first_name, last_name, organization_id, role)
VALUES (
    '00000000-0000-0000-0000-000000000001',
    'admin@dreamsmith.ai',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/8Q8Q8Q8', -- password: admin123
    'Admin',
    'User',
    '00000000-0000-0000-0000-000000000000',
    'owner'
);

-- Insert default summarizers
INSERT INTO summarizers (id, organization_id, name, description, system_prompt, config)
VALUES 
(
    'next_question_suggester',
    '00000000-0000-0000-0000-000000000000',
    'Next Question Suggester',
    'Suggests follow-up questions based on the conversation',
    'You are a helpful assistant that suggests relevant follow-up questions based on the conversation. Provide 2-3 thoughtful questions that would help continue or deepen the discussion.',
    '{
        "target": {
            "type": "recent_turns",
            "turn_count": 3
        },
        "execution": {
            "model": "llama3.2:latest",
            "temperature": 0.7,
            "max_tokens": 100
        },
        "output": {
            "format": "text"
        },
        "integration": {
            "inject_into_system_prompt": true,
            "injection_key": "next_questions"
        }
    }'
),
(
    'last_exchanges_summarizer',
    '00000000-0000-0000-0000-000000000000',
    'Last Exchanges Summarizer',
    'Summarizes the last few exchanges in the conversation',
    'You are a helpful assistant that summarizes the most recent exchanges in a conversation. Provide a concise summary of the key points from the last few messages.',
    '{
        "target": {
            "type": "recent_turns",
            "turn_count": 4
        },
        "execution": {
            "model": "llama3.2:latest",
            "temperature": 0.5,
            "max_tokens": 150
        },
        "output": {
            "format": "text"
        },
        "integration": {
            "inject_into_system_prompt": true,
            "injection_key": "recent_summary"
        }
    }'
),
(
    'overall_conversation_summarizer',
    '00000000-0000-0000-0000-000000000000',
    'Overall Conversation Summarizer',
    'Provides a high-level summary of the entire conversation',
    'You are a helpful assistant that provides high-level summaries of conversations. Summarize the main topics, key decisions, and important outcomes from the entire conversation.',
    '{
        "target": {
            "type": "full_conversation"
        },
        "execution": {
            "model": "llama3.2:latest",
            "temperature": 0.5,
            "max_tokens": 200
        },
        "output": {
            "format": "text"
        },
        "integration": {
            "inject_into_system_prompt": true,
            "injection_key": "conversation_summary"
        }
    }'
);

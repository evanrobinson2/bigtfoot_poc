# Dreamsmith Production Architecture

## 🎯 **System Overview**

Dreamsmith is a **conversation summarization platform** designed to be **extensible to multi-tenant SaaS** with intelligent agent processing and contextual injection. The system is built around two core components with comprehensive streaming capabilities for flexible UI patterns, leveraging Supabase's built-in multi-tenancy features.

## 🏗️ **Architecture Evolution**

### **Version 1: OpenWebUI Harness (Proof of Concept)**
- **Purpose**: Validated conversation summarization feasibility
- **Dependencies**: OpenWebUI, custom summarizer agents
- **Status**: ✅ Concept proven, ready for extraction

### **Version 2: Standalone Monolithic POC**
- **Purpose**: Removed OpenWebUI dependency, created self-contained system
- **Architecture**: Monolithic FastAPI + HTML/JS + file-based storage
- **Status**: ✅ Core functionality proven, ready for production architecture

### **Version 3: Production MVP (Current)**
- **Purpose**: Production-ready platform extensible to multi-tenant SaaS
- **Architecture**: React/Chakra UI + FastAPI + Supabase + Streaming
- **Status**: 🚀 **Production-ready with comprehensive testing**

## 🎯 **Core System Components**

The Dreamsmith system is built around two fundamental, architecturally agnostic components that provide the foundation for all functionality.

## 💬 **1. Chat System**

### **Core Concept**
A **Chat** represents a conversation thread tied to users and accounts, with complete traceability and explainability. Each turn is stored with full API call parameters including system prompts for complete auditability.

### **Data Model**
```typescript
interface Chat {
  id: string;                    // Unique identifier
  user_id: string;               // Owner of the chat
  organization_id: string;        // Multi-tenant isolation
  title: string;                 // Human-readable title
  created_at: timestamp;         // Creation timestamp
  updated_at: timestamp;         // Last modification
  metadata: ChatMetadata;        // Additional context
}

interface ChatMetadata {
  model: string;                 // LLM model used
  temperature?: number;          // Generation parameters
  max_tokens?: number;          // Token limits
  system_prompt?: string;       // Base system prompt
  tags?: string[];              // User-defined tags
  custom_instructions?: string; // User customizations
}

interface ChatTurn {
  id: string;                    // Unique turn identifier
  chat_id: string;              // Parent chat reference
  turn_number: number;          // Sequential turn in conversation
  role: 'user' | 'assistant';   // Message role
  content: string;              // Message content
  timestamp: timestamp;         // When turn occurred
  
  // Complete API call traceability
  api_call: APICallTrace;      // Full API call parameters
  system_prompt_context: SystemPromptContext; // Injected context
}

interface APICallTrace {
  model: string;                // Model used for this turn
  temperature: number;          // Generation temperature
  max_tokens: number;          // Token limit
  top_p?: number;              // Top-p sampling
  frequency_penalty?: number;  // Frequency penalty
  presence_penalty?: number;   // Presence penalty
  stop_sequences?: string[];    // Stop sequences
  system_prompt: string;       // Complete system prompt used
  user_prompt: string;         // User input
  response_time_ms: number;    // API response time
  tokens_used: TokenUsage;     // Token consumption
  api_provider: string;        // API provider (ollama, openai, etc.)
  api_version: string;         // API version
  request_id?: string;         // Provider request ID
}

interface TokenUsage {
  prompt_tokens: number;       // Input tokens
  completion_tokens: number;   // Output tokens
  total_tokens: number;        // Total tokens
  cost_usd?: number;          // Estimated cost
}

interface SystemPromptContext {
  base_system_prompt: string;  // Original system prompt
  injected_summaries: {        // Summarizer outputs injected
    [summarizer_id: string]: string;
  };
  conversation_context: string; // Additional context
  user_preferences: object;    // User-specific settings
}
```

### **Key Features**
- **Complete Traceability**: Every API call is logged with full parameters
- **Explainability**: System prompt context shows what was injected
- **Multi-tenant Ready**: Chats designed for organization isolation (via Supabase RLS)
- **Audit Trail**: Full history of all modifications and API calls
- **Flexible Metadata**: Extensible metadata for custom use cases

## 🤖 **2. Summarizer System**

### **Core Concept**
A **Summarizer** is an atomic "agent" that can read part or all of a chat (or summaries of chats) based on its target configuration. Each summarizer has a system prompt and a flexible JSON config block describing its behavior.

### **Data Model**
```typescript
interface Summarizer {
  id: string;                  // Unique identifier
  organization_id: string;     // Multi-tenant isolation
  name: string;                // Human-readable name
  description?: string;        // Optional description
  enabled: boolean;           // Active status
  
  // Core summarizer configuration
  system_prompt: string;      // LLM system prompt
  config: SummarizerConfig;   // Flexible JSON configuration
  
  // Execution metadata
  created_at: timestamp;      // Creation time
  updated_at: timestamp;      // Last modification
  last_run_at?: timestamp;    // Last execution time
  last_output?: string;       // Most recent output
}

interface SummarizerConfig {
  // Target specification - what to summarize
  target: SummarizerTarget;   // What content to process
  
  // Execution configuration
  execution: ExecutionConfig; // How to run the summarizer
  
  // Output configuration
  output: OutputConfig;       // How to format output
  
  // Integration configuration
  integration: IntegrationConfig; // How to integrate results
}

interface SummarizerTarget {
  type: 'full_conversation' | 'recent_turns' | 'specific_turns' | 'summary_of_summaries';
  
  // For 'recent_turns'
  turn_count?: number;        // Number of recent turns
  
  // For 'specific_turns'
  turn_numbers?: number[];    // Specific turn numbers
  
  // For 'summary_of_summaries'
  source_summarizers?: string[]; // Which summarizers to summarize
  
  // Content filtering
  include_roles?: ('user' | 'assistant')[]; // Which roles to include
  min_turn_length?: number;  // Minimum turn content length
  max_turn_length?: number;  // Maximum turn content length
  
  // Context inclusion
  include_system_prompts?: boolean; // Include system prompt context
  include_metadata?: boolean;       // Include chat metadata
}

interface ExecutionConfig {
  // LLM configuration
  model: string;             // Model to use (e.g., 'llama3.2:latest')
  temperature: number;       // Generation temperature (0.0-2.0)
  max_tokens: number;       // Maximum output tokens
  
  // Execution timing
  schedule: 'on_message' | 'on_completion' | 'periodic' | 'manual';
  interval_minutes?: number; // For periodic execution
  
  // Processing options
  parallel_execution: boolean; // Run in parallel with other summarizers
  retry_on_failure: boolean;  // Retry failed executions
  max_retries?: number;       // Maximum retry attempts
  
  // Performance limits
  timeout_seconds?: number;   // Execution timeout
  max_concurrent?: number;    // Max concurrent executions
}

interface OutputConfig {
  // Formatting
  format: 'text' | 'json' | 'markdown' | 'structured';
  
  // Length constraints
  max_length?: number;       // Maximum output length
  min_length?: number;       // Minimum output length
  
  // Content filtering
  include_timestamp: boolean; // Include execution timestamp
  include_metadata: boolean;  // Include execution metadata
  
  // Post-processing
  post_processors?: string[]; // Output processing functions
}

interface IntegrationConfig {
  // Injection into system prompts
  inject_into_system_prompt: boolean;
  injection_key?: string;     // Key for injection (e.g., 'conversation_summary')
  
  // Storage options
  save_output: boolean;      // Save output to database
  save_to_file: boolean;     // Save output to file system
  
  // Notification options
  notify_on_completion: boolean; // Send notifications
  notification_channels?: string[]; // Where to send notifications
  
  // Webhook integration
  webhook_url?: string;      // Webhook for external integration
  webhook_headers?: object;   // Custom webhook headers
}
```

### **Example Summarizer Configurations**

#### **Next Question Suggester**
```json
{
  "target": {
    "type": "recent_turns",
    "turn_count": 5,
    "include_roles": ["user", "assistant"]
  },
  "execution": {
    "model": "llama3.2:latest",
    "temperature": 0.7,
    "max_tokens": 150,
    "schedule": "on_message",
    "parallel_execution": true
  },
  "output": {
    "format": "text",
    "max_length": 200,
    "include_timestamp": true
  },
  "integration": {
    "inject_into_system_prompt": true,
    "injection_key": "next_question",
    "save_output": true
  }
}
```

#### **Overall Conversation Summarizer**
```json
{
  "target": {
    "type": "full_conversation",
    "include_roles": ["user", "assistant"],
    "include_system_prompts": false
  },
  "execution": {
    "model": "llama3.2:latest",
    "temperature": 0.3,
    "max_tokens": 300,
    "schedule": "on_completion",
    "parallel_execution": true
  },
  "output": {
    "format": "text",
    "max_length": 500,
    "min_length": 50
  },
  "integration": {
    "inject_into_system_prompt": true,
    "injection_key": "conversation_summary",
    "save_output": true
  }
}
```

#### **Recent Exchanges Summarizer**
```json
{
  "target": {
    "type": "recent_turns",
    "turn_count": 3,
    "include_roles": ["user", "assistant"],
    "min_turn_length": 10
  },
  "execution": {
    "model": "llama3.2:latest",
    "temperature": 0.5,
    "max_tokens": 200,
    "schedule": "on_message",
    "parallel_execution": true
  },
  "output": {
    "format": "text",
    "max_length": 300
  },
  "integration": {
    "inject_into_system_prompt": true,
    "injection_key": "recent_context",
    "save_output": true
  }
}
```

#### **Summary of Summaries**
```json
{
  "target": {
    "type": "summary_of_summaries",
    "source_summarizers": ["next_question_suggester", "overall_conversation_summarizer"]
  },
  "execution": {
    "model": "llama3.2:latest",
    "temperature": 0.4,
    "max_tokens": 250,
    "schedule": "on_completion",
    "parallel_execution": false
  },
  "output": {
    "format": "structured",
    "max_length": 400
  },
  "integration": {
    "inject_into_system_prompt": true,
    "injection_key": "meta_summary",
    "save_output": true
  }
}
```

## 🌊 **Streaming Architecture**

### **Core Streaming Concept**
Both **Chat** and **Summarizer** systems provide comprehensive streaming endpoints (WebSockets) that enable real-time, dynamic UI patterns. This allows the UI to choose where data goes and how it's displayed, enabling diverse interface patterns from traditional chat to ticker-style displays.

### **Streaming Endpoints**

#### **Chat Streaming**
```typescript
// WebSocket endpoint: /ws/chat/{chat_id}
interface ChatStreamMessage {
  type: 'chat_stream';
  data: {
    chat_id: string;
    turn_id: string;
    role: 'user' | 'assistant';
    content_chunk: string;        // Streaming content chunk
    is_complete: boolean;         // Whether this is the final chunk
    timestamp: string;
    metadata?: {
      model: string;
      tokens_used: number;
      response_time_ms: number;
    };
  };
}
```

#### **Summarizer Streaming**
```typescript
// WebSocket endpoint: /ws/summarizer/{summarizer_id}
interface SummarizerStreamMessage {
  type: 'summarizer_stream';
  data: {
    summarizer_id: string;
    chat_id: string;
    content_chunk: string;        // Streaming summarizer output
    is_complete: boolean;        // Whether this is the final chunk
    timestamp: string;
    metadata?: {
      model: string;
      tokens_used: number;
      execution_time_ms: number;
    };
  };
}
```

#### **System-Wide Streaming**
```typescript
// WebSocket endpoint: /ws/system
interface SystemStreamMessage {
  type: 'system_status' | 'heartbeat' | 'error';
  data: {
    status: 'healthy' | 'degraded' | 'error';
    timestamp: string;
    message?: string;
    details?: object;
  };
}
```

### **UI Pattern Examples**

#### **Traditional Chat Interface**
```typescript
// Standard chat with summarizer tiles
const ChatInterface = () => {
  const [messages, setMessages] = useState([]);
  const [summarizers, setSummarizers] = useState({});
  
  useEffect(() => {
    // Connect to chat stream
    const chatWs = new WebSocket(`/ws/chat/${chatId}`);
    chatWs.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'chat_stream') {
        updateMessageStream(data.data);
      }
    };
    
    // Connect to summarizer streams
    summarizerIds.forEach(id => {
      const summarizerWs = new WebSocket(`/ws/summarizer/${id}`);
      summarizerWs.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'summarizer_stream') {
          updateSummarizerStream(data.data);
        }
      };
    });
  }, []);
};
```

#### **Ticker-Style Interface**
```typescript
// Top-line ticker for high-level conversation summary
const TickerInterface = () => {
  const [tickerContent, setTickerContent] = useState('');
  
  useEffect(() => {
    // Connect only to conversation summary summarizer
    const ws = new WebSocket('/ws/summarizer/conversation_summary');
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'summarizer_stream') {
        setTickerContent(prev => prev + data.data.content_chunk);
      }
    };
  }, []);
  
  return (
    <div className="ticker">
      <marquee>{tickerContent}</marquee>
    </div>
  );
};
```

#### **Dashboard Interface**
```typescript
// Multi-panel dashboard with different summarizer streams
const DashboardInterface = () => {
  const [panels, setPanels] = useState({});
  
  useEffect(() => {
    // Connect to multiple summarizer streams
    const summarizers = [
      'next_question_suggester',
      'conversation_summary',
      'key_points_extractor',
      'sentiment_analyzer'
    ];
    
    summarizers.forEach(id => {
      const ws = new WebSocket(`/ws/summarizer/${id}`);
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        setPanels(prev => ({
          ...prev,
          [id]: prev[id] + data.data.content_chunk
        }));
      };
    });
  }, []);
  
  return (
    <div className="dashboard">
      {Object.entries(panels).map(([id, content]) => (
        <Panel key={id} title={id} content={content} />
      ))}
    </div>
  );
};
```

### **Streaming Configuration**

#### **Chat Streaming Config**
```typescript
interface ChatStreamingConfig {
  enabled: boolean;
  chunk_size: number;           // Characters per chunk
  chunk_delay_ms: number;      // Delay between chunks
  include_metadata: boolean;    // Include token usage, timing
  compression: boolean;         // Compress large chunks
}
```

#### **Summarizer Streaming Config**
```typescript
interface SummarizerStreamingConfig {
  enabled: boolean;
  chunk_size: number;          // Characters per chunk
  chunk_delay_ms: number;      // Delay between chunks
  include_metadata: boolean;   // Include execution metadata
  compression: boolean;        // Compress large outputs
  real_time: boolean;          // Stream as LLM generates
}
```

### **Streaming Benefits**

#### **Flexibility**
- **UI Choice**: Frontend decides how to display streaming data
- **Multiple Patterns**: Traditional chat, tickers, dashboards, etc.
- **Real-time Updates**: Immediate feedback as content generates
- **Progressive Loading**: Show content as it becomes available

#### **Performance**
- **Reduced Latency**: Start showing content immediately
- **Better UX**: Users see progress instead of waiting
- **Bandwidth Efficiency**: Stream only what's needed
- **Scalability**: WebSocket connections are lightweight

#### **Extensibility**
- **New UI Patterns**: Easy to add new interface types
- **Custom Summarizers**: Any summarizer can stream
- **Third-party Integration**: External systems can consume streams
- **Analytics**: Real-time usage and performance metrics

## 🔄 **System Integration**

### **Chat-Summarizer Interaction**
```typescript
interface ChatSummarizerIntegration {
  // When a new turn is added to a chat
  onNewTurn(chatId: string, turn: ChatTurn): Promise<void>;
  
  // When a chat is completed
  onChatCompletion(chatId: string): Promise<void>;
  
  // Execute summarizers for a chat
  executeSummarizers(chatId: string, trigger: 'message' | 'completion'): Promise<SummarizerResult[]>;
  
  // Get system prompt with injected summaries
  getSystemPromptWithContext(chatId: string, baseSystemPrompt: string): Promise<string>;
}

interface SummarizerResult {
  summarizer_id: string;
  output: string;
  execution_time_ms: number;
  tokens_used: TokenUsage;
  success: boolean;
  error?: string;
  timestamp: timestamp;
}
```

### **System Prompt Injection**
```typescript
interface SystemPromptBuilder {
  buildSystemPrompt(
    basePrompt: string,
    chatId: string,
    summarizerResults: SummarizerResult[]
  ): string;
}

// Example injection format
const injectedPrompt = `
${baseSystemPrompt}

## Additional Context from Summarizers:

### Next Question Suggestion:
${nextQuestionResult.output}

### Recent Context:
${recentContextResult.output}

### Conversation Summary:
${conversationSummaryResult.output}

Use this context to provide more relevant and informed responses.
`;
```

## 🏗️ **Architectural Benefits**

### **Flexibility**
- **JSON Config**: Summarizers can be configured without code changes
- **Target Flexibility**: Can summarize any part of conversations
- **Execution Flexibility**: Multiple scheduling and execution options
- **Integration Flexibility**: Multiple ways to integrate results

### **Traceability**
- **Complete API Logging**: Every API call is fully logged
- **System Prompt Context**: Shows exactly what was injected
- **Execution Metadata**: Performance and usage tracking
- **Audit Trail**: Complete history of all operations

### **Scalability**
- **Parallel Execution**: Summarizers can run concurrently
- **Configurable Limits**: Performance and resource limits
- **Multi-tenant**: Complete isolation between organizations
- **Extensible**: Easy to add new summarizer types

### **Maintainability**
- **Atomic Components**: Clear separation of concerns
- **Standardized Interfaces**: Consistent data models
- **Configuration-Driven**: Behavior controlled by config
- **Testable**: Clear interfaces for unit testing

## 🏛️ **Production Architecture**

### **Technology Stack**
```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   React/Chakra  │────│   FastAPI        │────│   Supabase      │
│   Frontend      │    │   Backend         │    │   Database      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                       ┌──────────────────┐
                       │ OpenAI-Compatible │
                       │ LLM Integration   │
                       │ (Llama/GPT/Grok) │
                       └──────────────────┘
```

### **Deployment Architecture**
- **Frontend**: Vercel (React/Chakra UI with streaming WebSockets)
- **Backend**: Railway (FastAPI with WebSocket support)
- **Database**: Supabase (PostgreSQL with real-time subscriptions)
- **AI Service**: OpenAI-compatible LLM (Llama/GPT/Grok via library)

### **Multi-tenant Extensibility**

#### **Design Philosophy**
- **Start Simple**: Single-tenant initially for rapid development
- **Supabase Advantage**: Multi-tenancy comes "for free" with RLS
- **Future-Proof**: All tables include `organization_id` for easy extension
- **Trade-off**: Simplicity now vs. multi-tenancy complexity later

#### **Implementation Strategy**
```sql
-- All tables include organization_id for future multi-tenancy
CREATE TABLE chats (
    id UUID PRIMARY KEY,
    organization_id UUID,  -- Future multi-tenancy
    user_id UUID,
    title VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Supabase RLS provides multi-tenancy "for free"
ALTER TABLE chats ENABLE ROW LEVEL SECURITY;

-- Single tenant initially (organization_id = 'default')
CREATE POLICY "Single tenant access" ON chats
    FOR ALL USING (organization_id = 'default'::uuid);

-- Future multi-tenant policy (when needed)
-- CREATE POLICY "Organization isolation" ON chats
--     FOR ALL USING (organization_id = auth.jwt() ->> 'organization_id');
```

#### **Benefits of This Approach**
- **Development Speed**: No multi-tenancy complexity initially
- **Supabase RLS**: Automatic isolation when enabled
- **Easy Migration**: Add organization management when needed
- **Cost Effective**: Start with single tenant, scale to multi-tenant

### **OpenAI-Compatible LLM Integration**

#### **Requirement**
- **OpenAI-Compatible API**: All LLM interactions use OpenAI-compatible endpoints
- **Provider Abstraction**: Library abstracts provider differences (Llama/GPT/Grok)
- **Easy Switching**: Change providers via configuration without code changes
- **Future-Proof**: Ready for GPT-5, Grok, Claude, etc.

#### **Recommended Library**
```python
# Using openai-compatible library (e.g., litellm, openai, or custom wrapper)
from openai import OpenAI

# Provider abstraction
class LLMProvider:
    def __init__(self, provider: str, api_key: str, base_url: str = None):
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url or self._get_base_url(provider)
        )
    
    def _get_base_url(self, provider: str) -> str:
        providers = {
            'openai': 'https://api.openai.com/v1',
            'ollama': 'http://localhost:11434/v1',
            'groq': 'https://api.groq.com/openai/v1',
            'anthropic': 'https://api.anthropic.com/v1'
        }
        return providers.get(provider, 'https://api.openai.com/v1')
    
    async def create_completion(self, messages: list, **kwargs):
        return await self.client.chat.completions.create(
            messages=messages,
            **kwargs
        )
```

#### **Configuration**
```python
# Environment-based provider selection
LLM_PROVIDER = "ollama"  # or "openai", "groq", "anthropic"
LLM_API_KEY = "your-api-key"
LLM_BASE_URL = "http://localhost:11434/v1"  # Ollama default
LLM_MODEL = "llama3.2:latest"  # or "gpt-4", "grok-1", etc.
```

#### **Benefits**
- **Provider Flexibility**: Switch between Llama, GPT, Grok, Claude
- **Cost Optimization**: Use cheapest provider for each use case
- **Future-Proof**: Ready for new models (GPT-5, etc.)
- **Consistent API**: Same interface regardless of provider
- **Easy Testing**: Mock OpenAI-compatible responses

### **Streaming Infrastructure**
- **WebSocket Connections**: Real-time chat and summarizer streams
- **Connection Management**: Automatic reconnection and error handling
- **Scalability**: Horizontal scaling with load balancing
- **Performance**: Optimized for low latency and high throughput

---

**This consolidated architecture provides a complete, production-ready foundation with streaming capabilities that enable flexible UI patterns from traditional chat to ticker-style displays.** 🚀

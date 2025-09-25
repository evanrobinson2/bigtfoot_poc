# Dreamsmith Migration Guide

## 🎯 **Migration Overview**

This guide covers migrating from the current Dreamsmith Standalone POC to the production-ready Dreamsmith system. The migration preserves all existing functionality while adding production-grade features.

## 📋 **Migration Checklist**

### **Pre-Migration**
- [ ] Backup existing data and configurations
- [ ] Review current summarizer configurations
- [ ] Document custom modifications
- [ ] Test migration in development environment
- [ ] Plan maintenance window for production migration

### **Data Migration**
- [ ] Export conversations from file-based storage
- [ ] Export summarizer configurations
- [ ] Export user data and settings
- [ ] Import data into Supabase database
- [ ] Verify data integrity and completeness

### **Configuration Migration**
- [ ] Update summarizer configurations to new format
- [ ] Migrate custom system prompts
- [ ] Update API endpoints and authentication
- [ ] Configure new environment variables
- [ ] Test all functionality post-migration

## 🔄 **Migration Phases**

### **Phase 1: Data Export**

#### **Export Conversations**
```python
# migration/export_conversations.py
import json
import os
from pathlib import Path
from dreamsmith_standalone.conversation_manager import ConversationManager

def export_conversations():
    """Export all conversations from file-based storage"""
    conversation_manager = ConversationManager()
    conversations = conversation_manager.conversations
    
    export_data = {
        "conversations": [],
        "export_timestamp": "2025-01-01T00:00:00Z",
        "version": "1.0"
    }
    
    for conv_id, conversation in conversations.items():
        conv_data = {
            "id": conv_id,
            "title": conversation.title,
            "created_at": conversation.created_at.isoformat(),
            "updated_at": conversation.updated_at.isoformat(),
            "messages": []
        }
        
        for message in conversation.messages:
            conv_data["messages"].append({
                "role": message.role,
                "content": message.content,
                "timestamp": message.timestamp.isoformat(),
                "system_prompt_context": getattr(message, 'system_prompt_context', None)
            })
        
        export_data["conversations"].append(conv_data)
    
    # Save to file
    with open("conversations_export.json", "w") as f:
        json.dump(export_data, f, indent=2)
    
    print(f"Exported {len(conversations)} conversations")

if __name__ == "__main__":
    export_conversations()
```

#### **Export Summarizer Configurations**
```python
# migration/export_summarizers.py
import json
import os
from pathlib import Path
from dreamsmith_standalone.summarizer_system import SummarizerSystem

def export_summarizers():
    """Export all summarizer configurations"""
    summarizer_system = SummarizerSystem()
    
    export_data = {
        "summarizers": [],
        "export_timestamp": "2025-01-01T00:00:00Z",
        "version": "1.0"
    }
    
    for summarizer_id, config in summarizer_system.configurations.items():
        summarizer_data = {
            "id": summarizer_id,
            "name": config.get("name", summarizer_id),
            "enabled": config.get("enabled", True),
            "system_prompt": config.get("system_prompt", ""),
            "model": config.get("model", "llama3.2:latest"),
            "max_tokens": config.get("max_tokens", 150),
            "temperature": config.get("temperature", 0.7),
            "schedule": config.get("schedule", "on_message"),
            "inject_output": config.get("inject_output", True),
            "last_output": config.get("last_output")
        }
        
        export_data["summarizers"].append(summarizer_data)
    
    # Save to file
    with open("summarizers_export.json", "w") as f:
        json.dump(export_data, f, indent=2)
    
    print(f"Exported {len(summarizer_system.configurations)} summarizers")

if __name__ == "__main__":
    export_summarizers()
```

#### **Export Saved States**
```python
# migration/export_saved_states.py
import json
import os
from pathlib import Path

def export_saved_states():
    """Export all saved summarizer states"""
    states_dir = Path("storage/summarizer_states")
    
    if not states_dir.exists():
        print("No saved states directory found")
        return
    
    export_data = {
        "saved_states": [],
        "export_timestamp": "2025-01-01T00:00:00Z",
        "version": "1.0"
    }
    
    for state_file in states_dir.glob("*.json"):
        with open(state_file, "r") as f:
            state_data = json.load(f)
        
        export_data["saved_states"].append({
            "file_name": state_file.name,
            "data": state_data
        })
    
    # Save to file
    with open("saved_states_export.json", "w") as f:
        json.dump(export_data, f, indent=2)
    
    print(f"Exported {len(export_data['saved_states'])} saved states")

if __name__ == "__main__":
    export_saved_states()
```

### **Phase 2: Data Transformation**

#### **Transform Conversations to New Format**
```python
# migration/transform_conversations.py
import json
from datetime import datetime
from dreamsmith.core.models import Chat, ChatTurn, APICallTrace, SystemPromptContext

def transform_conversations():
    """Transform exported conversations to new format"""
    with open("conversations_export.json", "r") as f:
        export_data = json.load(f)
    
    transformed_conversations = []
    
    for conv_data in export_data["conversations"]:
        # Create new Chat object
        chat = {
            "id": conv_data["id"],
            "user_id": "migrated_user",  # Default user for migration
            "organization_id": "migrated_org",  # Default org for migration
            "title": conv_data["title"],
            "created_at": conv_data["created_at"],
            "updated_at": conv_data["updated_at"],
            "metadata": {
                "model": "llama3.2:latest",
                "temperature": 0.7,
                "migration_source": "standalone_poc"
            }
        }
        
        # Transform messages to new format
        turns = []
        for i, message in enumerate(conv_data["messages"]):
            # Create API call trace (reconstructed from available data)
            api_call = {
                "model": "llama3.2:latest",
                "temperature": 0.7,
                "max_tokens": 150,
                "system_prompt": message.get("system_prompt_context", {}).get("base_system_prompt", "You are a helpful assistant"),
                "user_prompt": message["content"] if message["role"] == "user" else "",
                "response_time_ms": 1000,  # Default value
                "tokens_used": {
                    "prompt_tokens": len(message["content"].split()) * 1.3,  # Estimate
                    "completion_tokens": len(message["content"].split()) * 1.3 if message["role"] == "assistant" else 0,
                    "total_tokens": len(message["content"].split()) * 1.3
                },
                "api_provider": "ollama",
                "api_version": "1.0"
            }
            
            # Create system prompt context
            system_context = {
                "base_system_prompt": message.get("system_prompt_context", {}).get("base_system_prompt", "You are a helpful assistant"),
                "injected_summaries": message.get("system_prompt_context", {}).get("injected_summaries", {}),
                "conversation_context": "",
                "user_preferences": {}
            }
            
            turn = {
                "id": f"{conv_data['id']}_turn_{i+1}",
                "chat_id": conv_data["id"],
                "turn_number": i + 1,
                "role": message["role"],
                "content": message["content"],
                "timestamp": message["timestamp"],
                "api_call": api_call,
                "system_prompt_context": system_context
            }
            
            turns.append(turn)
        
        chat["turns"] = turns
        transformed_conversations.append(chat)
    
    # Save transformed data
    with open("conversations_transformed.json", "w") as f:
        json.dump(transformed_conversations, f, indent=2)
    
    print(f"Transformed {len(transformed_conversations)} conversations")

if __name__ == "__main__":
    transform_conversations()
```

#### **Transform Summarizers to New Format**
```python
# migration/transform_summarizers.py
import json
from dreamsmith.core.models import Summarizer, SummarizerConfig

def transform_summarizers():
    """Transform exported summarizers to new format"""
    with open("summarizers_export.json", "r") as f:
        export_data = json.load(f)
    
    transformed_summarizers = []
    
    for summarizer_data in export_data["summarizers"]:
        # Determine target type based on summarizer ID
        target_type = "recent_turns"  # Default
        if "overall" in summarizer_data["id"]:
            target_type = "full_conversation"
        elif "last" in summarizer_data["id"]:
            target_type = "recent_turns"
        elif "next" in summarizer_data["id"]:
            target_type = "recent_turns"
        
        # Create new summarizer config
        config = {
            "target": {
                "type": target_type,
                "turn_count": 5 if target_type == "recent_turns" else None,
                "include_roles": ["user", "assistant"]
            },
            "execution": {
                "model": summarizer_data["model"],
                "temperature": summarizer_data["temperature"],
                "max_tokens": summarizer_data["max_tokens"],
                "schedule": summarizer_data["schedule"],
                "parallel_execution": True,
                "retry_on_failure": True,
                "max_retries": 3
            },
            "output": {
                "format": "text",
                "max_length": summarizer_data["max_tokens"],
                "include_timestamp": True,
                "include_metadata": False
            },
            "integration": {
                "inject_into_system_prompt": summarizer_data["inject_output"],
                "injection_key": summarizer_data["id"],
                "save_output": True,
                "save_to_file": False
            }
        }
        
        summarizer = {
            "id": summarizer_data["id"],
            "organization_id": "migrated_org",
            "name": summarizer_data["name"],
            "description": f"Migrated from standalone POC",
            "enabled": summarizer_data["enabled"],
            "system_prompt": summarizer_data["system_prompt"],
            "config": config,
            "created_at": "2025-01-01T00:00:00Z",
            "updated_at": "2025-01-01T00:00:00Z",
            "last_output": summarizer_data.get("last_output")
        }
        
        transformed_summarizers.append(summarizer)
    
    # Save transformed data
    with open("summarizers_transformed.json", "w") as f:
        json.dump(transformed_summarizers, f, indent=2)
    
    print(f"Transformed {len(transformed_summarizers)} summarizers")

if __name__ == "__main__":
    transform_summarizers()
```

### **Phase 3: Database Import**

#### **Import to Supabase**
```python
# migration/import_to_supabase.py
import json
import asyncio
from supabase import create_client, Client
from dreamsmith.core.database import get_supabase_client

async def import_conversations():
    """Import transformed conversations to Supabase"""
    supabase = get_supabase_client()
    
    with open("conversations_transformed.json", "r") as f:
        conversations = json.load(f)
    
    imported_count = 0
    
    for conversation in conversations:
        try:
            # Insert chat
            chat_response = supabase.table("chats").insert({
                "id": conversation["id"],
                "user_id": conversation["user_id"],
                "organization_id": conversation["organization_id"],
                "title": conversation["title"],
                "created_at": conversation["created_at"],
                "updated_at": conversation["updated_at"],
                "metadata": conversation["metadata"]
            }).execute()
            
            # Insert turns
            for turn in conversation["turns"]:
                turn_response = supabase.table("chat_turns").insert({
                    "id": turn["id"],
                    "chat_id": turn["chat_id"],
                    "turn_number": turn["turn_number"],
                    "role": turn["role"],
                    "content": turn["content"],
                    "timestamp": turn["timestamp"],
                    "api_call": turn["api_call"],
                    "system_prompt_context": turn["system_prompt_context"]
                }).execute()
            
            imported_count += 1
            print(f"Imported conversation: {conversation['title']}")
            
        except Exception as e:
            print(f"Error importing conversation {conversation['id']}: {e}")
    
    print(f"Successfully imported {imported_count} conversations")

async def import_summarizers():
    """Import transformed summarizers to Supabase"""
    supabase = get_supabase_client()
    
    with open("summarizers_transformed.json", "r") as f:
        summarizers = json.load(f)
    
    imported_count = 0
    
    for summarizer in summarizers:
        try:
            response = supabase.table("summarizers").insert({
                "id": summarizer["id"],
                "organization_id": summarizer["organization_id"],
                "name": summarizer["name"],
                "description": summarizer["description"],
                "enabled": summarizer["enabled"],
                "system_prompt": summarizer["system_prompt"],
                "config": summarizer["config"],
                "created_at": summarizer["created_at"],
                "updated_at": summarizer["updated_at"],
                "last_output": summarizer.get("last_output")
            }).execute()
            
            imported_count += 1
            print(f"Imported summarizer: {summarizer['name']}")
            
        except Exception as e:
            print(f"Error importing summarizer {summarizer['id']}: {e}")
    
    print(f"Successfully imported {imported_count} summarizers")

async def main():
    """Run complete import process"""
    print("Starting data import to Supabase...")
    
    await import_conversations()
    await import_summarizers()
    
    print("Data import completed!")

if __name__ == "__main__":
    asyncio.run(main())
```

### **Phase 4: Configuration Updates**

#### **Update Environment Variables**
```bash
# .env.production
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

# Migration
MIGRATION_MODE=false
MIGRATION_DATA_PATH=/path/to/migration/data
```

#### **Update API Endpoints**
```python
# Update frontend API calls
# Old: http://localhost:8003/api/conversations
# New: https://api.dreamsmith.ai/v1/conversations

# Update WebSocket connections
# Old: ws://localhost:8003/ws
# New: wss://api.dreamsmith.ai/v1/ws
```

## 🔍 **Migration Validation**

### **Data Integrity Checks**
```python
# migration/validate_migration.py
import json
import asyncio
from supabase import create_client

async def validate_migration():
    """Validate migrated data integrity"""
    supabase = create_client(
        "https://your-project.supabase.co",
        "your-service-role-key"
    )
    
    # Check conversation count
    conversations_response = supabase.table("chats").select("id").execute()
    print(f"Migrated conversations: {len(conversations_response.data)}")
    
    # Check turn count
    turns_response = supabase.table("chat_turns").select("id").execute()
    print(f"Migrated turns: {len(turns_response.data)}")
    
    # Check summarizer count
    summarizers_response = supabase.table("summarizers").select("id").execute()
    print(f"Migrated summarizers: {len(summarizers_response.data)}")
    
    # Validate sample conversation
    sample_conv = supabase.table("chats").select("*").limit(1).execute()
    if sample_conv.data:
        conv_id = sample_conv.data[0]["id"]
        turns = supabase.table("chat_turns").select("*").eq("chat_id", conv_id).execute()
        print(f"Sample conversation '{conv_id}' has {len(turns.data)} turns")
        
        # Check API call traceability
        for turn in turns.data:
            if turn["api_call"]:
                print(f"Turn {turn['turn_number']} has API call trace: {turn['api_call']['model']}")
    
    print("Migration validation completed!")

if __name__ == "__main__":
    asyncio.run(validate_migration())
```

### **Functionality Testing**
```python
# migration/test_migrated_functionality.py
import asyncio
from dreamsmith.core.api import DreamsmithAPI

async def test_migrated_functionality():
    """Test core functionality after migration"""
    api = DreamsmithAPI(base_url="https://api.dreamsmith.ai/v1")
    
    # Test authentication
    auth_response = await api.auth.login("test@example.com", "password")
    assert auth_response.status_code == 200
    token = auth_response.json()["access_token"]
    
    # Test conversation retrieval
    conversations_response = await api.conversations.list(token=token)
    assert conversations_response.status_code == 200
    conversations = conversations_response.json()["conversations"]
    print(f"Retrieved {len(conversations)} conversations")
    
    # Test message sending
    if conversations:
        conv_id = conversations[0]["id"]
        message_response = await api.conversations.send_message(
            conv_id, "Test message after migration", token=token
        )
        assert message_response.status_code == 200
        print("Message sending works!")
    
    # Test summarizer functionality
    summarizers_response = await api.summarizers.list(token=token)
    assert summarizers_response.status_code == 200
    summarizers = summarizers_response.json()["summarizers"]
    print(f"Retrieved {len(summarizers)} summarizers")
    
    print("All functionality tests passed!")

if __name__ == "__main__":
    asyncio.run(test_migrated_functionality())
```

## 🚨 **Rollback Plan**

### **Rollback Procedures**
```bash
# 1. Stop new production system
systemctl stop dreamsmith-production

# 2. Restore old system
systemctl start dreamsmith-standalone

# 3. Restore old data
cp -r backup/conversations/* storage/conversations/
cp -r backup/summarizers/* config/summarizers/

# 4. Verify rollback
curl http://localhost:8003/api/summarizers
```

### **Rollback Triggers**
- Data integrity issues
- Performance degradation > 50%
- Critical functionality failures
- User authentication problems
- API endpoint failures

## 📊 **Migration Metrics**

### **Success Criteria**
- **Data Integrity**: 100% of conversations migrated
- **Functionality**: All core features working
- **Performance**: Response times within 10% of baseline
- **User Experience**: No user-reported issues
- **Uptime**: 99.9% availability during migration

### **Monitoring During Migration**
- **API Response Times**: Monitor for degradation
- **Database Performance**: Query times and connection counts
- **Error Rates**: Track 4xx and 5xx responses
- **User Activity**: Monitor user engagement metrics
- **System Resources**: CPU, memory, and disk usage

## 🔧 **Post-Migration Tasks**

### **Immediate Tasks**
- [ ] Verify all data migrated correctly
- [ ] Test all API endpoints
- [ ] Validate WebSocket functionality
- [ ] Check summarizer execution
- [ ] Monitor system performance

### **Follow-up Tasks**
- [ ] Update documentation
- [ ] Train users on new features
- [ ] Monitor for issues
- [ ] Optimize performance
- [ ] Plan next feature releases

---

**This migration guide ensures a smooth transition from the POC to production while preserving all existing functionality and data.** 🚀

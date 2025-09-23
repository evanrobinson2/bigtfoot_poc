# OpenWebUI Programmatic Control for Multi-Agent Story Generation

## Overview
This document explains how to programmatically control OpenWebUI to create a multi-agent story generation system where the Narrator agent can create conversations with specialized agents, send messages, and manage the user experience.

## Core API Endpoints

### 1. Create New Chat Session
```python
import requests
import json

def create_chat(model="llama3.1:latest", title="Story Generation"):
    """Create a new chat session in OpenWebUI"""
    url = "http://localhost:8080/api/v1/chats/new"
    headers = {
        "Authorization": "Bearer YOUR_API_KEY",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model,
        "title": title,
        "messages": []
    }
    
    response = requests.post(url, json=payload, headers=headers)
    if response.status_code == 200:
        return response.json().get("id")
    else:
        raise Exception(f"Failed to create chat: {response.text}")

# Usage
narrator_chat_id = create_chat("llama3.1:latest", "Dreamsmith Narrator")
```

### 2. Set System Prompt
```python
def set_system_prompt(chat_id, system_prompt):
    """Set system prompt for a chat session"""
    url = f"http://localhost:8080/api/v1/chats/{chat_id}/messages"
    headers = {
        "Authorization": "Bearer YOUR_API_KEY",
        "Content-Type": "application/json"
    }
    
    payload = {
        "content": system_prompt,
        "role": "system"
    }
    
    response = requests.post(url, json=payload, headers=headers)
    return response.status_code == 200

# Usage
narrator_system_prompt = """You are the Dreamsmith Narrator, a master storyteller and coordinator. 
Your role is to:
1. Guide users through creating stories
2. Coordinate with specialized expert agents when needed
3. Maintain story continuity and flow
4. Provide an engaging, magical storytelling experience

When you need specialized help, you can create conversations with expert agents:
- Character Creator: For character development
- Image Generator: For visual storytelling
- Plot Developer: For story structure
- Dialogue Writer: For character voice
- Consistency Checker: For story coherence
- Style Expert: For tone and aesthetic

Always maintain the magical, collaborative spirit of storytelling."""

set_system_prompt(narrator_chat_id, narrator_system_prompt)
```

### 3. Send Messages
```python
def send_message(chat_id, content, role="user"):
    """Send a message to a chat session"""
    url = f"http://localhost:8080/api/v1/chats/{chat_id}/messages"
    headers = {
        "Authorization": "Bearer YOUR_API_KEY",
        "Content-Type": "application/json"
    }
    
    payload = {
        "content": content,
        "role": role
    }
    
    response = requests.post(url, json=payload, headers=headers)
    return response.status_code == 200

# Usage
send_message(narrator_chat_id, "I want to create a story about a magical forest adventure", "user")
```

### 4. Get AI Response
```python
def get_ai_response(chat_id, model="llama3.1:latest"):
    """Trigger AI response and get the completion"""
    url = "http://localhost:8080/api/v1/chat/completions"
    headers = {
        "Authorization": "Bearer YOUR_API_KEY",
        "Content-Type": "application/json"
    }
    
    # First, get the current messages
    messages_url = f"http://localhost:8080/api/v1/chats/{chat_id}"
    messages_response = requests.get(messages_url, headers=headers)
    messages = messages_response.json().get("messages", [])
    
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "chat_id": chat_id
    }
    
    response = requests.post(url, json=payload, headers=headers)
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(f"Failed to get AI response: {response.text}")

# Usage
ai_response = get_ai_response(narrator_chat_id)
print(ai_response["choices"][0]["message"]["content"])
```

## Multi-Agent Orchestration

### 1. Agent Manager Class
```python
class DreamsmithAgentManager:
    def __init__(self, base_url="http://localhost:8080", api_key="YOUR_API_KEY"):
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        self.agents = {}
        self.story_state = {}
    
    def create_agent(self, agent_type, model="llama3.1:latest"):
        """Create a specialized agent"""
        system_prompts = {
            "character_creator": """You are a Character Creator expert. Your role is to:
            - Create detailed character profiles with backgrounds, motivations, and growth arcs
            - Maintain character consistency throughout the story
            - Suggest character interactions and development
            - Provide rich, three-dimensional characters that enhance the narrative""",
            
            "image_generator": """You are an Image Generator expert. Your role is to:
            - Create compelling visual descriptions for story illustrations
            - Generate DALL-E prompts that capture the story's mood and aesthetic
            - Maintain visual consistency across all illustrations
            - Design scene compositions that enhance the narrative""",
            
            "plot_developer": """You are a Plot Developer expert. Your role is to:
            - Create engaging story structures with proper pacing
            - Develop conflict, tension, and resolution
            - Suggest plot twists and story developments
            - Ensure the narrative flows logically and compellingly""",
            
            "dialogue_writer": """You are a Dialogue Writer expert. Your role is to:
            - Write authentic, character-specific dialogue
            - Maintain consistent character voices
            - Develop character relationships through conversation
            - Create dialogue that advances plot and reveals character""",
            
            "consistency_checker": """You are a Consistency Checker expert. Your role is to:
            - Ensure story continuity and logical flow
            - Identify plot holes and inconsistencies
            - Maintain character consistency
            - Suggest corrections and improvements""",
            
            "style_expert": """You are a Style Expert. Your role is to:
            - Maintain consistent tone and style throughout the story
            - Ensure age-appropriate content
            - Develop and maintain visual aesthetic guidelines
            - Adapt style to different story types and audiences"""
        }
        
        chat_id = self.create_chat(f"{agent_type.title()} Agent", model)
        self.set_system_prompt(chat_id, system_prompts[agent_type])
        
        self.agents[agent_type] = {
            "chat_id": chat_id,
            "model": model,
            "type": agent_type
        }
        
        return chat_id
    
    def create_chat(self, title, model="llama3.1:latest"):
        """Create a new chat session"""
        url = f"{self.base_url}/api/v1/chats/new"
        payload = {
            "model": model,
            "title": title,
            "messages": []
        }
        
        response = requests.post(url, json=payload, headers=self.headers)
        if response.status_code == 200:
            return response.json().get("id")
        else:
            raise Exception(f"Failed to create chat: {response.text}")
    
    def set_system_prompt(self, chat_id, system_prompt):
        """Set system prompt for a chat"""
        url = f"{self.base_url}/api/v1/chats/{chat_id}/messages"
        payload = {
            "content": system_prompt,
            "role": "system"
        }
        
        response = requests.post(url, json=payload, headers=self.headers)
        return response.status_code == 200
    
    def send_message(self, chat_id, content, role="user"):
        """Send message to a chat"""
        url = f"{self.base_url}/api/v1/chats/{chat_id}/messages"
        payload = {
            "content": content,
            "role": role
        }
        
        response = requests.post(url, json=payload, headers=self.headers)
        return response.status_code == 200
    
    def get_ai_response(self, chat_id, model="llama3.1:latest"):
        """Get AI response from a chat"""
        url = f"{self.base_url}/api/v1/chat/completions"
        
        # Get current messages
        messages_url = f"{self.base_url}/api/v1/chats/{chat_id}"
        messages_response = requests.get(messages_url, headers=self.headers)
        messages = messages_response.json().get("messages", [])
        
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "chat_id": chat_id
        }
        
        response = requests.post(url, json=payload, headers=self.headers)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            raise Exception(f"Failed to get AI response: {response.text}")
    
    def consult_agent(self, agent_type, question, context=None):
        """Consult a specialized agent"""
        if agent_type not in self.agents:
            self.create_agent(agent_type)
        
        agent_chat_id = self.agents[agent_type]["chat_id"]
        
        # Add context if provided
        if context:
            context_message = f"Story Context: {context}"
            self.send_message(agent_chat_id, context_message, "user")
        
        # Send the question
        self.send_message(agent_chat_id, question, "user")
        
        # Get response
        response = self.get_ai_response(agent_chat_id)
        return response
```

### 2. Story Generation Workflow
```python
def create_story_workflow():
    """Example workflow for story generation"""
    manager = DreamsmithAgentManager()
    
    # Create narrator chat
    narrator_chat_id = manager.create_chat("Dreamsmith Narrator", "llama3.1:latest")
    narrator_prompt = """You are the Dreamsmith Narrator, a master storyteller and coordinator..."""
    manager.set_system_prompt(narrator_chat_id, narrator_prompt)
    
    # User starts story
    user_input = "I want to create a story about a magical forest adventure"
    manager.send_message(narrator_chat_id, user_input, "user")
    
    # Get narrator response
    narrator_response = manager.get_ai_response(narrator_chat_id)
    print(f"Narrator: {narrator_response}")
    
    # Narrator decides to consult Character Creator
    character_question = "I need to create a main character for a magical forest adventure. What kind of character would work well?"
    character_response = manager.consult_agent("character_creator", character_question)
    print(f"Character Creator: {character_response}")
    
    # Narrator continues with character info
    character_context = f"Character suggestion: {character_response}"
    plot_question = "Now I need to develop the plot. What kind of adventure should this character have in the magical forest?"
    plot_response = manager.consult_agent("plot_developer", plot_question, character_context)
    print(f"Plot Developer: {plot_response}")
    
    # Narrator gets image suggestion
    image_question = "I need to create an illustration for the opening scene of this magical forest adventure. What should it show?"
    image_response = manager.consult_agent("image_generator", image_question)
    print(f"Image Generator: {image_response}")
    
    # Continue the story...
    return narrator_chat_id, manager
```

## Advanced Features

### 1. Story State Management
```python
class StoryState:
    def __init__(self):
        self.characters = {}
        self.plot_points = []
        self.images = []
        self.style_guidelines = {}
        self.current_scene = None
    
    def add_character(self, name, details):
        self.characters[name] = details
    
    def add_plot_point(self, point):
        self.plot_points.append(point)
    
    def add_image(self, description, prompt):
        self.images.append({
            "description": description,
            "prompt": prompt,
            "timestamp": datetime.now()
        })
    
    def get_context(self):
        """Get current story context for agents"""
        return {
            "characters": self.characters,
            "plot_points": self.plot_points,
            "images": self.images,
            "style_guidelines": self.style_guidelines,
            "current_scene": self.current_scene
        }
```

### 2. Automated Agent Coordination
```python
def automated_story_generation(user_input, manager):
    """Automated story generation with agent coordination"""
    story_state = StoryState()
    
    # Create narrator
    narrator_chat_id = manager.create_chat("Dreamsmith Narrator")
    manager.set_system_prompt(narrator_chat_id, narrator_prompt)
    
    # Process user input
    manager.send_message(narrator_chat_id, user_input, "user")
    narrator_response = manager.get_ai_response(narrator_chat_id)
    
    # Analyze what agents are needed
    analysis_prompt = f"""Analyze this story request and determine which expert agents are needed:
    User Request: {user_input}
    Current Response: {narrator_response}
    
    Available agents: character_creator, image_generator, plot_developer, dialogue_writer, consistency_checker, style_expert
    
    Return a JSON list of agents needed and what to ask them."""
    
    # Use a simple analysis (could be enhanced with another AI call)
    needed_agents = ["character_creator", "plot_developer", "image_generator"]
    
    # Consult each agent
    for agent_type in needed_agents:
        context = story_state.get_context()
        question = f"Help develop this story: {user_input}"
        response = manager.consult_agent(agent_type, question, context)
        
        # Update story state based on response
        if agent_type == "character_creator":
            story_state.add_character("main_character", response)
        elif agent_type == "plot_developer":
            story_state.add_plot_point(response)
        elif agent_type == "image_generator":
            story_state.add_image("opening_scene", response)
    
    return narrator_chat_id, story_state
```

## Usage Example

```python
# Initialize the system
manager = DreamsmithAgentManager()

# Create a story
narrator_chat_id, story_state = automated_story_generation(
    "I want to create a story about a brave little rabbit who discovers a magical door in the forest",
    manager
)

# The system will automatically:
# 1. Create the narrator chat
# 2. Consult character creator for rabbit details
# 3. Consult plot developer for story structure
# 4. Consult image generator for visual elements
# 5. Maintain story state and context
# 6. Provide a cohesive story experience
```

## Key Benefits

1. **Programmatic Control**: Full control over OpenWebUI through API
2. **Agent Orchestration**: Automated coordination between specialized agents
3. **State Management**: Maintains story context across agent interactions
4. **Scalable**: Easy to add new agent types
5. **Testable**: Each agent can be tested independently
6. **Flexible**: Can adapt workflow based on story needs

This approach gives you complete programmatic control over the OpenWebUI interface while maintaining the multi-agent conversation system for story generation.

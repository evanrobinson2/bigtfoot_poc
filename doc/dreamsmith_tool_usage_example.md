# Dreamsmith Tool Usage Example

## How the LLM Uses the Dreamsmith Tool

The beauty of this approach is that the LLM can **describe** the multi-agent setup it wants, and the tool will **execute** it programmatically. Here's how it works:

## Example Conversation Flow

### 1. User Starts Story
```
User: "I want to create a magical forest adventure story"
```

### 2. LLM Decides to Set Up Agents
The LLM can now call the tool to set up the multi-agent system:

```python
# LLM calls the tool
await setup_story_agents(story_type="general")
```

**Result**: Creates 6 specialized agents (Character Creator, Image Generator, Plot Developer, Dialogue Writer, Consistency Checker, Style Expert)

### 3. LLM Orchestrates Agent Collaboration
The LLM can set up specific collaboration patterns:

```python
# LLM sets up collaboration between Character Creator and Dialogue Writer
collaboration_config = CollaborationConfig(
    agent_pairs=[["character_creator", "dialogue_writer"]],
    max_cycles=3,
    collaboration_prompt="Work together to create a character with authentic dialogue patterns"
)

await setup_collaboration(collaboration_config)
```

### 4. LLM Runs the Collaboration
```python
# LLM runs the collaboration
await run_collaboration(session_id, "Create a brave rabbit character who speaks in a unique way")
```

**Result**: Character Creator and Dialogue Writer work together for 3 cycles, each building on the other's work.

### 5. LLM Consults Individual Agents
```python
# LLM consults Image Generator
await consult_agent("image_generator", "Create an illustration for the opening forest scene", story_context)

# LLM consults Plot Developer  
await consult_agent("plot_developer", "Develop the main conflict for this forest adventure", story_context)
```

### 6. LLM Coordinates Everything
The LLM receives all the agent responses and coordinates them into a cohesive story experience for the user.

## Advanced Orchestration Examples

### Example 1: Complex Multi-Agent Workflow
```python
# LLM can describe a complex workflow
"""
I want to create a story with these steps:
1. Character Creator and Plot Developer collaborate for 5 cycles on the main character and plot
2. Then Image Generator creates 3 key illustrations
3. Then Dialogue Writer and Style Expert work together to refine the dialogue and tone
4. Finally, Consistency Checker reviews everything
"""

# The LLM can call the tool to execute this:
await setup_collaboration(CollaborationConfig(
    agent_pairs=[["character_creator", "plot_developer"]],
    max_cycles=5
))

await run_collaboration(session_id, "Create main character and plot for magical forest adventure")

# Then continue with other agents...
```

### Example 2: Dynamic Agent Selection
```python
# LLM can dynamically decide which agents to use based on story type
if story_type == "children":
    await setup_story_agents("children")  # Uses child-friendly agents
elif story_type == "sci-fi":
    # LLM can create custom agents for sci-fi
    await create_agent(AgentConfig(
        name="Sci-Fi World Builder",
        type="world_builder",
        system_prompt="You are a sci-fi world building expert..."
    ))
```

### Example 3: Iterative Refinement
```python
# LLM can set up iterative refinement
"""
I want the Character Creator and Dialogue Writer to go back and forth 
for 10 cycles, each improving on the other's work
"""

await setup_collaboration(CollaborationConfig(
    agent_pairs=[["character_creator", "dialogue_writer"]],
    max_cycles=10,
    collaboration_prompt="Each agent should improve and refine the other's work"
))

await run_collaboration(session_id, "Refine the main character and their dialogue")
```

## The Magic: LLM as Orchestrator

The key insight is that the **LLM becomes the orchestrator** that:

1. **Describes** what kind of collaboration it wants
2. **Calls the tool** to set up the multi-agent system
3. **Coordinates** the responses from all agents
4. **Presents** a seamless experience to the user

## Example Complete Workflow

```
User: "Create a bedtime story about a brave little mouse"

LLM: "I'll set up a team of story experts to help create your bedtime story!"

[LLM calls tool]
await setup_story_agents("children")

[LLM calls tool]  
await setup_collaboration(CollaborationConfig(
    agent_pairs=[["character_creator", "dialogue_writer"]],
    max_cycles=3
))

[LLM calls tool]
await run_collaboration(session_id, "Create a brave little mouse character with gentle dialogue for bedtime story")

[LLM calls tool]
await consult_agent("plot_developer", "Create a gentle, age-appropriate plot for a bedtime story about a brave mouse")

[LLM calls tool]
await consult_agent("image_generator", "Create soft, dreamy illustrations for a bedtime story")

[LLM coordinates all responses and presents to user]
"Here's your bedtime story! I've worked with my team of story experts to create..."
```

## Benefits of This Approach

1. **LLM as Orchestrator**: The LLM can dynamically decide how to orchestrate agents
2. **Natural Language Control**: You describe what you want in natural language
3. **Flexible Collaboration**: Can set up any collaboration pattern between agents
4. **Iterative Refinement**: Agents can work together for multiple cycles
5. **Dynamic Agent Selection**: Can choose different agents based on story type
6. **Seamless User Experience**: User only sees the final coordinated result

## Tool Functions Available to LLM

- `setup_story_agents(story_type)` - Set up complete agent team
- `create_agent(agent_config)` - Create individual specialized agent
- `consult_agent(agent_type, question, context)` - Ask specific agent a question
- `setup_collaboration(collaboration_config)` - Set up agent collaboration
- `run_collaboration(session_id, topic)` - Run collaboration session
- `get_story_state()` - Get current story state
- `update_story_context(context)` - Update story context

The LLM can use these functions to create any multi-agent workflow it can imagine!

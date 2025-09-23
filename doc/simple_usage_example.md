# Simple Dreamsmith Tool Usage

## Minimal Implementation

Just two functions:
1. `create_agent(agent_name, expertise)` - Create a specialized agent
2. `ask_agent(agent_name, question)` - Ask an agent a question

## Example Usage

```
User: "I want to create a magical forest story"

LLM: "I'll set up some story experts to help you!"

[LLM calls tool]
await create_agent("Character Creator", "Create detailed character profiles with backgrounds and motivations")

[LLM calls tool]  
await create_agent("Image Generator", "Create visual descriptions and DALL-E prompts for story illustrations")

[LLM calls tool]
await create_agent("Plot Developer", "Develop engaging story structures and plot points")

[LLM calls tool]
await ask_agent("Character Creator", "Create a main character for a magical forest adventure")

[LLM calls tool]
await ask_agent("Plot Developer", "What kind of adventure should this character have in the forest?")

[LLM calls tool]
await ask_agent("Image Generator", "Create an illustration for the opening forest scene")

[LLM coordinates responses and presents to user]
"Here's your magical forest story! I worked with my team of experts..."
```

## That's It!

- **Simple**: Just create agents and ask them questions
- **Flexible**: LLM can create any agents it wants
- **Reliable**: Minimal code, less likely to break
- **Testable**: Easy to test each agent independently

The LLM becomes the orchestrator, the tool just handles the OpenWebUI API calls.

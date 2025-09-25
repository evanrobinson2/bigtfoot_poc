"""
OpenAI-compatible LLM service for completions and summarizer execution.
"""
from openai import OpenAI, AsyncOpenAI
from app.config import settings, get_llm_base_url
from typing import List, Dict, Any, AsyncGenerator
import time
import json


class LLMService:
    """OpenAI-compatible LLM service."""
    
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.llm_api_key,
            base_url=get_llm_base_url()
        )
    
    async def create_completion(self, messages: List[Dict[str, str]], **kwargs) -> Dict[str, Any]:
        """Create a completion (non-streaming)."""
        start_time = time.time()
        
        try:
            response = await self.client.chat.completions.create(
                model=kwargs.get('model', settings.llm_model),
                messages=messages,
                temperature=kwargs.get('temperature', 0.7),
                max_tokens=kwargs.get('max_tokens', 150),
                top_p=kwargs.get('top_p'),
                frequency_penalty=kwargs.get('frequency_penalty'),
                presence_penalty=kwargs.get('presence_penalty'),
                stop=kwargs.get('stop_sequences'),
                stream=False
            )
            
            response_time_ms = int((time.time() - start_time) * 1000)
            
            return {
                "id": response.id,
                "model": response.model,
                "choices": [
                    {
                        "role": "assistant",
                        "content": choice.message.content
                    }
                    for choice in response.choices
                ],
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                "response_time_ms": response_time_ms,
                "created_at": response.created
            }
            
        except Exception as e:
            raise Exception(f"LLM completion failed: {str(e)}")
    
    async def create_completion_stream(self, messages: List[Dict[str, str]], **kwargs) -> AsyncGenerator[Dict[str, Any], None]:
        """Create a streaming completion."""
        start_time = time.time()
        
        try:
            stream = await self.client.chat.completions.create(
                model=kwargs.get('model', settings.llm_model),
                messages=messages,
                temperature=kwargs.get('temperature', 0.7),
                max_tokens=kwargs.get('max_tokens', 150),
                top_p=kwargs.get('top_p'),
                frequency_penalty=kwargs.get('frequency_penalty'),
                presence_penalty=kwargs.get('presence_penalty'),
                stop=kwargs.get('stop_sequences'),
                stream=True
            )
            
            completion_id = None
            total_tokens = 0
            
            async for chunk in stream:
                if chunk.choices:
                    choice = chunk.choices[0]
                    
                    if not completion_id:
                        completion_id = chunk.id
                    
                    if choice.delta.content:
                        yield {
                            "id": completion_id,
                            "choices": [
                                {
                                    "delta": {
                                        "content": choice.delta.content
                                    }
                                }
                            ]
                        }
                    
                    if choice.finish_reason:
                        # Final chunk with usage info
                        response_time_ms = int((time.time() - start_time) * 1000)
                        yield {
                            "id": completion_id,
                            "choices": [
                                {
                                    "delta": {},
                                    "finish_reason": choice.finish_reason
                                }
                            ],
                            "usage": {
                                "prompt_tokens": 0,  # Would need to calculate
                                "completion_tokens": 0,  # Would need to calculate
                                "total_tokens": 0
                            },
                            "response_time_ms": response_time_ms
                        }
                        break
            
        except Exception as e:
            raise Exception(f"LLM streaming completion failed: {str(e)}")
    
    async def execute_summarizer(self, summarizer_config: Dict[str, Any], 
                               conversation_data: List[Dict[str, Any]], 
                               **kwargs) -> Dict[str, Any]:
        """Execute a summarizer on conversation data."""
        start_time = time.time()
        
        # Build messages for summarizer
        messages = [
            {"role": "system", "content": summarizer_config["system_prompt"]},
            {"role": "user", "content": self._format_conversation_for_summarizer(conversation_data, summarizer_config)}
        ]
        
        # Execute completion
        response = await self.create_completion(
            messages=messages,
            model=summarizer_config["execution"]["model"],
            temperature=summarizer_config["execution"]["temperature"],
            max_tokens=summarizer_config["execution"]["max_tokens"]
        )
        
        execution_time_ms = int((time.time() - start_time) * 1000)
        
        return {
            "summarizer_id": summarizer_config["id"],
            "output": response["choices"][0]["content"],
            "execution_time_ms": execution_time_ms,
            "tokens_used": response["usage"],
            "success": True
        }
    
    async def execute_summarizer_stream(self, summarizer_config: Dict[str, Any], 
                                      conversation_data: List[Dict[str, Any]], 
                                      **kwargs) -> AsyncGenerator[Dict[str, Any], None]:
        """Execute a summarizer with streaming output."""
        start_time = time.time()
        
        # Build messages for summarizer
        messages = [
            {"role": "system", "content": summarizer_config["system_prompt"]},
            {"role": "user", "content": self._format_conversation_for_summarizer(conversation_data, summarizer_config)}
        ]
        
        # Execute streaming completion
        async for chunk in self.create_completion_stream(
            messages=messages,
            model=summarizer_config["execution"]["model"],
            temperature=summarizer_config["execution"]["temperature"],
            max_tokens=summarizer_config["execution"]["max_tokens"]
        ):
            yield {
                "summarizer_id": summarizer_config["id"],
                "content_chunk": chunk["choices"][0]["delta"].get("content", ""),
                "is_complete": chunk["choices"][0].get("finish_reason") is not None,
                "timestamp": time.time()
            }
    
    def _format_conversation_for_summarizer(self, conversation_data: List[Dict[str, Any]], 
                                          summarizer_config: Dict[str, Any]) -> str:
        """Format conversation data for summarizer input."""
        target = summarizer_config["target"]
        
        if target["type"] == "full_conversation":
            # Include all turns
            turns_to_include = conversation_data
        elif target["type"] == "recent_turns":
            # Include only recent turns
            turn_count = target.get("turn_count", 5)
            turns_to_include = conversation_data[-turn_count:] if len(conversation_data) > turn_count else conversation_data
        elif target["type"] == "specific_turns":
            # Include specific turn numbers
            turn_numbers = target.get("turn_numbers", [])
            turns_to_include = [turn for i, turn in enumerate(conversation_data) if i + 1 in turn_numbers]
        else:
            # Default to recent turns
            turns_to_include = conversation_data[-5:] if len(conversation_data) > 5 else conversation_data
        
        # Format the conversation
        formatted_turns = []
        for turn in turns_to_include:
            role = turn["role"]
            content = turn["content"]
            formatted_turns.append(f"{role.capitalize()}: {content}")
        
        return "\n\n".join(formatted_turns)


# Global LLM service instance
llm_service = LLMService()

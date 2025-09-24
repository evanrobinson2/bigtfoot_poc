"""
Ollama Client for Local API Integration
Handles communication with local Ollama server for model completions
"""

import aiohttp
import asyncio
import json
import os
from typing import Dict, List, Optional, AsyncGenerator
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class OllamaClient:
    def __init__(self, base_url: str = None, model: str = None, timeout: int = 30):
        self.base_url = base_url or os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
        self.model = model or os.getenv('OLLAMA_MODEL', 'llama3.2:latest')
        self.timeout = timeout or int(os.getenv('OLLAMA_TIMEOUT', '30'))
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout))
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def ensure_session(self):
        """Ensure we have an active session"""
        if not self.session or self.session.closed:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout))
    
    async def health_check(self) -> bool:
        """Check if Ollama server is healthy"""
        try:
            await self.ensure_session()
            async with self.session.get(f"{self.base_url}/api/tags") as response:
                return response.status == 200
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False
    
    async def get_available_models(self) -> List[str]:
        """Get list of available models"""
        try:
            await self.ensure_session()
            async with self.session.get(f"{self.base_url}/api/tags") as response:
                if response.status == 200:
                    data = await response.json()
                    return [model['name'] for model in data.get('models', [])]
                return []
        except Exception as e:
            logger.error(f"Failed to get available models: {e}")
            return []
    
    async def generate_completion(
        self, 
        messages: List[Dict[str, str]], 
        model: str = None,
        stream: bool = True,
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> AsyncGenerator[str, None]:
        """
        Generate completion from Ollama
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model to use (overrides default)
            stream: Whether to stream the response
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Yields:
            str: Chunks of the response
        """
        try:
            await self.ensure_session()
            
            payload = {
                "model": model or self.model,
                "messages": messages,
                "stream": stream,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens
                }
            }
            
            logger.debug(f"Generating completion with model: {payload['model']}")
            logger.debug(f"Messages count: {len(messages)}")
            
            async with self.session.post(
                f"{self.base_url}/api/chat",
                json=payload
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"Ollama API error: {response.status} - {error_text}")
                    yield f"Error: {response.status} - {error_text}"
                    return
                
                if stream:
                    async for line in response.content:
                        if line:
                            try:
                                line_str = line.decode('utf-8').strip()
                                if line_str:
                                    data = json.loads(line_str)
                                    if 'message' in data and 'content' in data['message']:
                                        content = data['message']['content']
                                        if content:
                                            yield content
                                    
                                    # Check for completion
                                    if data.get('done', False):
                                        break
                            except json.JSONDecodeError:
                                continue
                            except Exception as e:
                                logger.error(f"Error processing stream line: {e}")
                                continue
                else:
                    # Non-streaming response
                    data = await response.json()
                    if 'message' in data and 'content' in data['message']:
                        yield data['message']['content']
                        
        except Exception as e:
            logger.error(f"Error generating completion: {e}")
            yield f"Error generating completion: {e}"
    
    async def generate_completion_sync(
        self, 
        messages: List[Dict[str, str]], 
        model: str = None,
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> str:
        """
        Generate completion synchronously (non-streaming)
        
        Returns:
            str: Complete response
        """
        response_parts = []
        async for chunk in self.generate_completion(
            messages, model, stream=False, temperature=temperature, max_tokens=max_tokens
        ):
            response_parts.append(chunk)
        return ''.join(response_parts)
    
    async def test_model(self, model: str = None) -> bool:
        """Test if a model is available and working"""
        try:
            test_messages = [
                {"role": "user", "content": "Hello, please respond with 'OK' to confirm you're working."}
            ]
            
            response = await self.generate_completion_sync(test_messages, model=model)
            return "OK" in response or len(response.strip()) > 0
            
        except Exception as e:
            logger.error(f"Model test failed: {e}")
            return False

# Global client instance
_ollama_client: Optional[OllamaClient] = None

async def get_ollama_client() -> OllamaClient:
    """Get or create global Ollama client instance"""
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client

async def test_ollama_connection() -> Dict[str, any]:
    """Test Ollama connection and return status info"""
    async with OllamaClient() as client:
        health = await client.health_check()
        models = await client.get_available_models() if health else []
        
        return {
            "healthy": health,
            "base_url": client.base_url,
            "default_model": client.model,
            "available_models": models,
            "timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    # Test the Ollama client
    async def test():
        async with OllamaClient() as client:
            print("Testing Ollama connection...")
            status = await test_ollama_connection()
            print(f"Status: {status}")
            
            if status["healthy"]:
                print("\nTesting completion...")
                messages = [
                    {"role": "user", "content": "Hello! Please respond with a short greeting."}
                ]
                
                print("Response: ", end="")
                async for chunk in client.generate_completion(messages):
                    print(chunk, end="", flush=True)
                print()
    
    asyncio.run(test())

"""
Summarizer System - Independent parallel processing of conversations
Handles summarizer agents that process conversations in parallel
"""

import asyncio
import json
import os
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import threading

from conversation_manager import get_conversation_manager
from ollama_client import get_ollama_client

logger = logging.getLogger(__name__)

class SummarizerConfig:
    def __init__(self, config_data: Dict[str, Any]):
        self.id = config_data.get("summarizer_id", "unknown")
        self.enabled = config_data.get("enabled", True)
        self.schedule_seconds = config_data.get("schedule_seconds", 20)
        self.system_prompt = config_data.get("system_prompt", "")
        self.model = config_data.get("model", "llama3.2:latest")
        self.inject_output = config_data.get("inject_output", True)
        self.max_tokens = config_data.get("max_tokens", 500)
        self.temperature = config_data.get("temperature", 0.7)

class SummarizerResult:
    def __init__(self, summarizer_id: str, content: str, success: bool = True, error: str = None):
        self.summarizer_id = summarizer_id
        self.content = content
        self.success = success
        self.error = error
        self.timestamp = datetime.now().timestamp()

class SummarizerSystem:
    def __init__(self, config_dir: str = "./config/summarizers"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # Summarizer configurations
        self.summarizers: Dict[str, SummarizerConfig] = {}
        
        # Results storage
        self.results: Dict[str, List[SummarizerResult]] = {}
        self.last_outputs: Dict[str, str] = {}
        
        # Processing state
        self.processing = False
        self.processing_task: Optional[asyncio.Task] = None
        self.thread_pool = ThreadPoolExecutor(max_workers=int(os.getenv('SUMMARIZER_THREADS', '4')))
        
        # Thread safety
        self._lock = threading.Lock()
        
        # Load configurations
        self._load_configurations()
        
        # Callback for broadcasting updates
        self.broadcast_callback = None
    
    def _load_configurations(self):
        """Load summarizer configurations from JSON files"""
        try:
            # Load from config directory if it exists
            if self.config_dir.exists():
                logger.info(f"📁 Loading summarizers from: {self.config_dir}")
                self._load_from_directory(self.config_dir)
            
            # Create default summarizers if none exist
            if not self.summarizers:
                self._create_default_summarizers()
            
            logger.info(f"📋 Loaded {len(self.summarizers)} summarizers")
            
        except Exception as e:
            logger.error(f"❌ Error loading summarizer configurations: {e}")
    
    def _load_from_directory(self, directory: Path):
        """Load summarizer configs from a specific directory"""
        for config_file in directory.glob("*.json"):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                    config = SummarizerConfig(config_data)
                    self.summarizers[config.id] = config
                    self.results[config.id] = []
                    logger.info(f"✅ Loaded summarizer: {config.id}")
            except Exception as e:
                logger.error(f"❌ Error loading {config_file}: {e}")
    
    def _create_default_summarizers(self):
        """Create default summarizer configurations"""
        default_configs = [
            {
                "summarizer_id": "next_question_suggester",
                "enabled": True,
                "schedule_seconds": 20,
                "system_prompt": "You are a helpful assistant focused on suggesting the next question to ask in a conversation. Analyze the conversation transcript and suggest a thoughtful, engaging follow-up question that would help continue the discussion meaningfully. Your response should be a single, well-crafted question that builds on what has been discussed. Start your response with 'Next question: '",
                "model": "llama3.2:latest",
                "inject_output": True,
                "max_tokens": 150,
                "temperature": 0.7
            },
            {
                "summarizer_id": "last_exchanges_summarizer",
                "enabled": True,
                "schedule_seconds": 20,
                "system_prompt": "You are a helpful assistant focused on summarizing the last few exchanges in a conversation. Analyze the most recent messages in the conversation transcript and provide a concise summary of what was just discussed. Focus on the key points, decisions made, or topics covered in the recent back-and-forth. Keep your summary to 2-3 sentences maximum. Start your response with 'Recent discussion: '",
                "model": "llama3.2:latest",
                "inject_output": True,
                "max_tokens": 200,
                "temperature": 0.5
            },
            {
                "summarizer_id": "overall_conversation_summarizer",
                "enabled": True,
                "schedule_seconds": 20,
                "system_prompt": "You are a helpful assistant focused on providing an overall summary of the entire conversation. Analyze the full conversation transcript and provide a comprehensive summary that captures the main themes, key topics discussed, important decisions made, and the overall direction of the conversation. Your summary should be informative but concise, giving someone who wasn't part of the conversation a clear understanding of what was discussed. Keep your summary to 3-4 sentences maximum. Start your response with 'Overall conversation: '",
                "model": "llama3.2:latest",
                "inject_output": True,
                "max_tokens": 300,
                "temperature": 0.4
            }
        ]
        
        for config_data in default_configs:
            config = SummarizerConfig(config_data)
            self.summarizers[config.id] = config
            self.results[config.id] = []
            
            # Save to file
            config_file = self.config_dir / f"{config.id}.json"
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2)
        
        logger.info("✅ Created default summarizer configurations")
    
    async def start(self):
        """Start the summarizer processing loop"""
        if self.processing:
            logger.warning("Summarizer system already running")
            return
        
        self.processing = True
        self.processing_task = asyncio.create_task(self._processing_loop())
        logger.info("🚀 Summarizer system started")
    
    async def stop(self):
        """Stop the summarizer processing loop"""
        if not self.processing:
            return
        
        self.processing = False
        if self.processing_task:
            self.processing_task.cancel()
            try:
                await self.processing_task
            except asyncio.CancelledError:
                pass
        
        self.thread_pool.shutdown(wait=True)
        logger.info("🛑 Summarizer system stopped")
    
    async def _processing_loop(self):
        """Main processing loop"""
        while self.processing:
            try:
                await self._process_all_conversations()
                
                # Wait for next processing cycle
                await asyncio.sleep(20)  # Default interval
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"❌ Processing loop error: {e}")
                await asyncio.sleep(5)  # Short delay before retry
    
    async def _process_all_conversations(self):
        """Process all active conversations"""
        try:
            conversation_manager = get_conversation_manager()
            conversations = conversation_manager.list_conversations()
            
            if not conversations:
                return
            
            # Process the most recent conversation
            current_conv = conversations[0]  # Most recent
            await self.process_conversation(current_conv["id"])
            
        except Exception as e:
            logger.error(f"❌ Error processing conversations: {e}")
    
    async def process_conversation(self, conversation_id: str):
        """Process a specific conversation with all enabled summarizers"""
        try:
            conversation_manager = get_conversation_manager()
            conversation = conversation_manager.get_conversation(conversation_id)
            
            if not conversation or not conversation.messages:
                return
            
            # Get enabled summarizers
            enabled_summarizers = [
                config for config in self.summarizers.values() 
                if config.enabled
            ]
            
            if not enabled_summarizers:
                return
            
            logger.info(f"🔄 Processing conversation {conversation_id} with {len(enabled_summarizers)} summarizers")
            
            # Process each summarizer in parallel
            tasks = []
            for config in enabled_summarizers:
                task = asyncio.create_task(self._process_summarizer(config, conversation))
                tasks.append(task)
            
            # Wait for all tasks to complete
            await asyncio.gather(*tasks, return_exceptions=True)
            
        except Exception as e:
            logger.error(f"❌ Error processing conversation {conversation_id}: {e}")
    
    async def _process_summarizer(self, config: SummarizerConfig, conversation):
        """Process a single summarizer for a conversation"""
        try:
            logger.info(f"🔄 Processing summarizer: {config.id}")
            
            # Format conversation for summarizer (pack into single message like original)
            conversation_text = self._format_conversation_for_summarizer(conversation, config.id)
            
            # Prepare messages exactly like the original system
            messages = [{"role": "system", "content": config.system_prompt}]
            messages.extend([{"role": "user", "content": conversation_text}])
            
            # Get Ollama client
            ollama_client = await get_ollama_client()
            
            # Generate completion with streaming
            content = ""
            async for chunk in ollama_client.generate_completion(
                messages, 
                model=config.model,
                temperature=config.temperature,
                max_tokens=config.max_tokens
            ):
                content += chunk
                
                # Stream each chunk to the UI
                if self.broadcast_callback:
                    await self.broadcast_callback({
                        "type": "summarizer_streaming",
                        "data": {
                            "summarizer_id": config.id,
                            "chunk": chunk,
                            "full_content": content,
                            "status": "streaming",
                            "timestamp": datetime.now().timestamp()
                        }
                    })
            
            # Store final result
            result = SummarizerResult(config.id, content.strip())
            
            with self._lock:
                self.results[config.id].append(result)
                self.last_outputs[config.id] = content.strip()
                
                # Keep only last 10 results
                if len(self.results[config.id]) > 10:
                    self.results[config.id] = self.results[config.id][-10:]
            
            logger.info(f"✅ Summarizer {config.id} completed: {content[:50]}...")
            
            # Broadcast final completion
            if self.broadcast_callback:
                await self.broadcast_callback({
                    "type": "summarizer_update",
                    "data": {
                        "summarizer_id": config.id,
                        "status": "complete",
                        "output": content.strip(),
                        "timestamp": result.timestamp
                    }
                })
            
        except Exception as e:
            logger.error(f"❌ Error processing summarizer {config.id}: {e}")
            
            # Store error result
            result = SummarizerResult(config.id, "", success=False, error=str(e))
            with self._lock:
                self.results[config.id].append(result)
            
            # Broadcast error
            if self.broadcast_callback:
                await self.broadcast_callback({
                    "type": "summarizer_update",
                    "data": {
                        "summarizer_id": config.id,
                        "status": "error",
                        "error": str(e),
                        "timestamp": result.timestamp
                    }
                })
    
    def _format_conversation_for_summarizer(self, conversation, summarizer_id: str) -> str:
        """Format conversation text for summarizer processing - pack into single message like original"""
        conversation_text = "Chat Transcript:\n"
        
        for message in conversation.messages:
            if message.role in ["user", "assistant"]:
                role = message.role
                content = message.content
                conversation_text += f"{role}: {content}\n"
        
        return conversation_text.strip()
    
    def get_last_output(self, summarizer_id: str) -> Optional[str]:
        """Get the last output from a summarizer"""
        with self._lock:
            return self.last_outputs.get(summarizer_id)
    
    def get_results(self, summarizer_id: str) -> List[SummarizerResult]:
        """Get all results for a summarizer"""
        with self._lock:
            return self.results.get(summarizer_id, []).copy()
    
    def toggle_summarizer(self, summarizer_id: str) -> bool:
        """Toggle a summarizer enabled/disabled"""
        with self._lock:
            if summarizer_id in self.summarizers:
                self.summarizers[summarizer_id].enabled = not self.summarizers[summarizer_id].enabled
                logger.info(f"🔄 Toggled summarizer {summarizer_id}: {self.summarizers[summarizer_id].enabled}")
                return True
            return False
    
    def get_context_for_injection(self) -> str:
        """Get context string for injection into prompts"""
        with self._lock:
            context_parts = []
            for summarizer_id, output in self.last_outputs.items():
                if output and self.summarizers[summarizer_id].inject_output:
                    context_parts.append(f"[{summarizer_id}]: {output}")
            
            return "\n".join(context_parts)
    
    def set_broadcast_callback(self, callback):
        """Set callback for broadcasting updates"""
        self.broadcast_callback = callback

# Global summarizer system instance
_summarizer_system: Optional[SummarizerSystem] = None

def get_summarizer_system() -> SummarizerSystem:
    """Get or create global summarizer system instance"""
    global _summarizer_system
    if _summarizer_system is None:
        config_dir = os.getenv('SUMMARIZER_CONFIG_DIR', './summarizers')
        _summarizer_system = SummarizerSystem(config_dir)
    return _summarizer_system

if __name__ == "__main__":
    # Test the summarizer system
    async def test():
        system = SummarizerSystem("./test_summarizers")
        await system.start()
        
        # Wait a bit for processing
        await asyncio.sleep(5)
        
        # Show results
        for summarizer_id in system.summarizers:
            output = system.get_last_output(summarizer_id)
            print(f"{summarizer_id}: {output}")
        
        await system.stop()
    
    asyncio.run(test())

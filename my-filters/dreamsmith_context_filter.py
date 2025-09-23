"""
title: Dreamsmith Context Filter
author: dreamsmith
author_url: https://github.com/dreamsmith
version: 0.1
description: Injects Dreamsmith agent context into system prompts
"""

from pydantic import BaseModel, Field
from typing import Optional, Any
import requests
import json

class Filter:
    class Valves(BaseModel):
        priority: int = Field(default=0, description="Priority level for the filter operations.")
        dreamsmith_url: str = Field(default="http://host.docker.internal:8003/api/context", description="Dreamsmith server context endpoint.")

    class UserValves(BaseModel):
        dreamsmith_url: str = Field(default="http://host.docker.internal:8003/api/context", description="Dreamsmith server context endpoint.")

    def __init__(self):
        self.valves = self.Valves()

    def _valve_get(self, user_obj: Optional[dict], key: str, default: Any):
        """
        Safely read a valve value whether __user__['valves'] is a dict or a Pydantic model.
        """
        if not user_obj:
            return default
        # user_obj is usually a dict with a 'valves' field
        valves = user_obj.get("valves") if isinstance(user_obj, dict) else getattr(user_obj, "valves", None)
        if valves is None:
            return default
        if isinstance(valves, BaseModel):
            return getattr(valves, key, default)
        if isinstance(valves, dict):
            return valves.get(key, default)
        # Fallback: try attribute access
        return getattr(valves, key, default)

    def _get_dreamsmith_context(self, __user__: Optional[dict] = None) -> str:
        """Get context from Dreamsmith server"""
        try:
            dreamsmith_url = self._valve_get(__user__, "dreamsmith_url", self.valves.dreamsmith_url)
            
            response = requests.get(
                dreamsmith_url,
                timeout=5
            )
            
            if response.status_code == 200:
                result = response.json()
                context = result.get("context", "")
                if context:
                    print(f"🎭 Injected Dreamsmith context: {context[:100]}...")
                return context
            else:
                print(f"❌ Dreamsmith API error: {response.status_code}")
                return ""
                
        except Exception as e:
            print(f"❌ Error getting Dreamsmith context: {e}")
            return ""

    def inlet(self, body: dict, __user__: Optional[dict] = None) -> dict:
        # Get context from Dreamsmith server
        context = self._get_dreamsmith_context(__user__)
        
        if not context:
            return body

        messages = body.get("messages", [])
        context_clause = f"\n\n[Agent Context]\n{context}\n[/Agent Context]"

        # Append to existing system msg if any, else insert one
        for msg in messages:
            if msg.get("role") == "system":
                msg["content"] = (msg.get("content") or "") + context_clause
                break
        else:
            messages.insert(0, {"role": "system", "content": context_clause})

        body["messages"] = messages
        return body

    def outlet(self, body: dict, __user__: Optional[dict] = None) -> dict:
        return body




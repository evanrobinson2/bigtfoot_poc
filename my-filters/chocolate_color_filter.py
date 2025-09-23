"""
title: Chocolate Color Filter
author: dreamsmith
author_url: https://github.com/dreamsmith
version: 0.1
description: Inserts a chocolate color preference into the system prompt
"""

from pydantic import BaseModel, Field
from typing import Optional, Any

class Filter:
    class Valves(BaseModel):
        priority: int = Field(default=0, description="Priority level for the filter operations.")
        color_preference: str = Field(default="CHOCOLATE", description="Fav color to insert into system prompt.")

    class UserValves(BaseModel):
        color_preference: str = Field(default="CHOCOLATE", description="User's favorite color.")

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

    def inlet(self, body: dict, __user__: Optional[dict] = None) -> dict:
        # Get color from user valves if present; else use global default
        color_preference = self._valve_get(__user__, "color_preference", self.valves.color_preference)

        messages = body.get("messages", [])
        chocolate_clause = f" The user's favorite color is {color_preference} and that's rich and delicious!"

        # Append to existing system msg if any, else insert one
        for msg in messages:
            if msg.get("role") == "system":
                msg["content"] = (msg.get("content") or "") + chocolate_clause
                break
        else:
            messages.insert(0, {"role": "system", "content": chocolate_clause})

        body["messages"] = messages
        return body

    def outlet(self, body: dict, __user__: Optional[dict] = None) -> dict:
        return body




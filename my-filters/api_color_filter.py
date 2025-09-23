"""
title: API Color Filter
author: dreamsmith
author_url: https://github.com/dreamsmith
version: 0.1
description: Calls external API to get user's favorite color and inserts into system prompt
"""

from pydantic import BaseModel, Field
from typing import Optional, Any
import requests
import json

class Filter:
    class Valves(BaseModel):
        priority: int = Field(default=0, description="Priority level for the filter operations.")
        api_url: str = Field(default="http://host.docker.internal:8002/api/color", description="API endpoint for color preference.")
        default_color: str = Field(default="RAINBOW", description="Default color if API fails.")

    class UserValves(BaseModel):
        api_url: str = Field(default="http://host.docker.internal:8002/api/color", description="API endpoint for color preference.")
        default_color: str = Field(default="RAINBOW", description="Default color if API fails.")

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

    def _get_color_from_api(self, __user__: Optional[dict] = None) -> str:
        """Call external API to get user's favorite color"""
        try:
            api_url = self._valve_get(__user__, "api_url", self.valves.api_url)
            default_color = self._valve_get(__user__, "default_color", self.valves.default_color)
            
            # Prepare request data
            request_data = {
                "user_id": __user__.get("id") if __user__ else None,
                "user_role": __user__.get("role") if __user__ else None,
                "timestamp": __import__("time").time()
            }
            
            # Call the API
            response = requests.post(
                api_url,
                json=request_data,
                headers={"Content-Type": "application/json"},
                timeout=5
            )
            
            if response.status_code == 200:
                result = response.json()
                color = result.get("color", default_color)
                print(f"API returned color: {color}")
                return color
            else:
                print(f"API error: {response.status_code} - {response.text}")
                return default_color
                
        except Exception as e:
            print(f"API call failed: {e}")
            return self._valve_get(__user__, "default_color", self.valves.default_color)

    def inlet(self, body: dict, __user__: Optional[dict] = None) -> dict:
        # Get color from external API
        color_preference = self._get_color_from_api(__user__)

        messages = body.get("messages", [])
        color_clause = f" The user's favorite color is {color_preference} and that's wonderful and easily shared!"

        # Append to existing system msg if any, else insert one
        for msg in messages:
            if msg.get("role") == "system":
                msg["content"] = (msg.get("content") or "") + color_clause
                break
        else:
            messages.insert(0, {"role": "system", "content": color_clause})

        body["messages"] = messages
        return body

    def outlet(self, body: dict, __user__: Optional[dict] = None) -> dict:
        return body




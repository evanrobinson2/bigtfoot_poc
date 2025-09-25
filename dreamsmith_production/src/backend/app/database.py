"""
Local PostgreSQL database connection and utilities.
"""
import asyncpg
from app.config import settings
from typing import Optional, Dict, Any, List
import json
import asyncio


class LocalDatabaseClient:
    """Local PostgreSQL client wrapper with convenience methods."""
    
    def __init__(self):
        self.connection_string = settings.supabase_url
        self._pool = None
    
    async def _get_pool(self):
        """Get or create connection pool."""
        if self._pool is None:
            self._pool = await asyncpg.create_pool(self.connection_string)
        return self._pool
    
    async def _execute_query(self, query: str, *args) -> List[Dict[str, Any]]:
        """Execute a query and return results."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            rows = await conn.fetch(query, *args)
            return [self._convert_row(row) for row in rows]
    
    async def _execute_one(self, query: str, *args) -> Optional[Dict[str, Any]]:
        """Execute a query and return one result."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(query, *args)
            return self._convert_row(row) if row else None
    
    async def _execute_insert(self, query: str, *args) -> Optional[Dict[str, Any]]:
        """Execute an insert query and return the inserted row."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(query, *args)
            return self._convert_row(row) if row else None
    
    def _convert_row(self, row) -> Dict[str, Any]:
        """Convert a database row to a dictionary with proper type conversions."""
        result = {}
        for key, value in row.items():
            if value is None:
                result[key] = None
            elif hasattr(value, 'hex'):  # UUID object
                result[key] = str(value)
            elif isinstance(value, str) and key in ['config', 'api_call', 'system_prompt_context', 'metadata']:
                # Try to parse JSON fields
                try:
                    result[key] = json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    result[key] = value
            else:
                result[key] = value
        return result
    
    async def create_chat(self, user_id: str, title: str, organization_id: str = None) -> Dict[str, Any]:
        """Create a new chat."""
        org_id = organization_id or settings.default_organization_id
        query = """
            INSERT INTO chats (user_id, title, organization_id)
            VALUES ($1, $2, $3)
            RETURNING *
        """
        return await self._execute_insert(query, user_id, title, org_id)
    
    async def get_chat(self, chat_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get a chat by ID."""
        query = "SELECT * FROM chats WHERE id = $1 AND user_id = $2"
        return await self._execute_one(query, chat_id, user_id)
    
    async def get_user_chats(self, user_id: str, organization_id: str = None) -> List[Dict[str, Any]]:
        """Get all chats for a user."""
        org_id = organization_id or settings.default_organization_id
        query = """
            SELECT * FROM chats 
            WHERE user_id = $1 AND organization_id = $2
            ORDER BY updated_at DESC
        """
        return await self._execute_query(query, user_id, org_id)
    
    async def add_chat_turn(self, chat_id: str, turn_number: int, role: str, content: str, 
                           api_call: Dict[str, Any], system_prompt_context: Dict[str, Any]) -> Dict[str, Any]:
        """Add a turn to a chat."""
        query = """
            INSERT INTO chat_turns (chat_id, turn_number, role, content, api_call, system_prompt_context)
            VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING *
        """
        return await self._execute_insert(
            query, chat_id, turn_number, role, content, 
            json.dumps(api_call), json.dumps(system_prompt_context)
        )
    
    async def get_chat_turns(self, chat_id: str) -> List[Dict[str, Any]]:
        """Get all turns for a chat."""
        query = "SELECT * FROM chat_turns WHERE chat_id = $1 ORDER BY turn_number"
        return await self._execute_query(query, chat_id)
    
    async def create_summarizer(self, organization_id: str, summarizer_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new summarizer."""
        org_id = organization_id or settings.default_organization_id
        query = """
            INSERT INTO summarizers (id, organization_id, name, description, enabled, system_prompt, config)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING *
        """
        return await self._execute_insert(
            query,
            summarizer_data["id"],
            org_id,
            summarizer_data["name"],
            summarizer_data.get("description"),
            summarizer_data.get("enabled", True),
            summarizer_data["system_prompt"],
            json.dumps(summarizer_data["config"])
        )
    
    async def get_summarizers(self, organization_id: str = None) -> List[Dict[str, Any]]:
        """Get all summarizers for an organization."""
        org_id = organization_id or settings.default_organization_id
        query = "SELECT * FROM summarizers WHERE organization_id = $1"
        return await self._execute_query(query, org_id)
    
    async def get_summarizer(self, summarizer_id: str, organization_id: str = None) -> Optional[Dict[str, Any]]:
        """Get a specific summarizer."""
        org_id = organization_id or settings.default_organization_id
        query = "SELECT * FROM summarizers WHERE id = $1 AND organization_id = $2"
        return await self._execute_one(query, summarizer_id, org_id)
    
    async def update_summarizer(self, summarizer_id: str, updates: Dict[str, Any], organization_id: str = None) -> Dict[str, Any]:
        """Update a summarizer."""
        org_id = organization_id or settings.default_organization_id
        
        # Build dynamic update query
        set_clauses = []
        values = []
        param_count = 1
        
        for key, value in updates.items():
            if key == "config":
                set_clauses.append(f"{key} = ${param_count}")
                values.append(json.dumps(value))
            else:
                set_clauses.append(f"{key} = ${param_count}")
                values.append(value)
            param_count += 1
        
        values.extend([summarizer_id, org_id])
        
        query = f"""
            UPDATE summarizers 
            SET {', '.join(set_clauses)}
            WHERE id = ${param_count} AND organization_id = ${param_count + 1}
            RETURNING *
        """
        
        return await self._execute_insert(query, *values)
    
    async def delete_summarizer(self, summarizer_id: str, organization_id: str = None) -> bool:
        """Delete a summarizer."""
        org_id = organization_id or settings.default_organization_id
        query = "DELETE FROM summarizers WHERE id = $1 AND organization_id = $2"
        
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            result = await conn.execute(query, summarizer_id, org_id)
            return result.split()[-1] == "1"  # Check if one row was affected


# Global database client instance
db = LocalDatabaseClient()
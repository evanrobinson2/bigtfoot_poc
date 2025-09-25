"""
Configuration management for Dreamsmith backend.
"""
from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    """Application settings."""
    
    # Supabase Configuration
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    
    # Authentication
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    
    # OpenAI-Compatible LLM Configuration
    llm_provider: str = "ollama"  # ollama, openai, groq, anthropic
    llm_api_key: str
    llm_base_url: Optional[str] = None
    llm_model: str = "llama3.2:latest"
    
    # Application Configuration
    environment: str = "development"
    log_level: str = "INFO"
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Multi-tenancy (for future extension)
    default_organization_id: str = "00000000-0000-0000-0000-000000000000"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_llm_base_url() -> str:
    """Get the base URL for the LLM provider."""
    if settings.llm_base_url:
        return settings.llm_base_url
    
    providers = {
        'openai': 'https://api.openai.com/v1',
        'ollama': 'http://localhost:11434/v1',
        'groq': 'https://api.groq.com/openai/v1',
        'anthropic': 'https://api.anthropic.com/v1'
    }
    
    return providers.get(settings.llm_provider, 'https://api.openai.com/v1')

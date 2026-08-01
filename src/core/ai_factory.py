"""Factory for creating AI client instances."""
from typing import Optional
from .ai_client import AIClient
from .openai_client import OpenAIClient
from .gemini_client import GeminiClient
from ..config.settings import ConfigManager


class AIFactory:
    """Factory for creating AI client instances."""
    
    @staticmethod
    def create_client(config: ConfigManager) -> Optional[AIClient]:
        """
        Create an AI client based on configuration.
        
        Args:
            config: ConfigManager instance
        
        Returns:
            AIClient instance or None if provider not supported
        """
        provider = config.api_provider.lower()
        
        if provider == "openai":
            return OpenAIClient(config)
        elif provider == "gemini":
            return GeminiClient(config)
        else:
            print(f"Unsupported AI provider: {provider}")
            return None




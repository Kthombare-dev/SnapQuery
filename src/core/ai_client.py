"""Abstract base class for AI Vision API clients."""
from abc import ABC, abstractmethod
from typing import Optional
from PIL import Image


class AIClient(ABC):
    """Abstract base class for AI Vision API clients."""
    
    @abstractmethod
    def analyze_image(
        self,
        image: Image.Image,
        prompt: str,
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> Optional[str]:
        """
        Analyze an image with a text prompt.
        
        Args:
            image: PIL Image object
            prompt: User's text prompt/question
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature
        
        Returns:
            AI response text or None if error occurs
        """
        pass
    
    @abstractmethod
    def is_configured(self) -> bool:
        """Check if client is properly configured (API key set)."""
        pass


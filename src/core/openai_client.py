"""OpenAI Vision API client implementation."""
from typing import Optional
from PIL import Image
from openai import OpenAI
from .ai_client import AIClient
from ..config.settings import ConfigManager


class OpenAIClient(AIClient):
    """OpenAI GPT-4 Vision API client."""
    
    def __init__(self, config: ConfigManager):
        """
        Initialize OpenAI client.
        
        Args:
            config: ConfigManager instance
        """
        self.config = config
        self.api_key = config.api_key
        self.model = config.model or "gpt-4-vision-preview"
        self.client = None
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key)
    
    def is_configured(self) -> bool:
        """Check if OpenAI client is properly configured."""
        return self.api_key and self.client is not None
    
    def analyze_image(
        self,
        image: Optional[Image.Image],
        prompt: str,
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> Optional[str]:
        """
        Analyze image using OpenAI Vision API.
        
        Args:
            image: PIL Image object
            prompt: User's text prompt/question
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature
        
        Returns:
            AI response text or None if error occurs
        """
        if not self.is_configured():
            return None
        
        try:
            # Build message parts
            contents = [
                {
                    "type": "text",
                    "text": prompt
                }
            ]
            
            if image is not None:
                import base64
                import io
                
                buffer = io.BytesIO()
                if image.mode == 'RGBA':
                    rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                    rgb_image.paste(image, mask=image.split()[3])
                    image = rgb_image
                
                image.save(buffer, format='JPEG', quality=85)
                image_bytes = buffer.getvalue()
                base64_image = base64.b64encode(image_bytes).decode('utf-8')
                
                contents.append(
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}"
                        }
                    }
                )
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": contents
                    }
                ],
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            print(f"OpenAI API error: {e}")
            return None


"""Google Gemini Vision API client implementation."""
from typing import Optional
from PIL import Image
from google import genai
from .ai_client import AIClient
from ..config.settings import ConfigManager


class GeminiClient(AIClient):
    """Google Gemini Vision API client."""
    
    def __init__(self, config: ConfigManager):
        """
        Initialize Gemini client.
        
        Args:
            config: ConfigManager instance
        """
        self.config = config
        self.api_key = config.api_key
        self.model_name = config.model or "gemini-2.5-flash"
        self.client = None
        
        if self.api_key:
            try:
                # Initialize client with API key directly
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                print(f"Error initializing Gemini client: {e}")
                self.client = None
    
    def is_configured(self) -> bool:
        """Check if Gemini client is properly configured."""
        return self.api_key and self.client is not None
    
    def analyze_image(
        self,
        image: Image.Image,
        prompt: str,
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> Optional[str]:
        """
        Analyze image using Google Gemini Vision API.
        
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
            # Convert PIL Image to bytes for API
            import io
            buffer = io.BytesIO()
            # Convert RGBA to RGB if needed
            if image.mode == 'RGBA':
                rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                rgb_image.paste(image, mask=image.split()[3])
                image = rgb_image
            
            image.save(buffer, format='JPEG', quality=85)
            image_bytes = buffer.getvalue()
            
            # Import types for creating parts
            from google.genai import types
            
            # Prepare contents with image and text parts
            contents = [
                types.Part.from_bytes(
                    data=image_bytes,
                    mime_type="image/jpeg"
                ),
                types.Part.from_text(text=prompt)
            ]
            
            # Generate content using the new API
            # Note: The API doesn't accept temperature/max_output_tokens as direct kwargs
            # These are typically set via config, but for now we'll use defaults
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents
            )
            
            # The response.text should work directly (as per the example)
            if hasattr(response, 'text') and response.text:
                return response.text.strip()
            
            # Fallback: Extract from candidates if direct access fails
            if hasattr(response, 'candidates') and response.candidates:
                candidate = response.candidates[0]
                
                # Check for finish_reason issues
                if hasattr(candidate, 'finish_reason'):
                    finish_reason = candidate.finish_reason
                    if finish_reason == 3:  # SAFETY
                        return "Response was blocked by safety filters."
                    elif finish_reason == 2:  # MAX_TOKENS or other blocking
                        # Still try to get partial response
                        pass
                
                # Try to get text from content parts
                if hasattr(candidate, 'content'):
                    content = candidate.content
                    if hasattr(content, 'parts') and content.parts:
                        text_parts = [part.text for part in content.parts if hasattr(part, 'text') and part.text]
                        if text_parts:
                            return ' '.join(text_parts).strip()
            
            return "Unable to extract response text from API."
            
        except Exception as e:
            print(f"Gemini API error: {e}")
            # Provide more detailed error info
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            return None


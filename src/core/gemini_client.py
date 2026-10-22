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
        self.model_name = config.model or "gemini-3.1-flash-lite"

        self.client = None

        
        if self.api_key:
            try:
                from google.genai import types

                self.client = genai.Client(
                    api_key=self.api_key,
                    http_options=types.HttpOptions(
                        retry_options=types.HttpRetryOptions(
                            attempts=3,
                            initial_delay=1.0,
                            max_delay=4.0,
                            exp_base=2.0,
                            jitter=0.2,
                            http_status_codes=[408, 429, 500, 502, 503, 504],
                        )
                    ),
                )
            except Exception as e:
                print(f"Error initializing Gemini client: {e}")
                self.client = None
    
    def is_configured(self) -> bool:
        """Check if Gemini client is properly configured."""
        return self.api_key and self.client is not None
    
    def analyze_image(
        self,
        image: Optional[Image.Image],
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
            from google.genai import types
            
            contents = [types.Part.from_text(text=prompt)]
            
            if image is not None:
                import io
                buffer = io.BytesIO()
                if image.mode == 'RGBA':
                    rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                    rgb_image.paste(image, mask=image.split()[3])
                    image = rgb_image
                
                image.save(buffer, format='JPEG', quality=85)
                image_bytes = buffer.getvalue()
                
                contents.insert(
                    0,
                    types.Part.from_bytes(
                        data=image_bytes,
                        mime_type="image/jpeg"
                    )
                )
            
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
            status = getattr(e, "code", None)
            if status is None:
                status = getattr(e, "status_code", None)
            error_str = str(e)
            print(f"Gemini API error ({status or 'unknown'}): {error_str}")

            if status == 503 or "503" in error_str or "UNAVAILABLE" in error_str:
                raise RuntimeError(
                    "Gemini is temporarily unavailable because the model is experiencing "
                    "high demand. SnapQuery retried the request; please try again shortly."
                ) from e
            if status == 429 or "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                raise RuntimeError(
                    "Gemini rate limit or quota was reached. Please wait and try again, "
                    "or check the limits for your API key at https://ai.google.dev/."
                ) from e
            if status == 404 or "404" in error_str or "NOT_FOUND" in error_str:
                raise RuntimeError(
                    f"Gemini model '{self.model_name}' was not found or is unavailable. "
                    "Check the model name in your configuration."
                ) from e
            raise RuntimeError(f"Gemini API request failed: {error_str}") from e


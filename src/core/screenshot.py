"""Screenshot capture functionality."""
import io
from PIL import Image
import mss
from typing import Optional, Tuple


class ScreenshotCapture:
    """Handles screenshot capture operations."""
    
    def __init__(self):
        """Initialize screenshot capture."""
        self.sct = mss.mss()
    
    def capture_fullscreen(self) -> Optional[Image.Image]:
        """
        Capture full screen screenshot.
        
        Returns:
            PIL Image object or None if capture fails
        """
        try:
            # Capture entire screen
            monitor = self.sct.monitors[0]  # Monitor 0 is the entire screen
            screenshot = self.sct.grab(monitor)
            
            # Convert to PIL Image
            img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
            return img
        except Exception as e:
            print(f"Error capturing screenshot: {e}")
            return None
    
    def capture_region(self, x: int, y: int, width: int, height: int) -> Optional[Image.Image]:
        """
        Capture a specific region of the screen.
        
        Args:
            x: Top-left x coordinate
            y: Top-left y coordinate
            width: Region width
            height: Region height
        
        Returns:
            PIL Image object or None if capture fails
        """
        try:
            monitor = {
                "top": y,
                "left": x,
                "width": width,
                "height": height
            }
            screenshot = self.sct.grab(monitor)
            
            # Convert to PIL Image
            img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
            return img
        except Exception as e:
            print(f"Error capturing region: {e}")
            return None
    
    def capture_to_bytes(self, image: Image.Image, quality: float = 0.85) -> Optional[bytes]:
        """
        Convert PIL Image to bytes (JPEG format).
        
        Args:
            image: PIL Image object
            quality: JPEG quality (0.0 to 1.0)
        
        Returns:
            Image bytes or None if conversion fails
        """
        try:
            buffer = io.BytesIO()
            # Convert RGBA to RGB if needed
            if image.mode == 'RGBA':
                rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                rgb_image.paste(image, mask=image.split()[3])
                image = rgb_image
            
            image.save(buffer, format='JPEG', quality=int(quality * 100))
            return buffer.getvalue()
        except Exception as e:
            print(f"Error converting image to bytes: {e}")
            return None
    
    def capture_base64(self, image: Image.Image, quality: float = 0.85) -> Optional[str]:
        """
        Convert PIL Image to base64 string.
        
        Args:
            image: PIL Image object
            quality: JPEG quality (0.0 to 1.0)
        
        Returns:
            Base64 encoded string or None if conversion fails
        """
        try:
            import base64
            img_bytes = self.capture_to_bytes(image, quality)
            if img_bytes:
                return base64.b64encode(img_bytes).decode('utf-8')
            return None
        except Exception as e:
            print(f"Error encoding image to base64: {e}")
            return None


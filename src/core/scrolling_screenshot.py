"""Auto-scrolling full page screenshot capture and stitching."""
import time
import io
from typing import Optional, Callable
from PIL import Image, ImageChops
import mss
import numpy as np
from pynput.keyboard import Controller, Key


class ScrollingScreenshotCapture:
    """Captures and stitches full-page scrolling screenshots."""

    def __init__(self):
        self.sct = mss.mss()
        self.keyboard = Controller()

    def capture_scrolling_fullpage(
        self,
        max_scrolls: int = 12,
        scroll_delay: float = 0.45,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> Optional[Image.Image]:
        """
        Capture a full page by auto-scrolling down and stitching slices.
        
        Args:
            max_scrolls: Maximum number of page down scrolls
            scroll_delay: Delay in seconds between scroll and capture
            progress_callback: Optional callback(current_scroll, max_scrolls)
            
        Returns:
            Stitched PIL Image object or None if capture fails
        """
        try:
            # Primary monitor capture bounds
            monitor = self.sct.monitors[1] if len(self.sct.monitors) > 1 else self.sct.monitors[0]
            
            slices = []
            
            # 1. Capture initial top view
            raw_shot = self.sct.grab(monitor)
            first_img = Image.frombytes("RGB", raw_shot.size, raw_shot.bgra, "raw", "BGRX")
            slices.append(first_img)
            
            if progress_callback:
                progress_callback(1, max_scrolls)
                
            last_img = first_img

            for i in range(1, max_scrolls):
                # Send PageDown key to scroll page
                self.keyboard.press(Key.page_down)
                self.keyboard.release(Key.page_down)
                
                time.sleep(scroll_delay)
                
                # Grab current scrolled view
                current_shot = self.sct.grab(monitor)
                current_img = Image.frombytes("RGB", current_shot.size, current_shot.bgra, "raw", "BGRX")
                
                # Check if page stopped scrolling (identical image to previous)
                diff = ImageChops.difference(last_img, current_img)
                if not diff.getbbox():
                    # No movement detected; reached bottom of page!
                    break
                    
                slices.append(current_img)
                last_img = current_img
                
                if progress_callback:
                    progress_callback(i + 1, max_scrolls)
                    
            if not slices:
                return None
                
            if len(slices) == 1:
                return slices[0]

            # 2. Stitch slices into one continuous full page image
            return self._stitch_slices(slices)

        except Exception as e:
            print(f"Error in scrolling full page capture: {e}")
            import traceback
            print(traceback.format_exc())
            return None

    def _stitch_slices(self, slices: list) -> Image.Image:
        """Stitch image slices vertically with overlap alignment."""
        if not slices:
            return None
        if len(slices) == 1:
            return slices[0]
            
        width, height = slices[0].size
        
        # Calculate shifts between consecutive slices
        shifts = []
        for i in range(len(slices) - 1):
            shift = self._find_vertical_shift(slices[i], slices[i+1])
            shifts.append(shift)
            
        total_height = height + sum(shifts)
        
        # Create canvas for stitched full page image
        stitched_img = Image.new("RGB", (width, total_height))
        
        # Paste first slice at top
        stitched_img.paste(slices[0], (0, 0))
        
        # Paste subsequent slices at cumulative shift offsets
        current_y = 0
        for i in range(len(shifts)):
            current_y += shifts[i]
            stitched_img.paste(slices[i+1], (0, current_y))
            
        return stitched_img

    def _find_vertical_shift(self, img_a: Image.Image, img_b: Image.Image) -> int:
        """Find the vertical shift (downwards displacement) between two frames."""
        try:
            arr_a = np.array(img_a.convert("L"))
            arr_b = np.array(img_b.convert("L"))
            
            h, w = arr_a.shape
            min_shift = int(h * 0.15)
            max_shift = int(h * 0.85)
            
            best_shift = int(h * 0.70)
            best_diff = float("inf")
            
            # Subsample w columns for speed
            sub_a = arr_a[:, ::4]
            sub_b = arr_b[:, ::4]
            
            for shift in range(min_shift, max_shift, 2):
                overlap_a = sub_a[shift:, :]
                overlap_b = sub_b[:h - shift, :]
                diff = np.mean(np.abs(overlap_a.astype(int) - overlap_b.astype(int)))
                if diff < best_diff:
                    best_diff = diff
                    best_shift = shift
                    if diff < 1.0:
                        break
            return best_shift
        except Exception:
            return int(img_a.height * 0.75)

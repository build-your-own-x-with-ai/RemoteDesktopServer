"""Screen capture module for remote desktop server"""
import time
import threading
import numpy as np
from typing import Optional
import mss
import logging

logger = logging.getLogger(__name__)


class ScreenCapturer:
    """Captures screen content at specified frame rate"""
    
    def __init__(self, fps: int = 30):
        """
        Initialize screen capturer
        
        Args:
            fps: Target frames per second for capture
        """
        self.fps = fps
        self._running = False
        self._capture_thread: Optional[threading.Thread] = None
        self._current_frame: Optional[np.ndarray] = None
        self._frame_lock = threading.Lock()
        self._sct = mss.mss()
        self._monitor = self._sct.monitors[1]  # Primary monitor
        logger.info(f"ScreenCapturer initialized with {fps} FPS")
        
    def start(self) -> None:
        """Start capturing screen"""
        if self._running:
            logger.warning("Screen capturer already running")
            return
            
        self._running = True
        self._capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._capture_thread.start()
        logger.info("Screen capture started")
        
    def stop(self) -> None:
        """Stop capturing screen"""
        if not self._running:
            return
            
        self._running = False
        if self._capture_thread:
            self._capture_thread.join(timeout=2.0)
        logger.info("Screen capture stopped")
        
    def get_frame(self) -> Optional[np.ndarray]:
        """
        Get current screen frame
        
        Returns:
            numpy array containing screen frame in RGB format, or None if no frame available
        """
        with self._frame_lock:
            return self._current_frame.copy() if self._current_frame is not None else None
            
    def set_fps(self, fps: int) -> None:
        """
        Set capture frame rate
        
        Args:
            fps: Target frames per second (must be positive)
        """
        if fps <= 0:
            raise ValueError("FPS must be positive")
        self.fps = fps
        logger.info(f"FPS updated to {fps}")
        
    def _capture_loop(self) -> None:
        """Internal capture loop running in separate thread"""
        frame_interval = 1.0 / self.fps
        
        while self._running:
            start_time = time.time()
            
            try:
                # Capture screen
                screenshot = self._sct.grab(self._monitor)
                
                # Convert to numpy array (BGRA -> RGB)
                frame = np.array(screenshot)
                frame = frame[:, :, :3]  # Remove alpha channel
                frame = frame[:, :, ::-1]  # BGR to RGB
                
                # Store frame
                with self._frame_lock:
                    self._current_frame = frame
                    
            except Exception as e:
                logger.error(f"Error capturing screen: {e}")
                
            # Sleep to maintain target FPS
            elapsed = time.time() - start_time
            sleep_time = max(0, frame_interval - elapsed)
            if sleep_time > 0:
                time.sleep(sleep_time)
                
    def get_screen_size(self) -> tuple[int, int]:
        """
        Get screen dimensions
        
        Returns:
            Tuple of (width, height)
        """
        return self._monitor["width"], self._monitor["height"]
        
    def __del__(self):
        """Cleanup resources"""
        self.stop()
        if hasattr(self, '_sct'):
            self._sct.close()

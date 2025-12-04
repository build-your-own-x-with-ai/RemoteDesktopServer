"""Video encoding module for remote desktop server"""
import cv2
import numpy as np
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class VideoEncoder:
    """Encodes screen frames to H.264 format"""
    
    def __init__(self, width: int, height: int, quality: int = 80):
        """
        Initialize video encoder
        
        Args:
            width: Output video width
            height: Output video height
            quality: Encoding quality 0-100 (higher is better)
        """
        self.width = width
        self.height = height
        self.quality = max(0, min(100, quality))
        self._original_width = width
        self._original_height = height
        logger.info(f"VideoEncoder initialized: {width}x{height}, quality={quality}")
        
    def encode(self, frame: np.ndarray) -> bytes:
        """
        Encode a single frame to JPEG format (simplified for compatibility)
        
        Args:
            frame: numpy array containing frame in RGB format
            
        Returns:
            Compressed frame data as bytes
        """
        if frame is None:
            raise ValueError("Frame cannot be None")
            
        try:
            # Resize if needed
            if frame.shape[1] != self.width or frame.shape[0] != self.height:
                frame = cv2.resize(frame, (self.width, self.height), interpolation=cv2.INTER_LINEAR)
            
            # Convert RGB to BGR for OpenCV
            frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            # Encode to JPEG with quality parameter
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), self.quality]
            success, encoded = cv2.imencode('.jpg', frame_bgr, encode_param)
            
            if not success:
                raise RuntimeError("Failed to encode frame")
                
            return encoded.tobytes()
            
        except Exception as e:
            logger.error(f"Error encoding frame: {e}")
            raise
            
    def set_quality(self, quality: int) -> None:
        """
        Set encoding quality
        
        Args:
            quality: Quality value 0-100
        """
        if not 0 <= quality <= 100:
            raise ValueError("Quality must be between 0 and 100")
        self.quality = quality
        logger.info(f"Quality updated to {quality}")
        
    def set_resolution(self, width: int, height: int) -> None:
        """
        Set output resolution
        
        Args:
            width: Output width in pixels
            height: Output height in pixels
        """
        if width <= 0 or height <= 0:
            raise ValueError("Width and height must be positive")
        self.width = width
        self.height = height
        logger.info(f"Resolution updated to {width}x{height}")
        
    def get_compression_ratio(self, original_size: int, compressed_size: int) -> float:
        """
        Calculate compression ratio
        
        Args:
            original_size: Original frame size in bytes
            compressed_size: Compressed frame size in bytes
            
        Returns:
            Compression ratio (original/compressed)
        """
        if compressed_size == 0:
            return 0.0
        return original_size / compressed_size

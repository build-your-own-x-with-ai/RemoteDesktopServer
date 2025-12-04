"""Adaptive quality control for bandwidth management"""
import time
import logging
from typing import Deque
from collections import deque
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class NetworkMetrics:
    """Network performance metrics"""
    latency_ms: float
    packet_loss_rate: float
    bandwidth_kbps: float
    timestamp: float


class AdaptiveQualityController:
    """Controls video quality based on network conditions"""
    
    def __init__(self, min_fps: int = 15, max_fps: int = 60,
                 min_quality: int = 30, max_quality: int = 95):
        """
        Initialize adaptive quality controller
        
        Args:
            min_fps: Minimum frame rate
            max_fps: Maximum frame rate
            min_quality: Minimum encoding quality
            max_quality: Maximum encoding quality
        """
        self.min_fps = min_fps
        self.max_fps = max_fps
        self.min_quality = min_quality
        self.max_quality = max_quality
        
        self.current_fps = max_fps
        self.current_quality = max_quality
        
        # Metrics history for trend analysis
        self._latency_history: Deque[float] = deque(maxlen=10)
        self._bandwidth_history: Deque[float] = deque(maxlen=10)
        self._frame_size_history: Deque[int] = deque(maxlen=20)
        
        # Thresholds
        self.high_latency_threshold_ms = 200
        self.low_bandwidth_threshold_kbps = 1000
        
        logger.info(f"AdaptiveQualityController initialized: FPS {min_fps}-{max_fps}, Quality {min_quality}-{max_quality}")
        
    def update_metrics(self, latency_ms: float, bandwidth_kbps: float) -> None:
        """
        Update network metrics
        
        Args:
            latency_ms: Current latency in milliseconds
            bandwidth_kbps: Current bandwidth in kilobits per second
        """
        self._latency_history.append(latency_ms)
        self._bandwidth_history.append(bandwidth_kbps)
        
    def record_frame_size(self, size_bytes: int) -> None:
        """
        Record size of transmitted frame
        
        Args:
            size_bytes: Frame size in bytes
        """
        self._frame_size_history.append(size_bytes)
        
    def adjust_quality(self) -> tuple[int, int]:
        """
        Adjust quality parameters based on network conditions
        
        Returns:
            Tuple of (fps, quality)
        """
        if not self._latency_history or not self._bandwidth_history:
            return self.current_fps, self.current_quality
            
        # Calculate average metrics
        avg_latency = sum(self._latency_history) / len(self._latency_history)
        avg_bandwidth = sum(self._bandwidth_history) / len(self._bandwidth_history)
        
        # Determine if we need to adjust
        should_decrease = self._should_decrease_quality(avg_latency, avg_bandwidth)
        should_increase = self._should_increase_quality(avg_latency, avg_bandwidth)
        
        if should_decrease:
            self._decrease_quality()
        elif should_increase:
            self._increase_quality()
            
        logger.debug(f"Quality adjusted: FPS={self.current_fps}, Quality={self.current_quality}")
        return self.current_fps, self.current_quality
        
    def _should_decrease_quality(self, avg_latency: float, avg_bandwidth: float) -> bool:
        """
        Determine if quality should be decreased
        
        Args:
            avg_latency: Average latency in ms
            avg_bandwidth: Average bandwidth in kbps
            
        Returns:
            True if quality should be decreased
        """
        # High latency or low bandwidth indicates need to decrease quality
        if avg_latency > self.high_latency_threshold_ms:
            logger.info(f"High latency detected: {avg_latency:.1f}ms")
            return True
            
        if avg_bandwidth < self.low_bandwidth_threshold_kbps:
            logger.info(f"Low bandwidth detected: {avg_bandwidth:.1f}kbps")
            return True
            
        # Check if frame sizes are consistently large relative to bandwidth
        if self._frame_size_history:
            avg_frame_size_kb = (sum(self._frame_size_history) / len(self._frame_size_history)) / 1024
            required_bandwidth = avg_frame_size_kb * self.current_fps * 8  # Convert to kbps
            
            # More aggressive bandwidth check - use 60% threshold instead of 80%
            if required_bandwidth > avg_bandwidth * 0.6:  # Using 60% of available bandwidth
                logger.info(f"Frame size too large for bandwidth: {required_bandwidth:.1f}kbps required, {avg_bandwidth:.1f}kbps available")
                return True
                
        return False
        
    def _should_increase_quality(self, avg_latency: float, avg_bandwidth: float) -> bool:
        """
        Determine if quality can be increased
        
        Args:
            avg_latency: Average latency in ms
            avg_bandwidth: Average bandwidth in kbps
            
        Returns:
            True if quality can be increased
        """
        # Only increase if we're not at max and conditions are good
        if self.current_fps >= self.max_fps and self.current_quality >= self.max_quality:
            return False
            
        # Good latency and bandwidth indicates we can increase quality
        if avg_latency < self.high_latency_threshold_ms * 0.5 and \
           avg_bandwidth > self.low_bandwidth_threshold_kbps * 2:
            
            # Check if we have bandwidth headroom
            if self._frame_size_history:
                avg_frame_size_kb = (sum(self._frame_size_history) / len(self._frame_size_history)) / 1024
                required_bandwidth = avg_frame_size_kb * self.current_fps * 8
                
                if required_bandwidth < avg_bandwidth * 0.5:  # Using less than 50% of bandwidth
                    logger.info(f"Good conditions for quality increase: latency={avg_latency:.1f}ms, bandwidth={avg_bandwidth:.1f}kbps")
                    return True
                    
        return False
        
    def _decrease_quality(self) -> None:
        """Decrease quality parameters"""
        # Decrease both FPS and quality more aggressively for faster adaptation
        if self.current_fps > self.min_fps:
            self.current_fps = max(self.min_fps, self.current_fps - 5)
            logger.info(f"Decreased FPS to {self.current_fps}")
        
        if self.current_quality > self.min_quality:
            self.current_quality = max(self.min_quality, self.current_quality - 15)
            logger.info(f"Decreased quality to {self.current_quality}")
            
    def _increase_quality(self) -> None:
        """Increase quality parameters"""
        # First try to increase quality
        if self.current_quality < self.max_quality:
            self.current_quality = min(self.max_quality, self.current_quality + 10)
            logger.info(f"Increased quality to {self.current_quality}")
        # Then increase FPS
        elif self.current_fps < self.max_fps:
            self.current_fps = min(self.max_fps, self.current_fps + 5)
            logger.info(f"Increased FPS to {self.current_fps}")
            
    def get_current_settings(self) -> tuple[int, int]:
        """
        Get current quality settings
        
        Returns:
            Tuple of (fps, quality)
        """
        return self.current_fps, self.current_quality
        
    def reset(self) -> None:
        """Reset to maximum quality settings"""
        self.current_fps = self.max_fps
        self.current_quality = self.max_quality
        self._latency_history.clear()
        self._bandwidth_history.clear()
        self._frame_size_history.clear()
        logger.info("Quality settings reset to maximum")
        
    def estimate_bandwidth_usage(self) -> float:
        """
        Estimate current bandwidth usage in kbps
        
        Returns:
            Estimated bandwidth usage
        """
        if not self._frame_size_history:
            return 0.0
            
        avg_frame_size_kb = (sum(self._frame_size_history) / len(self._frame_size_history)) / 1024
        estimated_kbps = avg_frame_size_kb * self.current_fps * 8
        return estimated_kbps

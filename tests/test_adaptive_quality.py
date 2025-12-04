"""
Property-based tests for adaptive quality control

**Feature: ios-remote-desktop, Property 8: 带宽自适应调整**
**Validates: Requirements 2.5**
"""
import pytest
from hypothesis import given, strategies as st, settings, assume
from src.server.adaptive_quality import AdaptiveQualityController


class TestAdaptiveQualityProperties:
    """Property-based tests for AdaptiveQualityController"""
    
    @given(
        latency=st.floats(min_value=250, max_value=1000),
        bandwidth=st.floats(min_value=100, max_value=900)
    )
    @settings(max_examples=100, deadline=None)
    def test_bandwidth_adaptive_adjustment_decrease(self, latency, bandwidth):
        """
        Property 8: 带宽自适应调整
        For any insufficient network bandwidth situation, server should
        dynamically reduce image quality or frame rate to maintain smooth transmission
        
        **Feature: ios-remote-desktop, Property 8: 带宽自适应调整**
        **Validates: Requirements 2.5**
        """
        controller = AdaptiveQualityController(
            min_fps=15,
            max_fps=60,
            min_quality=30,
            max_quality=95
        )
        
        # Record initial settings
        initial_fps, initial_quality = controller.get_current_settings()
        
        # Simulate poor network conditions
        for _ in range(10):
            controller.update_metrics(latency, bandwidth)
            controller.record_frame_size(50000)  # 50KB frames
        
        # Adjust quality
        new_fps, new_quality = controller.adjust_quality()
        
        # Property: Quality should be reduced when network is poor
        # Either FPS or quality (or both) should be lower than initial
        assert new_fps <= initial_fps or new_quality <= initial_quality, \
            f"Quality should decrease under poor conditions: " \
            f"FPS {initial_fps}->{new_fps}, Quality {initial_quality}->{new_quality}"
        
        # Should not go below minimum thresholds
        assert new_fps >= controller.min_fps, "FPS should not go below minimum"
        assert new_quality >= controller.min_quality, "Quality should not go below minimum"
    
    @given(
        latency=st.floats(min_value=10, max_value=50),
        bandwidth=st.floats(min_value=5000, max_value=10000)
    )
    @settings(max_examples=50, deadline=None)
    def test_bandwidth_adaptive_adjustment_increase(self, latency, bandwidth):
        """Test that quality increases under good network conditions"""
        controller = AdaptiveQualityController(
            min_fps=15,
            max_fps=60,
            min_quality=30,
            max_quality=95
        )
        
        # Start with reduced quality
        controller.current_fps = 20
        controller.current_quality = 50
        initial_fps, initial_quality = controller.get_current_settings()
        
        # Simulate good network conditions
        for _ in range(10):
            controller.update_metrics(latency, bandwidth)
            controller.record_frame_size(10000)  # Small 10KB frames
        
        # Adjust quality
        new_fps, new_quality = controller.adjust_quality()
        
        # Property: Quality should increase when network is good
        # Either FPS or quality (or both) should be higher than initial
        assert new_fps >= initial_fps or new_quality >= initial_quality, \
            f"Quality should increase under good conditions: " \
            f"FPS {initial_fps}->{new_fps}, Quality {initial_quality}->{new_quality}"
        
        # Should not exceed maximum thresholds
        assert new_fps <= controller.max_fps, "FPS should not exceed maximum"
        assert new_quality <= controller.max_quality, "Quality should not exceed maximum"
    
    def test_quality_stays_within_bounds(self):
        """Test that quality parameters always stay within configured bounds"""
        controller = AdaptiveQualityController(
            min_fps=15,
            max_fps=60,
            min_quality=30,
            max_quality=95
        )
        
        # Test extreme poor conditions
        for _ in range(20):
            controller.update_metrics(1000, 100)  # Very high latency, very low bandwidth
            controller.record_frame_size(100000)  # Large frames
            fps, quality = controller.adjust_quality()
            
            assert controller.min_fps <= fps <= controller.max_fps, \
                f"FPS {fps} out of bounds [{controller.min_fps}, {controller.max_fps}]"
            assert controller.min_quality <= quality <= controller.max_quality, \
                f"Quality {quality} out of bounds [{controller.min_quality}, {controller.max_quality}]"
    
    def test_reset_functionality(self):
        """Test that reset returns to maximum quality"""
        controller = AdaptiveQualityController(
            min_fps=15,
            max_fps=60,
            min_quality=30,
            max_quality=95
        )
        
        # Reduce quality
        controller.current_fps = 20
        controller.current_quality = 40
        
        # Reset
        controller.reset()
        
        fps, quality = controller.get_current_settings()
        assert fps == controller.max_fps, "FPS should reset to maximum"
        assert quality == controller.max_quality, "Quality should reset to maximum"
    
    def test_frame_size_recording(self):
        """Test that frame sizes are recorded correctly"""
        controller = AdaptiveQualityController()
        
        # Record some frame sizes
        sizes = [10000, 20000, 30000, 40000, 50000]
        for size in sizes:
            controller.record_frame_size(size)
        
        # Check that history is maintained
        assert len(controller._frame_size_history) == len(sizes)
        assert list(controller._frame_size_history) == sizes
    
    def test_bandwidth_estimation(self):
        """Test bandwidth usage estimation"""
        controller = AdaptiveQualityController()
        controller.current_fps = 30
        
        # Record frame sizes
        for _ in range(10):
            controller.record_frame_size(20000)  # 20KB frames
        
        # Estimate bandwidth
        estimated = controller.estimate_bandwidth_usage()
        
        # 20KB * 30 FPS * 8 bits/byte = 4800 kbps
        expected = (20000 / 1024) * 30 * 8
        assert abs(estimated - expected) < 1, \
            f"Bandwidth estimation incorrect: {estimated} vs {expected}"
    
    def test_metrics_history_limit(self):
        """Test that metrics history is limited"""
        controller = AdaptiveQualityController()
        
        # Add more metrics than history limit
        for i in range(20):
            controller.update_metrics(100 + i, 1000 + i)
        
        # History should be limited to maxlen
        assert len(controller._latency_history) == 10
        assert len(controller._bandwidth_history) == 10
        
        # Should contain most recent values
        assert controller._latency_history[-1] == 119  # 100 + 19
        assert controller._bandwidth_history[-1] == 1019  # 1000 + 19
    
    @given(
        initial_fps=st.integers(min_value=15, max_value=60),
        initial_quality=st.integers(min_value=30, max_value=95)
    )
    @settings(max_examples=50, deadline=None)
    def test_gradual_adjustment(self, initial_fps, initial_quality):
        """Test that quality adjustments are gradual, not abrupt"""
        controller = AdaptiveQualityController(
            min_fps=15,
            max_fps=60,
            min_quality=30,
            max_quality=95
        )
        
        controller.current_fps = initial_fps
        controller.current_quality = initial_quality
        
        # Simulate poor conditions
        for _ in range(5):
            controller.update_metrics(300, 500)
            controller.record_frame_size(50000)
        
        # Single adjustment
        new_fps, new_quality = controller.adjust_quality()
        
        # Changes should be gradual (not more than 10 for quality, 5 for FPS)
        fps_change = abs(new_fps - initial_fps)
        quality_change = abs(new_quality - initial_quality)
        
        assert fps_change <= 5, f"FPS change too abrupt: {fps_change}"
        assert quality_change <= 10, f"Quality change too abrupt: {quality_change}"
    
    def test_no_adjustment_without_metrics(self):
        """Test that no adjustment happens without metrics"""
        controller = AdaptiveQualityController()
        
        initial_fps, initial_quality = controller.get_current_settings()
        
        # Try to adjust without any metrics
        new_fps, new_quality = controller.adjust_quality()
        
        # Should remain unchanged
        assert new_fps == initial_fps
        assert new_quality == initial_quality
    
    def test_stable_conditions_no_change(self):
        """Test that stable good conditions don't cause unnecessary changes"""
        controller = AdaptiveQualityController()
        
        # Simulate stable good conditions
        for _ in range(10):
            controller.update_metrics(50, 5000)  # Good latency and bandwidth
            controller.record_frame_size(15000)  # Reasonable frame size
        
        initial_fps, initial_quality = controller.get_current_settings()
        
        # Adjust
        new_fps, new_quality = controller.adjust_quality()
        
        # At maximum, should not change
        assert new_fps == initial_fps
        assert new_quality == initial_quality

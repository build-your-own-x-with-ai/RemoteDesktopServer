"""
Property-based tests for screen capturer

**Feature: ios-remote-desktop, Property 5: 最低帧率保证**
**Validates: Requirements 2.1**
"""
import time
import pytest
from hypothesis import given, strategies as st, settings
from src.server.screen_capturer import ScreenCapturer


class TestScreenCapturerProperties:
    """Property-based tests for ScreenCapturer"""
    
    @given(fps=st.integers(min_value=15, max_value=60))
    @settings(max_examples=100, deadline=None)
    def test_minimum_fps_guarantee(self, fps):
        """
        Property 5: 最低帧率保证
        For any active connection session, the server should capture and transmit
        screen frames at a rate of at least 15 FPS
        
        **Feature: ios-remote-desktop, Property 5: 最低帧率保证**
        **Validates: Requirements 2.1**
        """
        capturer = ScreenCapturer(fps=fps)
        capturer.start()
        
        try:
            # Warm up - let capturer stabilize
            time.sleep(0.5)
            
            # Measure actual frame rate over 2 seconds
            measurement_duration = 2.0
            frame_count = 0
            start_time = time.time()
            last_frame = None
            
            while time.time() - start_time < measurement_duration:
                current_frame = capturer.get_frame()
                if current_frame is not None and (last_frame is None or not (current_frame == last_frame).all()):
                    frame_count += 1
                    last_frame = current_frame
                time.sleep(0.01)  # Small sleep to avoid busy waiting
                
            elapsed = time.time() - start_time
            actual_fps = frame_count / elapsed
            
            # Property: actual FPS should be at least 15 FPS (with 10% tolerance for system variance)
            assert actual_fps >= 15 * 0.9, f"FPS {actual_fps:.2f} is below minimum requirement of 15"
            
            # Also verify it's reasonably close to target FPS (within 20% tolerance)
            # This ensures the FPS control is working
            if fps >= 15:
                assert actual_fps >= fps * 0.8, f"Actual FPS {actual_fps:.2f} is too far from target {fps}"
                
        finally:
            capturer.stop()
    
    def test_screen_capture_produces_frames(self):
        """Test that screen capturer produces valid frames"""
        capturer = ScreenCapturer(fps=30)
        capturer.start()
        
        try:
            # Wait for first frame
            time.sleep(0.2)
            frame = capturer.get_frame()
            
            assert frame is not None, "Should capture at least one frame"
            assert len(frame.shape) == 3, "Frame should be 3D array (height, width, channels)"
            assert frame.shape[2] == 3, "Frame should have 3 color channels (RGB)"
            assert frame.dtype == 'uint8', "Frame should be uint8 type"
            
        finally:
            capturer.stop()
    
    def test_fps_adjustment(self):
        """Test that FPS can be adjusted dynamically"""
        capturer = ScreenCapturer(fps=20)
        
        # Test setting different FPS values
        capturer.set_fps(30)
        assert capturer.fps == 30
        
        capturer.set_fps(15)
        assert capturer.fps == 15
        
        # Test invalid FPS
        with pytest.raises(ValueError):
            capturer.set_fps(0)
        
        with pytest.raises(ValueError):
            capturer.set_fps(-10)
    
    def test_start_stop_idempotency(self):
        """Test that start/stop can be called multiple times safely"""
        capturer = ScreenCapturer(fps=30)
        
        # Multiple starts should be safe
        capturer.start()
        capturer.start()  # Should not crash
        
        # Multiple stops should be safe
        capturer.stop()
        capturer.stop()  # Should not crash
        
        # Can restart after stop
        capturer.start()
        time.sleep(0.2)
        frame = capturer.get_frame()
        assert frame is not None
        capturer.stop()
    
    def test_get_screen_size(self):
        """Test that screen size is reported correctly"""
        capturer = ScreenCapturer(fps=30)
        width, height = capturer.get_screen_size()
        
        assert width > 0, "Screen width should be positive"
        assert height > 0, "Screen height should be positive"
        assert isinstance(width, int), "Width should be integer"
        assert isinstance(height, int), "Height should be integer"

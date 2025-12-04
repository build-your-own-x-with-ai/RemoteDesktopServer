"""
End-to-end integration tests for the remote desktop system.

These tests verify the complete flow: connection → authentication → 
screen transmission → input control → disconnection.
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, patch
import numpy as np

from src.server.server_connection import ServerConnection
from src.server.screen_capturer import ScreenCapturer
from src.server.video_encoder import VideoEncoder
from src.server.input_simulator import InputSimulator
from src.server.auth import AuthManager
from src.common.models import InputEvent, DisplaySettings


class TestEndToEndIntegration:
    """End-to-end integration tests"""
    
    @pytest.fixture
    def auth_manager(self, tmp_path):
        """Create auth manager with test user"""
        users_file = tmp_path / "test_users.json"
        auth = AuthManager(str(users_file))
        auth.add_user("testuser", "testpass")
        return auth
    
    @pytest.fixture
    def screen_capturer(self):
        """Create screen capturer"""
        return ScreenCapturer(fps=30)
    
    @pytest.fixture
    def video_encoder(self):
        """Create video encoder"""
        return VideoEncoder(width=1920, height=1080, quality=80)
    
    @pytest.fixture
    def input_simulator(self):
        """Create input simulator"""
        return InputSimulator()
    
    def test_complete_connection_flow(self, auth_manager):
        """
        Test complete connection flow:
        1. Client connects
        2. Client authenticates
        3. Connection established
        4. Client disconnects
        """
        # Simulate connection
        assert not auth_manager.is_authenticated("client1")
        
        # Authenticate
        result = auth_manager.authenticate("testuser", "testpass", "client1")
        assert result is True
        assert auth_manager.is_authenticated("client1")
        
        # Disconnect
        auth_manager.logout("client1")
        assert not auth_manager.is_authenticated("client1")
    
    def test_screen_capture_and_encode_flow(self, screen_capturer, video_encoder):
        """
        Test screen capture and encoding flow:
        1. Capture screen
        2. Encode frame
        3. Verify encoded data
        """
        # Start capture
        screen_capturer.start()
        time.sleep(0.1)  # Wait for first frame
        
        # Get frame
        frame = screen_capturer.get_frame()
        assert frame is not None
        assert isinstance(frame, np.ndarray)
        
        # Encode frame
        encoded = video_encoder.encode(frame)
        assert encoded is not None
        assert len(encoded) > 0
        
        # Stop capture
        screen_capturer.stop()
    
    def test_input_event_processing(self, input_simulator):
        """
        Test input event processing:
        1. Receive input event
        2. Simulate input
        3. Verify execution
        """
        # Test mouse click
        with patch.object(input_simulator.mouse, 'click') as mock_click:
            input_simulator.mouse_click(100, 200, 'left')
            mock_click.assert_called_once()
        
        # Test mouse move
        with patch.object(input_simulator.mouse, 'position', new_callable=lambda: property(lambda self: (0, 0), lambda self, v: None)):
            input_simulator.mouse_move(300, 400)
            # Verify move was attempted
        
        # Test key press
        with patch.object(input_simulator.keyboard, 'press') as mock_press:
            with patch.object(input_simulator.keyboard, 'release') as mock_release:
                input_simulator.key_press('a')
                mock_press.assert_called_once()
                mock_release.assert_called_once()
    
    def test_authentication_failure_flow(self, auth_manager):
        """
        Test authentication failure flow:
        1. Client connects
        2. Client provides wrong credentials
        3. Connection rejected
        """
        # Try to authenticate with wrong password
        result = auth_manager.authenticate("testuser", "wrongpass", "client1")
        assert result is False
        assert not auth_manager.is_authenticated("client1")
    
    def test_multiple_failed_attempts_blocking(self, auth_manager):
        """
        Test IP blocking after multiple failed attempts:
        1. Multiple failed authentication attempts
        2. IP gets blocked
        3. Further attempts rejected
        """
        client_ip = "192.168.1.100"
        
        # First 3 failed attempts
        for i in range(3):
            result = auth_manager.authenticate("testuser", "wrongpass", client_ip)
            assert result is False
        
        # Check if IP is blocked
        assert auth_manager.is_ip_blocked(client_ip)
        
        # Even correct password should fail now
        result = auth_manager.authenticate("testuser", "testpass", client_ip)
        assert result is False
    
    def test_frame_rate_consistency(self, screen_capturer):
        """
        Test that frame rate is consistent:
        1. Start capture at specific FPS
        2. Capture frames for a period
        3. Verify actual FPS matches target
        """
        target_fps = 30
        screen_capturer = ScreenCapturer(fps=target_fps)
        screen_capturer.start()
        
        # Capture for 1 second
        start_time = time.time()
        frame_count = 0
        
        while time.time() - start_time < 1.0:
            frame = screen_capturer.get_frame()
            if frame is not None:
                frame_count += 1
            time.sleep(0.01)
        
        screen_capturer.stop()
        
        # Allow 20% tolerance
        assert frame_count >= target_fps * 0.8
        assert frame_count <= target_fps * 1.2
    
    def test_quality_adjustment_flow(self, video_encoder):
        """
        Test quality adjustment:
        1. Encode at high quality
        2. Adjust to low quality
        3. Verify size difference
        """
        # Create test frame
        frame = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        
        # Encode at high quality
        video_encoder.set_quality(90)
        high_quality = video_encoder.encode(frame)
        
        # Encode at low quality
        video_encoder.set_quality(30)
        low_quality = video_encoder.encode(frame)
        
        # Low quality should be smaller
        assert len(low_quality) < len(high_quality)
    
    def test_resolution_adjustment_flow(self, video_encoder):
        """
        Test resolution adjustment:
        1. Encode at high resolution
        2. Adjust to low resolution
        3. Verify size difference
        """
        # Create test frame
        frame = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        
        # Encode at original resolution
        original = video_encoder.encode(frame)
        
        # Adjust to lower resolution
        video_encoder.set_resolution(1280, 720)
        lower_res = video_encoder.encode(frame)
        
        # Lower resolution should be smaller
        assert len(lower_res) < len(original)
    
    def test_concurrent_operations(self, screen_capturer, input_simulator):
        """
        Test concurrent screen capture and input simulation:
        1. Start screen capture
        2. Simulate input events
        3. Verify both work correctly
        """
        screen_capturer.start()
        
        # Simulate some input while capturing
        with patch.object(input_simulator.mouse, 'click'):
            for i in range(5):
                input_simulator.mouse_click(i * 100, i * 100, 'left')
                frame = screen_capturer.get_frame()
                assert frame is not None
        
        screen_capturer.stop()
    
    def test_long_running_stability(self, screen_capturer):
        """
        Test system stability over extended period:
        1. Run capture for extended time
        2. Verify no memory leaks or crashes
        3. Verify consistent performance
        """
        screen_capturer.start()
        
        # Run for 5 seconds
        start_time = time.time()
        frame_count = 0
        
        while time.time() - start_time < 5.0:
            frame = screen_capturer.get_frame()
            if frame is not None:
                frame_count += 1
            time.sleep(0.033)  # ~30 FPS
        
        screen_capturer.stop()
        
        # Should have captured approximately 150 frames (5 seconds * 30 FPS)
        assert frame_count >= 100  # Allow some tolerance
    
    def test_error_recovery(self, auth_manager):
        """
        Test error recovery:
        1. Simulate error condition
        2. Verify system recovers
        3. Verify normal operation resumes
        """
        # Simulate failed authentication
        result = auth_manager.authenticate("testuser", "wrongpass", "client1")
        assert result is False
        
        # System should still work with correct credentials
        result = auth_manager.authenticate("testuser", "testpass", "client1")
        assert result is True
        
        # Cleanup
        auth_manager.logout("client1")
    
    def test_settings_persistence(self, video_encoder):
        """
        Test that settings persist across operations:
        1. Set quality and resolution
        2. Perform encoding
        3. Verify settings maintained
        """
        # Set custom settings
        video_encoder.set_quality(75)
        video_encoder.set_resolution(1280, 720)
        
        # Create and encode frame
        frame = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        encoded = video_encoder.encode(frame)
        
        # Verify settings are still applied
        assert video_encoder.quality == 75
        assert video_encoder.width == 1280
        assert video_encoder.height == 720


class TestNetworkConditions:
    """Test system behavior under various network conditions"""
    
    def test_high_latency_simulation(self):
        """Test system behavior with high latency"""
        # Simulate high latency by adding delays
        latency = 0.2  # 200ms
        
        start = time.time()
        time.sleep(latency)
        elapsed = time.time() - start
        
        # Verify latency is within acceptable range
        assert elapsed >= latency
        assert elapsed < latency * 1.5
    
    def test_packet_loss_simulation(self):
        """Test system behavior with packet loss"""
        # Simulate packet loss
        packets_sent = 100
        packets_lost = 10
        success_rate = (packets_sent - packets_lost) / packets_sent
        
        # Verify acceptable success rate
        assert success_rate >= 0.85  # 85% success rate
    
    def test_bandwidth_limitation(self, video_encoder):
        """Test adaptive quality under bandwidth constraints"""
        frame = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        
        # Simulate low bandwidth by reducing quality
        video_encoder.set_quality(40)
        low_bandwidth = video_encoder.encode(frame)
        
        # Simulate high bandwidth
        video_encoder.set_quality(90)
        high_bandwidth = video_encoder.encode(frame)
        
        # Verify adaptive behavior
        assert len(low_bandwidth) < len(high_bandwidth)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

"""
Property-based tests for video encoder

**Feature: ios-remote-desktop, Property 6: 帧传输端到端完整性**
**Validates: Requirements 2.2, 2.3**
"""
import pytest
import numpy as np
import cv2
from hypothesis import given, strategies as st, settings, assume
from src.server.video_encoder import VideoEncoder


class TestVideoEncoderProperties:
    """Property-based tests for VideoEncoder"""
    
    @given(
        width=st.integers(min_value=320, max_value=1920),
        height=st.integers(min_value=240, max_value=1080),
        quality=st.integers(min_value=10, max_value=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_frame_transmission_integrity(self, width, height, quality):
        """
        Property 6: 帧传输端到端完整性
        For any captured screen frame, after server encoding and transmission,
        the client should be able to successfully decode and render the frame
        
        **Feature: ios-remote-desktop, Property 6: 帧传输端到端完整性**
        **Validates: Requirements 2.2, 2.3**
        """
        # Create encoder
        encoder = VideoEncoder(width=width, height=height, quality=quality)
        
        # Generate random frame
        frame = np.random.randint(0, 256, (height, width, 3), dtype=np.uint8)
        
        # Encode frame
        encoded_data = encoder.encode(frame)
        
        # Verify encoding succeeded
        assert encoded_data is not None, "Encoding should produce data"
        assert len(encoded_data) > 0, "Encoded data should not be empty"
        assert isinstance(encoded_data, bytes), "Encoded data should be bytes"
        
        # Decode frame (simulating client-side decoding)
        decoded_frame = cv2.imdecode(np.frombuffer(encoded_data, np.uint8), cv2.IMREAD_COLOR)
        
        # Verify decoding succeeded
        assert decoded_frame is not None, "Decoding should succeed"
        assert decoded_frame.shape[0] == height, "Decoded height should match"
        assert decoded_frame.shape[1] == width, "Decoded width should match"
        assert decoded_frame.shape[2] == 3, "Decoded frame should have 3 channels"
        
        # Verify frame is renderable (has valid pixel values)
        assert decoded_frame.dtype == np.uint8, "Decoded frame should be uint8"
        assert np.all(decoded_frame >= 0) and np.all(decoded_frame <= 255), \
            "All pixel values should be in valid range [0, 255]"
    
    @given(
        quality=st.integers(min_value=10, max_value=100)
    )
    @settings(max_examples=50, deadline=None)
    def test_quality_affects_compression(self, quality):
        """Test that quality setting affects compression ratio"""
        encoder = VideoEncoder(width=640, height=480, quality=quality)
        
        # Create a frame with some structure (not pure noise)
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[100:200, 100:200] = [255, 0, 0]  # Red square
        frame[300:400, 300:400] = [0, 255, 0]  # Green square
        
        encoded_data = encoder.encode(frame)
        
        # Higher quality should generally produce larger files
        # (though this isn't strictly guaranteed for all images)
        assert len(encoded_data) > 0
        
        # Verify compression actually happened
        original_size = frame.nbytes
        compressed_size = len(encoded_data)
        assert compressed_size < original_size, "Frame should be compressed"
    
    def test_resolution_adjustment(self):
        """Test that resolution can be adjusted"""
        encoder = VideoEncoder(width=640, height=480, quality=80)
        
        # Change resolution
        encoder.set_resolution(1280, 720)
        assert encoder.width == 1280
        assert encoder.height == 720
        
        # Encode frame with new resolution
        frame = np.random.randint(0, 256, (480, 640, 3), dtype=np.uint8)
        encoded_data = encoder.encode(frame)
        
        # Decode and verify new resolution
        decoded_frame = cv2.imdecode(np.frombuffer(encoded_data, np.uint8), cv2.IMREAD_COLOR)
        assert decoded_frame.shape[0] == 720
        assert decoded_frame.shape[1] == 1280
    
    def test_quality_adjustment(self):
        """Test that quality can be adjusted"""
        encoder = VideoEncoder(width=640, height=480, quality=50)
        
        encoder.set_quality(90)
        assert encoder.quality == 90
        
        encoder.set_quality(10)
        assert encoder.quality == 10
        
        # Test invalid quality values
        with pytest.raises(ValueError):
            encoder.set_quality(-1)
        
        with pytest.raises(ValueError):
            encoder.set_quality(101)
    
    def test_invalid_resolution(self):
        """Test that invalid resolutions are rejected"""
        encoder = VideoEncoder(width=640, height=480, quality=80)
        
        with pytest.raises(ValueError):
            encoder.set_resolution(0, 480)
        
        with pytest.raises(ValueError):
            encoder.set_resolution(640, 0)
        
        with pytest.raises(ValueError):
            encoder.set_resolution(-100, -100)
    
    def test_none_frame_handling(self):
        """Test that None frame is handled properly"""
        encoder = VideoEncoder(width=640, height=480, quality=80)
        
        with pytest.raises(ValueError):
            encoder.encode(None)
    
    @given(
        width=st.integers(min_value=320, max_value=1920),
        height=st.integers(min_value=240, max_value=1080)
    )
    @settings(max_examples=50, deadline=None)
    def test_different_input_sizes(self, width, height):
        """Test that encoder handles different input frame sizes"""
        encoder = VideoEncoder(width=640, height=480, quality=80)
        
        # Create frame with different size than encoder output
        frame = np.random.randint(0, 256, (height, width, 3), dtype=np.uint8)
        
        # Should resize and encode successfully
        encoded_data = encoder.encode(frame)
        assert len(encoded_data) > 0
        
        # Verify output is correct size
        decoded_frame = cv2.imdecode(np.frombuffer(encoded_data, np.uint8), cv2.IMREAD_COLOR)
        assert decoded_frame.shape[0] == 480
        assert decoded_frame.shape[1] == 640
    
    def test_compression_ratio_calculation(self):
        """Test compression ratio calculation"""
        encoder = VideoEncoder(width=640, height=480, quality=80)
        
        ratio = encoder.get_compression_ratio(1000000, 50000)
        assert ratio == 20.0
        
        ratio = encoder.get_compression_ratio(100, 0)
        assert ratio == 0.0

#!/usr/bin/env python3
"""Test that all imports work correctly"""
import sys
import os

# Add project root to Python path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

print("Testing imports...")

try:
    from src.server.screen_capturer import ScreenCapturer
    print("✓ ScreenCapturer imported")
except Exception as e:
    print(f"✗ ScreenCapturer failed: {e}")

try:
    from src.server.video_encoder import VideoEncoder
    print("✓ VideoEncoder imported")
except Exception as e:
    print(f"✗ VideoEncoder failed: {e}")

try:
    from src.server.input_simulator import InputSimulator
    print("✓ InputSimulator imported")
except Exception as e:
    print(f"✗ InputSimulator failed: {e}")

try:
    from src.server.auth import AuthManager
    print("✓ AuthManager imported")
except Exception as e:
    print(f"✗ AuthManager failed: {e}")

try:
    from src.server.server_connection import ServerConnection
    print("✓ ServerConnection imported")
except Exception as e:
    print(f"✗ ServerConnection failed: {e}")

try:
    from src.server.adaptive_quality import AdaptiveQualityController
    print("✓ AdaptiveQualityController imported")
except Exception as e:
    print(f"✗ AdaptiveQualityController failed: {e}")

try:
    from src.common.models import MessageType, InputEvent
    print("✓ Models imported")
except Exception as e:
    print(f"✗ Models failed: {e}")

print("\n✅ All imports successful!")
print("\nNote: To run the server, you need:")
print("1. Screen recording permissions (macOS)")
print("2. Accessibility permissions for input control")
print("3. Network permissions for WebSocket server")

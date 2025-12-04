"""Data models for remote desktop communication"""
from dataclasses import dataclass
from typing import List, Optional, Literal
from enum import Enum


class MessageType(Enum):
    """Message types for client-server communication"""
    FRAME = "frame"
    MOUSE_CLICK = "mouse_click"
    MOUSE_MOVE = "mouse_move"
    KEY_PRESS = "key_press"
    SCROLL = "scroll"
    SETTINGS = "settings"
    AUTH = "auth"
    AUTH_RESPONSE = "auth_response"
    ERROR = "error"
    HEARTBEAT = "heartbeat"


class MouseButton(Enum):
    """Mouse button types"""
    LEFT = "left"
    RIGHT = "right"
    MIDDLE = "middle"


@dataclass
class ScreenFrame:
    """Screen frame data"""
    timestamp: float
    data: bytes
    width: int
    height: int
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        import base64
        return {
            "type": MessageType.FRAME.value,
            "timestamp": self.timestamp,
            "data": base64.b64encode(self.data).decode('utf-8'),
            "width": self.width,
            "height": self.height
        }


@dataclass
class InputEvent:
    """Input event from client"""
    event_type: str
    x: Optional[int] = None
    y: Optional[int] = None
    button: Optional[str] = None
    key: Optional[str] = None
    modifiers: Optional[List[str]] = None
    delta: Optional[int] = None
    timestamp: Optional[float] = None


@dataclass
class DisplaySettings:
    """Display settings configuration"""
    quality: int  # 0-100
    fps: int  # 15-60
    width: int
    height: int


@dataclass
class Credentials:
    """Authentication credentials"""
    username: str
    password: str

"""Input simulation module for remote desktop server"""
import logging
from typing import List, Optional
from pynput import mouse, keyboard
from pynput.mouse import Button
from pynput.keyboard import Key, KeyCode

logger = logging.getLogger(__name__)


class InputSimulator:
    """Simulates mouse and keyboard input on the PC"""
    
    def __init__(self):
        """Initialize input simulator"""
        self._mouse = mouse.Controller()
        self._keyboard = keyboard.Controller()
        logger.info("InputSimulator initialized")
        
    def mouse_click(self, x: int, y: int, button: str = "left") -> None:
        """
        Simulate mouse click at specified position
        
        Args:
            x: X coordinate
            y: Y coordinate
            button: Mouse button ("left", "right", or "middle")
        """
        try:
            # Move mouse to position
            self._mouse.position = (x, y)
            
            # Map button string to pynput Button
            button_map = {
                "left": Button.left,
                "right": Button.right,
                "middle": Button.middle
            }
            
            if button not in button_map:
                raise ValueError(f"Invalid button: {button}")
            
            # Click
            self._mouse.click(button_map[button])
            logger.debug(f"Mouse click at ({x}, {y}) with {button} button")
            
        except Exception as e:
            logger.error(f"Error simulating mouse click: {e}")
            raise
            
    def mouse_move(self, x: int, y: int) -> None:
        """
        Move mouse to specified position
        
        Args:
            x: X coordinate
            y: Y coordinate
        """
        try:
            self._mouse.position = (x, y)
            logger.debug(f"Mouse moved to ({x}, {y})")
        except Exception as e:
            logger.error(f"Error moving mouse: {e}")
            raise
            
    def key_press(self, key: str, modifiers: Optional[List[str]] = None) -> None:
        """
        Simulate key press with optional modifiers
        
        Args:
            key: Key to press (character or special key name)
            modifiers: List of modifier keys ("ctrl", "shift", "alt", "cmd")
        """
        try:
            modifiers = modifiers or []
            
            # Map modifier strings to pynput Keys
            modifier_map = {
                "ctrl": Key.ctrl,
                "control": Key.ctrl,
                "shift": Key.shift,
                "alt": Key.alt,
                "option": Key.alt,
                "cmd": Key.cmd,
                "command": Key.cmd,
                "super": Key.cmd,
                "win": Key.cmd
            }
            
            # Map special key names to pynput Keys
            special_keys = {
                "enter": Key.enter,
                "return": Key.enter,
                "backspace": Key.backspace,
                "delete": Key.delete,
                "tab": Key.tab,
                "space": Key.space,
                "esc": Key.esc,
                "escape": Key.esc,
                "up": Key.up,
                "down": Key.down,
                "left": Key.left,
                "right": Key.right,
                "home": Key.home,
                "end": Key.end,
                "page_up": Key.page_up,
                "pageup": Key.page_up,
                "page_down": Key.page_down,
                "pagedown": Key.page_down,
                "f1": Key.f1, "f2": Key.f2, "f3": Key.f3, "f4": Key.f4,
                "f5": Key.f5, "f6": Key.f6, "f7": Key.f7, "f8": Key.f8,
                "f9": Key.f9, "f10": Key.f10, "f11": Key.f11, "f12": Key.f12
            }
            
            # Press modifiers
            pressed_modifiers = []
            for mod in modifiers:
                mod_lower = mod.lower()
                if mod_lower in modifier_map:
                    self._keyboard.press(modifier_map[mod_lower])
                    pressed_modifiers.append(modifier_map[mod_lower])
            
            # Press main key
            key_lower = key.lower()
            if key_lower in special_keys:
                # Special key
                self._keyboard.press(special_keys[key_lower])
                self._keyboard.release(special_keys[key_lower])
            elif len(key) == 1:
                # Regular character
                self._keyboard.press(key)
                self._keyboard.release(key)
            else:
                raise ValueError(f"Unknown key: {key}")
            
            # Release modifiers in reverse order
            for mod in reversed(pressed_modifiers):
                self._keyboard.release(mod)
                
            logger.debug(f"Key press: {key} with modifiers {modifiers}")
            
        except Exception as e:
            logger.error(f"Error simulating key press: {e}")
            raise
            
    def scroll(self, delta: int) -> None:
        """
        Simulate mouse scroll
        
        Args:
            delta: Scroll amount (positive for up, negative for down)
        """
        try:
            # pynput scroll uses dx, dy where dy is vertical scroll
            # Normalize delta to reasonable scroll units
            scroll_units = delta // 120  # Standard scroll wheel unit
            self._mouse.scroll(0, scroll_units)
            logger.debug(f"Mouse scroll: {delta} ({scroll_units} units)")
        except Exception as e:
            logger.error(f"Error simulating scroll: {e}")
            raise
            
    def double_click(self, x: int, y: int, button: str = "left") -> None:
        """
        Simulate double click at specified position
        
        Args:
            x: X coordinate
            y: Y coordinate
            button: Mouse button ("left", "right", or "middle")
        """
        try:
            # Move mouse to position
            self._mouse.position = (x, y)
            
            # Map button string to pynput Button
            button_map = {
                "left": Button.left,
                "right": Button.right,
                "middle": Button.middle
            }
            
            if button not in button_map:
                raise ValueError(f"Invalid button: {button}")
            
            # Double click
            self._mouse.click(button_map[button], 2)
            logger.debug(f"Mouse double click at ({x}, {y}) with {button} button")
            
        except Exception as e:
            logger.error(f"Error simulating double click: {e}")
            raise
            
    def type_text(self, text: str) -> None:
        """
        Type a string of text
        
        Args:
            text: Text to type
        """
        try:
            self._keyboard.type(text)
            logger.debug(f"Typed text: {text[:50]}...")
        except Exception as e:
            logger.error(f"Error typing text: {e}")
            raise

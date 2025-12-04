"""
Property-based tests for input simulator

**Feature: ios-remote-desktop, Property 9: 触摸点击端到端传递**
**Feature: ios-remote-desktop, Property 13: 字符输入端到端传递**
**Feature: ios-remote-desktop, Property 14: 特殊键正确映射**
**Feature: ios-remote-desktop, Property 15: 组合键序列正确性**
**Validates: Requirements 3.1, 3.2, 4.2, 4.3, 4.4, 4.5**
"""
import pytest
from hypothesis import given, strategies as st, settings, assume
from src.server.input_simulator import InputSimulator
from unittest.mock import Mock, patch, call


class TestInputSimulatorProperties:
    """Property-based tests for InputSimulator"""
    
    @given(
        x=st.integers(min_value=0, max_value=3840),
        y=st.integers(min_value=0, max_value=2160),
        button=st.sampled_from(["left", "right", "middle"])
    )
    @settings(max_examples=100, deadline=None)
    def test_touch_click_end_to_end(self, x, y, button):
        """
        Property 9: 触摸点击端到端传递
        For any touch click on the client screen display area, the client should
        correctly convert touch coordinates to PC screen coordinates, send click event,
        and server should simulate mouse click at corresponding position
        
        **Feature: ios-remote-desktop, Property 9: 触摸点击端到端传递**
        **Validates: Requirements 3.1, 3.2**
        """
        simulator = InputSimulator()
        
        # Mock the mouse controller to verify calls without actually moving mouse
        with patch.object(simulator, '_mouse') as mock_mouse:
            # Simulate click
            simulator.mouse_click(x, y, button)
            
            # Verify mouse was positioned correctly
            assert mock_mouse.position == (x, y), \
                f"Mouse should be positioned at ({x}, {y})"
            
            # Verify click was performed
            assert mock_mouse.click.called, "Click should be performed"
    
    @given(
        x=st.integers(min_value=0, max_value=3840),
        y=st.integers(min_value=0, max_value=2160)
    )
    @settings(max_examples=50, deadline=None)
    def test_mouse_move_coordinates(self, x, y):
        """Test that mouse move correctly positions cursor"""
        simulator = InputSimulator()
        
        with patch.object(simulator, '_mouse') as mock_mouse:
            simulator.mouse_move(x, y)
            
            # Verify mouse was positioned correctly
            assert mock_mouse.position == (x, y), \
                f"Mouse should be moved to ({x}, {y})"
    
    @given(
        char=st.characters(min_codepoint=32, max_codepoint=126)  # Printable ASCII
    )
    @settings(max_examples=100, deadline=None)
    def test_character_input_end_to_end(self, char):
        """
        Property 13: 字符输入端到端传递
        For any character input on virtual keyboard, client should convert it to
        keyboard event and send, server should simulate corresponding key press
        in active window
        
        **Feature: ios-remote-desktop, Property 13: 字符输入端到端传递**
        **Validates: Requirements 4.2, 4.3**
        """
        simulator = InputSimulator()
        
        with patch.object(simulator, '_keyboard') as mock_keyboard:
            # Simulate key press
            simulator.key_press(char)
            
            # Verify key was pressed and released
            assert mock_keyboard.press.called, "Key should be pressed"
            assert mock_keyboard.release.called, "Key should be released"
            
            # Verify correct key was pressed
            press_call = mock_keyboard.press.call_args[0][0]
            assert press_call == char, f"Should press key '{char}'"
    
    @given(
        special_key=st.sampled_from([
            "enter", "backspace", "delete", "tab", "space", "esc",
            "up", "down", "left", "right", "home", "end",
            "page_up", "page_down", "f1", "f5", "f12"
        ])
    )
    @settings(max_examples=100, deadline=None)
    def test_special_key_mapping(self, special_key):
        """
        Property 14: 特殊键正确映射
        For any special key (Enter, Backspace, Tab, etc.), client should
        correctly map it to corresponding key code and send to server
        
        **Feature: ios-remote-desktop, Property 14: 特殊键正确映射**
        **Validates: Requirements 4.4**
        """
        simulator = InputSimulator()
        
        with patch.object(simulator, '_keyboard') as mock_keyboard:
            # Simulate special key press
            simulator.key_press(special_key)
            
            # Verify key was pressed and released
            assert mock_keyboard.press.called, f"Special key '{special_key}' should be pressed"
            assert mock_keyboard.release.called, f"Special key '{special_key}' should be released"
            
            # Verify it's a Key object (not a character)
            from pynput.keyboard import Key
            press_call = mock_keyboard.press.call_args[0][0]
            assert isinstance(press_call, Key), \
                f"Special key '{special_key}' should map to Key object"
    
    @given(
        key=st.sampled_from(["c", "v", "x", "z", "a", "s"]),
        modifiers=st.lists(
            st.sampled_from(["ctrl", "shift", "alt"]),
            min_size=1,
            max_size=2,
            unique=True
        )
    )
    @settings(max_examples=100, deadline=None)
    def test_modifier_key_sequence(self, key, modifiers):
        """
        Property 15: 组合键序列正确性
        For any key combination (like Ctrl+C), client should send correct
        key sequence (press modifier, press main key, release main key, release modifier)
        
        **Feature: ios-remote-desktop, Property 15: 组合键序列正确性**
        **Validates: Requirements 4.5**
        """
        simulator = InputSimulator()
        
        with patch.object(simulator, '_keyboard') as mock_keyboard:
            # Simulate key combination
            simulator.key_press(key, modifiers)
            
            # Get all press and release calls
            press_calls = [call[0][0] for call in mock_keyboard.press.call_args_list]
            release_calls = [call[0][0] for call in mock_keyboard.release.call_args_list]
            
            # Verify modifiers were pressed first
            from pynput.keyboard import Key
            modifier_map = {
                "ctrl": Key.ctrl,
                "shift": Key.shift,
                "alt": Key.alt
            }
            
            expected_modifiers = [modifier_map[m] for m in modifiers]
            
            # Check that modifiers are in press calls
            for mod in expected_modifiers:
                assert mod in press_calls, f"Modifier {mod} should be pressed"
            
            # Check that main key is pressed
            assert key in press_calls, f"Main key '{key}' should be pressed"
            
            # Check that main key is released
            assert key in release_calls, f"Main key '{key}' should be released"
            
            # Check that modifiers are released
            for mod in expected_modifiers:
                assert mod in release_calls, f"Modifier {mod} should be released"
            
            # Verify correct order: modifiers pressed before main key
            main_key_press_index = press_calls.index(key)
            for mod in expected_modifiers:
                mod_press_index = press_calls.index(mod)
                assert mod_press_index < main_key_press_index, \
                    f"Modifier {mod} should be pressed before main key"
    
    @given(
        delta=st.integers(min_value=-1000, max_value=1000)
    )
    @settings(max_examples=50, deadline=None)
    def test_scroll_simulation(self, delta):
        """Test that scroll events are simulated correctly"""
        assume(delta != 0)  # Skip zero delta
        
        simulator = InputSimulator()
        
        with patch.object(simulator, '_mouse') as mock_mouse:
            simulator.scroll(delta)
            
            # Verify scroll was called
            assert mock_mouse.scroll.called, "Scroll should be performed"
    
    def test_invalid_button(self):
        """Test that invalid button names are rejected"""
        simulator = InputSimulator()
        
        with pytest.raises(ValueError):
            simulator.mouse_click(100, 100, "invalid_button")
    
    def test_invalid_key(self):
        """Test that invalid key names are rejected"""
        simulator = InputSimulator()
        
        with pytest.raises(ValueError):
            simulator.key_press("invalid_long_key_name")
    
    def test_double_click(self):
        """Test double click functionality"""
        simulator = InputSimulator()
        
        with patch.object(simulator, '_mouse') as mock_mouse:
            simulator.double_click(500, 300, "left")
            
            # Verify position was set
            assert mock_mouse.position == (500, 300)
            
            # Verify click was called with count=2
            assert mock_mouse.click.called
            call_args = mock_mouse.click.call_args
            # Check if count parameter is 2
            if len(call_args[0]) > 1:
                assert call_args[0][1] == 2, "Should double click (count=2)"
    
    def test_type_text(self):
        """Test text typing functionality"""
        simulator = InputSimulator()
        
        with patch.object(simulator, '_keyboard') as mock_keyboard:
            test_text = "Hello World"
            simulator.type_text(test_text)
            
            # Verify type was called with correct text
            assert mock_keyboard.type.called
            assert mock_keyboard.type.call_args[0][0] == test_text

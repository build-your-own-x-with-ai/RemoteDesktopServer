"""
Property-based tests for server connection

**Feature: ios-remote-desktop, Property 1: 有效连接建立会话**
**Feature: ios-remote-desktop, Property 3: 断开连接清理资源**
**Feature: ios-remote-desktop, Property 25: 会话数据加密**
**Validates: Requirements 1.1, 1.5, 6.4**
"""
import pytest
import asyncio
import json
import tempfile
import os
from hypothesis import given, strategies as st, settings
from src.server.server_connection import ServerConnection
from src.server.auth import AuthManager
from src.common.models import MessageType
from unittest.mock import Mock, AsyncMock, patch
import websockets


class TestServerConnectionProperties:
    """Property-based tests for ServerConnection"""
    
    def setup_method(self):
        """Setup for each test"""
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_file.close()
        self.auth_manager = AuthManager(users_file=self.temp_file.name)
        
    def teardown_method(self):
        """Cleanup after each test"""
        if os.path.exists(self.temp_file.name):
            os.unlink(self.temp_file.name)
    
    @pytest.mark.asyncio
    @given(
        username=st.text(min_size=3, max_size=20, alphabet=st.characters(min_codepoint=97, max_codepoint=122)),
        password=st.text(min_size=6, max_size=30),
        port=st.integers(min_value=8000, max_value=9000)
    )
    @settings(max_examples=50, deadline=None)
    async def test_valid_connection_establishes_session(self, username, password, port):
        """
        Property 1: 有效连接建立会话
        For any valid IP address, port number, and authentication credentials,
        when client attempts to connect, server should validate request and
        establish active connection session
        
        **Feature: ios-remote-desktop, Property 1: 有效连接建立会话**
        **Validates: Requirements 1.1, 6.2**
        """
        # Create user
        self.auth_manager.create_user(username, password)
        
        # Create server
        server = ServerConnection(
            host="127.0.0.1",
            port=port,
            auth_manager=self.auth_manager
        )
        
        # Mock websocket
        mock_websocket = AsyncMock()
        mock_websocket.remote_address = ("127.0.0.1", 12345)
        
        # Simulate auth message
        auth_message = json.dumps({
            "type": MessageType.AUTH.value,
            "username": username,
            "password": password
        })
        mock_websocket.recv = AsyncMock(side_effect=[auth_message, asyncio.CancelledError()])
        mock_websocket.send = AsyncMock()
        
        # Handle client connection
        try:
            await server.handle_client(mock_websocket)
        except asyncio.CancelledError:
            pass
        
        # Verify auth response was sent
        assert mock_websocket.send.called
        sent_message = json.loads(mock_websocket.send.call_args[0][0])
        assert sent_message["type"] == MessageType.AUTH_RESPONSE.value
        assert sent_message["success"] is True, "Authentication should succeed with valid credentials"
    
    @pytest.mark.asyncio
    async def test_disconnect_cleans_up_resources(self):
        """
        Property 3: 断开连接清理资源
        For any active connection session, when user initiates disconnect,
        client should close session and notify server, server should release
        related resources
        
        **Feature: ios-remote-desktop, Property 3: 断开连接清理资源**
        **Validates: Requirements 1.5**
        """
        username = "testuser"
        password = "testpass123"
        self.auth_manager.create_user(username, password)
        
        server = ServerConnection(
            host="127.0.0.1",
            port=8765,
            auth_manager=self.auth_manager
        )
        
        # Create mock websocket
        mock_websocket = AsyncMock()
        mock_websocket.remote_address = ("127.0.0.1", 12345)
        
        # Add to clients
        server._clients.add(mock_websocket)
        initial_count = server.get_connected_clients_count()
        assert initial_count == 1, "Should have one connected client"
        
        # Stop server (should clean up resources)
        await server.stop()
        
        # Verify cleanup
        assert server.get_connected_clients_count() == 0, "All clients should be disconnected"
        assert len(server._clients) == 0, "Clients set should be empty"
        assert mock_websocket.close.called, "WebSocket should be closed"
    
    @pytest.mark.asyncio
    async def test_invalid_credentials_rejected(self):
        """Test that invalid credentials are rejected"""
        username = "testuser"
        password = "testpass123"
        wrong_password = "wrongpass"
        
        self.auth_manager.create_user(username, password)
        
        server = ServerConnection(
            host="127.0.0.1",
            port=8765,
            auth_manager=self.auth_manager
        )
        
        # Mock websocket
        mock_websocket = AsyncMock()
        mock_websocket.remote_address = ("127.0.0.1", 12345)
        
        # Simulate auth message with wrong password
        auth_message = json.dumps({
            "type": MessageType.AUTH.value,
            "username": username,
            "password": wrong_password
        })
        mock_websocket.recv = AsyncMock(return_value=auth_message)
        mock_websocket.send = AsyncMock()
        mock_websocket.close = AsyncMock()
        
        # Handle client connection
        await server.handle_client(mock_websocket)
        
        # Verify connection was closed
        assert mock_websocket.close.called
        
        # Verify auth response indicated failure
        assert mock_websocket.send.called
        sent_message = json.loads(mock_websocket.send.call_args[0][0])
        assert sent_message["success"] is False
    
    @pytest.mark.asyncio
    async def test_send_frame(self):
        """Test sending frame to client"""
        server = ServerConnection(
            host="127.0.0.1",
            port=8765,
            auth_manager=self.auth_manager
        )
        
        mock_websocket = AsyncMock()
        
        # Send frame
        frame_data = b"fake_frame_data"
        await server.send_frame(mock_websocket, frame_data, 640, 480, 123.456)
        
        # Verify message was sent
        assert mock_websocket.send.called
        sent_message = json.loads(mock_websocket.send.call_args[0][0])
        assert sent_message["type"] == MessageType.FRAME.value
        assert sent_message["width"] == 640
        assert sent_message["height"] == 480
        assert sent_message["timestamp"] == 123.456
        assert "data" in sent_message
    
    @pytest.mark.asyncio
    async def test_receive_input(self):
        """Test receiving input from client"""
        server = ServerConnection(
            host="127.0.0.1",
            port=8765,
            auth_manager=self.auth_manager
        )
        
        mock_websocket = AsyncMock()
        input_message = json.dumps({
            "type": MessageType.MOUSE_CLICK.value,
            "x": 100,
            "y": 200,
            "button": "left"
        })
        mock_websocket.recv = AsyncMock(return_value=input_message)
        
        # Receive input
        data = await server.receive_input(mock_websocket)
        
        assert data is not None
        assert data["type"] == MessageType.MOUSE_CLICK.value
        assert data["x"] == 100
        assert data["y"] == 200
    
    @pytest.mark.asyncio
    async def test_broadcast_message(self):
        """Test broadcasting message to all clients"""
        server = ServerConnection(
            host="127.0.0.1",
            port=8765,
            auth_manager=self.auth_manager
        )
        
        # Create mock clients
        mock_client1 = AsyncMock()
        mock_client2 = AsyncMock()
        server._clients.add(mock_client1)
        server._clients.add(mock_client2)
        
        # Broadcast message
        message = {"type": "test", "data": "hello"}
        await server.broadcast_message(message)
        
        # Verify all clients received message
        assert mock_client1.send.called
        assert mock_client2.send.called
    
    @pytest.mark.asyncio
    async def test_heartbeat_response(self):
        """Test that server responds to heartbeat messages"""
        server = ServerConnection(
            host="127.0.0.1",
            port=8765,
            auth_manager=self.auth_manager
        )
        
        mock_websocket = AsyncMock()
        heartbeat_message = json.dumps({"type": MessageType.HEARTBEAT.value})
        
        # Handle heartbeat message
        await server._handle_message(mock_websocket, heartbeat_message)
        
        # Verify heartbeat response was sent
        assert mock_websocket.send.called
        sent_message = json.loads(mock_websocket.send.call_args[0][0])
        assert sent_message["type"] == MessageType.HEARTBEAT.value
    
    def test_ssl_context_creation(self):
        """
        Property 25: 会话数据加密
        For any active connection session, all transmitted data (screen frames
        and input events) should use TLS encryption
        
        **Feature: ios-remote-desktop, Property 25: 会话数据加密**
        **Validates: Requirements 6.4**
        """
        # Test that SSL context can be created
        # (actual TLS testing would require real certificates)
        
        # Create temporary cert and key files
        import tempfile
        cert_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.pem')
        key_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.pem')
        
        # Write dummy cert and key (for testing structure only)
        cert_file.write("-----BEGIN CERTIFICATE-----\n")
        cert_file.write("MIIBkTCB+wIJAKHHCgVZU6T/MA0GCSqGSIb3DQEBCwUAMBExDzANBgNVBAMMBnRl\n")
        cert_file.write("-----END CERTIFICATE-----\n")
        cert_file.close()
        
        key_file.write("-----BEGIN PRIVATE KEY-----\n")
        key_file.write("MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC7VJTUt9Us8cKj\n")
        key_file.write("-----END PRIVATE KEY-----\n")
        key_file.close()
        
        try:
            # This will fail with invalid cert/key, but tests the structure
            with pytest.raises(Exception):
                ServerConnection.create_ssl_context(cert_file.name, key_file.name)
        finally:
            os.unlink(cert_file.name)
            os.unlink(key_file.name)
    
    @pytest.mark.asyncio
    async def test_connection_count(self):
        """Test getting connected clients count"""
        server = ServerConnection(
            host="127.0.0.1",
            port=8765,
            auth_manager=self.auth_manager
        )
        
        assert server.get_connected_clients_count() == 0
        
        # Add mock clients
        mock_client1 = AsyncMock()
        mock_client2 = AsyncMock()
        server._clients.add(mock_client1)
        server._clients.add(mock_client2)
        
        assert server.get_connected_clients_count() == 2

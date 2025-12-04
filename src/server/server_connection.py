"""WebSocket server connection module for remote desktop"""
import asyncio
import json
import ssl
import logging
import websockets
from typing import Optional, Set
from pathlib import Path
from src.server.auth import AuthManager
from src.common.models import MessageType

logger = logging.getLogger(__name__)


class ServerConnection:
    """Manages WebSocket server and client connections"""
    
    def __init__(self, host: str, port: int, auth_manager: AuthManager,
                 ssl_context: Optional[ssl.SSLContext] = None):
        """
        Initialize server connection
        
        Args:
            host: Server host address
            port: Server port
            auth_manager: Authentication manager instance
            ssl_context: Optional SSL context for TLS encryption
        """
        self.host = host
        self.port = port
        self.auth_manager = auth_manager
        self.ssl_context = ssl_context
        self._clients: Set[websockets.WebSocketServerProtocol] = set()
        self._server: Optional[websockets.WebSocketServer] = None
        self._running = False
        logger.info(f"ServerConnection initialized on {host}:{port}")
        
    async def start(self) -> None:
        """Start the WebSocket server"""
        if self._running:
            logger.warning("Server already running")
            return
            
        self._running = True
        
        try:
            self._server = await websockets.serve(
                self.handle_client,
                self.host,
                self.port,
                ssl=self.ssl_context,
                ping_interval=20,
                ping_timeout=10
            )
            logger.info(f"Server started on {self.host}:{self.port}")
            
        except Exception as e:
            logger.error(f"Error starting server: {e}")
            self._running = False
            raise
            
    async def stop(self) -> None:
        """Stop the WebSocket server"""
        if not self._running:
            return
            
        self._running = False
        
        # Close all client connections
        if self._clients:
            await asyncio.gather(
                *[client.close() for client in self._clients],
                return_exceptions=True
            )
        self._clients.clear()
        
        # Close server
        if self._server:
            self._server.close()
            await self._server.wait_closed()
            
        logger.info("Server stopped")
        
    async def handle_client(self, websocket: websockets.WebSocketServerProtocol) -> None:
        """
        Handle a client connection
        
        Args:
            websocket: WebSocket connection
        """
        client_ip = websocket.remote_address[0] if websocket.remote_address else "unknown"
        logger.info(f"New connection from {client_ip}")
        
        try:
            # Authenticate client
            authenticated = await self._authenticate_client(websocket, client_ip)
            
            if not authenticated:
                logger.warning(f"Authentication failed for {client_ip}")
                await websocket.close(1008, "Authentication failed")
                return
                
            # Add to clients set
            self._clients.add(websocket)
            logger.info(f"Client {client_ip} authenticated and connected")
            
            # Handle messages
            async for message in websocket:
                await self._handle_message(websocket, message)
                
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"Connection closed by {client_ip}")
        except Exception as e:
            logger.error(f"Error handling client {client_ip}: {e}")
        finally:
            # Remove from clients set
            self._clients.discard(websocket)
            logger.info(f"Client {client_ip} disconnected")
            
    async def _authenticate_client(self, websocket: websockets.WebSocketServerProtocol,
                                   client_ip: str) -> bool:
        """
        Authenticate a client connection
        
        Args:
            websocket: WebSocket connection
            client_ip: Client IP address
            
        Returns:
            True if authentication successful, False otherwise
        """
        try:
            # Wait for auth message with timeout
            auth_message = await asyncio.wait_for(websocket.recv(), timeout=10.0)
            
            # Parse auth message
            try:
                data = json.loads(auth_message)
            except json.JSONDecodeError:
                logger.error("Invalid JSON in auth message")
                return False
                
            if data.get("type") != MessageType.AUTH.value:
                logger.error("First message must be auth")
                return False
                
            username = data.get("username")
            password = data.get("password")
            
            if not username or not password:
                logger.error("Missing username or password")
                return False
                
            # Authenticate
            authenticated = self.auth_manager.authenticate(username, password, client_ip)
            
            # Send auth response
            response = {
                "type": MessageType.AUTH_RESPONSE.value,
                "success": authenticated,
                "message": "Authentication successful" if authenticated else "Authentication failed"
            }
            await websocket.send(json.dumps(response))
            
            return authenticated
            
        except asyncio.TimeoutError:
            logger.error("Authentication timeout")
            return False
        except Exception as e:
            logger.error(f"Error during authentication: {e}")
            return False
            
    async def _handle_message(self, websocket: websockets.WebSocketServerProtocol,
                              message: str) -> None:
        """
        Handle a message from client
        
        Args:
            websocket: WebSocket connection
            message: Message data
        """
        try:
            data = json.loads(message)
            message_type = data.get("type")
            
            logger.debug(f"Received message type: {message_type}")
            
            # Message will be processed by the main server loop
            # This is just for receiving and basic validation
            
            if message_type == MessageType.HEARTBEAT.value:
                # Respond to heartbeat
                await websocket.send(json.dumps({"type": MessageType.HEARTBEAT.value}))
                
        except json.JSONDecodeError:
            logger.error("Invalid JSON in message")
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            
    async def send_frame(self, websocket: websockets.WebSocketServerProtocol,
                        frame_data: bytes, width: int, height: int, timestamp: float) -> None:
        """
        Send screen frame to client
        
        Args:
            websocket: WebSocket connection
            frame_data: Encoded frame data
            width: Frame width
            height: Frame height
            timestamp: Frame timestamp
        """
        try:
            import base64
            
            message = {
                "type": MessageType.FRAME.value,
                "timestamp": timestamp,
                "data": base64.b64encode(frame_data).decode('utf-8'),
                "width": width,
                "height": height
            }
            
            await websocket.send(json.dumps(message))
            
        except Exception as e:
            logger.error(f"Error sending frame: {e}")
            raise
            
    async def receive_input(self, websocket: websockets.WebSocketServerProtocol) -> Optional[dict]:
        """
        Receive input event from client
        
        Args:
            websocket: WebSocket connection
            
        Returns:
            Input event data or None if error
        """
        try:
            message = await websocket.recv()
            data = json.loads(message)
            return data
        except Exception as e:
            logger.error(f"Error receiving input: {e}")
            return None
            
    async def broadcast_message(self, message: dict) -> None:
        """
        Broadcast message to all connected clients
        
        Args:
            message: Message to broadcast
        """
        if not self._clients:
            return
            
        message_json = json.dumps(message)
        await asyncio.gather(
            *[client.send(message_json) for client in self._clients],
            return_exceptions=True
        )
        
    def get_connected_clients_count(self) -> int:
        """
        Get number of connected clients
        
        Returns:
            Number of connected clients
        """
        return len(self._clients)
        
    @staticmethod
    def create_ssl_context(cert_file: str, key_file: str) -> ssl.SSLContext:
        """
        Create SSL context for TLS encryption
        
        Args:
            cert_file: Path to certificate file
            key_file: Path to private key file
            
        Returns:
            SSL context
        """
        ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ssl_context.load_cert_chain(cert_file, key_file)
        return ssl_context

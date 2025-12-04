"""Main server application for remote desktop"""
import asyncio
import json
import time
import logging
import argparse
import signal
import sys
import os
from pathlib import Path
from typing import Optional

# Add project root to Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.server.screen_capturer import ScreenCapturer
from src.server.video_encoder import VideoEncoder
from src.server.input_simulator import InputSimulator
from src.server.server_connection import ServerConnection
from src.server.auth import AuthManager
from src.server.adaptive_quality import AdaptiveQualityController
from src.common.models import MessageType, InputEvent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RemoteDesktopServer:
    """Main remote desktop server application"""
    
    def __init__(self, config_file: str = "config.json"):
        """
        Initialize remote desktop server
        
        Args:
            config_file: Path to configuration file
        """
        self.config = self._load_config(config_file)
        self.running = False
        
        # Initialize components
        self.auth_manager = AuthManager(
            users_file="users.json",
            max_attempts=self.config["security"]["max_auth_attempts"],
            block_duration_minutes=self.config["security"]["block_duration_minutes"]
        )
        
        self.screen_capturer = ScreenCapturer(
            fps=self.config["screen"]["fps"]
        )
        
        screen_width, screen_height = self.screen_capturer.get_screen_size()
        self.video_encoder = VideoEncoder(
            width=self.config["screen"]["width"],
            height=self.config["screen"]["height"],
            quality=self.config["screen"]["quality"]
        )
        
        self.input_simulator = InputSimulator()
        
        self.adaptive_quality = AdaptiveQualityController(
            min_fps=self.config["performance"]["min_fps"],
            max_fps=self.config["performance"]["max_fps"],
            min_quality=30,
            max_quality=95
        )
        
        # Create SSL context if TLS is enabled
        ssl_context = None
        if self.config["security"]["use_tls"]:
            try:
                ssl_context = ServerConnection.create_ssl_context(
                    self.config["security"]["cert_file"],
                    self.config["security"]["key_file"]
                )
                logger.info("TLS enabled")
            except Exception as e:
                logger.warning(f"Could not load TLS certificates: {e}. Running without TLS.")
        
        self.server_connection = ServerConnection(
            host=self.config["server"]["host"],
            port=self.config["server"]["port"],
            auth_manager=self.auth_manager,
            ssl_context=ssl_context
        )
        
        logger.info("RemoteDesktopServer initialized")
        
    def _load_config(self, config_file: str) -> dict:
        """
        Load configuration from file
        
        Args:
            config_file: Path to config file
            
        Returns:
            Configuration dictionary
        """
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            logger.info(f"Loaded configuration from {config_file}")
            return config
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            raise
            
    async def start(self) -> None:
        """Start the remote desktop server"""
        if self.running:
            logger.warning("Server already running")
            return
            
        self.running = True
        logger.info("Starting remote desktop server...")
        
        # Start screen capturer
        self.screen_capturer.start()
        
        # Start WebSocket server
        await self.server_connection.start()
        
        # Start main loop
        await self._main_loop()
        
    async def stop(self) -> None:
        """Stop the remote desktop server"""
        if not self.running:
            return
            
        logger.info("Stopping remote desktop server...")
        self.running = False
        
        # Stop components
        self.screen_capturer.stop()
        await self.server_connection.stop()
        
        logger.info("Server stopped")
        
    async def _main_loop(self) -> None:
        """Main server loop"""
        logger.info("Main loop started")
        
        frame_interval = 1.0 / self.config["screen"]["fps"]
        last_quality_check = time.time()
        quality_check_interval = 5.0  # Check quality every 5 seconds
        
        try:
            while self.running:
                loop_start = time.time()
                
                # Get connected clients
                if self.server_connection.get_connected_clients_count() == 0:
                    await asyncio.sleep(0.1)
                    continue
                
                # Capture and encode frame
                frame = self.screen_capturer.get_frame()
                if frame is not None:
                    try:
                        # Encode frame
                        encoded_data = self.video_encoder.encode(frame)
                        
                        # Record frame size for adaptive quality
                        self.adaptive_quality.record_frame_size(len(encoded_data))
                        
                        # Send to all clients
                        timestamp = time.time()
                        for client in list(self.server_connection._clients):
                            try:
                                await self.server_connection.send_frame(
                                    client,
                                    encoded_data,
                                    self.video_encoder.width,
                                    self.video_encoder.height,
                                    timestamp
                                )
                            except Exception as e:
                                logger.error(f"Error sending frame to client: {e}")
                                
                    except Exception as e:
                        logger.error(f"Error encoding frame: {e}")
                
                # Process input events from clients
                await self._process_input_events()
                
                # Adaptive quality adjustment
                if time.time() - last_quality_check > quality_check_interval:
                    if self.config["performance"]["enable_adaptive_quality"]:
                        # Simulate network metrics (in real implementation, measure actual metrics)
                        self.adaptive_quality.update_metrics(50, 5000)
                        
                        new_fps, new_quality = self.adaptive_quality.adjust_quality()
                        
                        if new_fps != self.screen_capturer.fps:
                            self.screen_capturer.set_fps(new_fps)
                            
                        if new_quality != self.video_encoder.quality:
                            self.video_encoder.set_quality(new_quality)
                    
                    last_quality_check = time.time()
                
                # Sleep to maintain frame rate
                elapsed = time.time() - loop_start
                sleep_time = max(0, frame_interval - elapsed)
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                    
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
            raise
            
    async def _process_input_events(self) -> None:
        """Process input events from all clients"""
        for client in list(self.server_connection._clients):
            try:
                # Non-blocking check for messages
                try:
                    message = await asyncio.wait_for(client.recv(), timeout=0.001)
                    data = json.loads(message)
                    await self._handle_input_event(data)
                except asyncio.TimeoutError:
                    pass
                except Exception as e:
                    logger.debug(f"No input event: {e}")
            except Exception as e:
                logger.error(f"Error processing input: {e}")
                
    async def _handle_input_event(self, data: dict) -> None:
        """
        Handle input event from client
        
        Args:
            data: Input event data
        """
        try:
            event_type = data.get("type")
            
            if event_type == MessageType.MOUSE_CLICK.value:
                x = data.get("x", 0)
                y = data.get("y", 0)
                button = data.get("button", "left")
                self.input_simulator.mouse_click(x, y, button)
                
            elif event_type == MessageType.MOUSE_MOVE.value:
                x = data.get("x", 0)
                y = data.get("y", 0)
                self.input_simulator.mouse_move(x, y)
                
            elif event_type == MessageType.KEY_PRESS.value:
                key = data.get("key", "")
                modifiers = data.get("modifiers", [])
                if key:
                    self.input_simulator.key_press(key, modifiers)
                    
            elif event_type == MessageType.SCROLL.value:
                delta = data.get("delta", 0)
                self.input_simulator.scroll(delta)
                
            elif event_type == MessageType.SETTINGS.value:
                # Handle settings update
                quality = data.get("quality")
                fps = data.get("fps")
                
                if quality is not None:
                    self.video_encoder.set_quality(quality)
                    logger.info(f"Quality updated to {quality}")
                    
                if fps is not None:
                    self.screen_capturer.set_fps(fps)
                    logger.info(f"FPS updated to {fps}")
                    
        except Exception as e:
            logger.error(f"Error handling input event: {e}")


def create_default_user(auth_manager: AuthManager) -> None:
    """Create default user if no users exist"""
    if not auth_manager.list_users():
        logger.info("No users found, creating default user")
        username = input("Enter username for default user: ")
        password = input("Enter password for default user: ")
        
        if auth_manager.create_user(username, password):
            logger.info(f"Created default user: {username}")
        else:
            logger.error("Failed to create default user")


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Remote Desktop Server")
    parser.add_argument("--config", default="config.json", help="Configuration file path")
    parser.add_argument("--create-user", action="store_true", help="Create a new user")
    args = parser.parse_args()
    
    # Create server
    server = RemoteDesktopServer(config_file=args.config)
    
    # Create user if requested
    if args.create_user:
        create_default_user(server.auth_manager)
        return
    
    # Ensure at least one user exists
    if not server.auth_manager.list_users():
        logger.warning("No users configured!")
        create_default_user(server.auth_manager)
    
    # Setup signal handlers for graceful shutdown
    def signal_handler(sig, frame):
        logger.info("Shutdown signal received")
        asyncio.create_task(server.stop())
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start server
    try:
        await server.start()
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    finally:
        await server.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server terminated")

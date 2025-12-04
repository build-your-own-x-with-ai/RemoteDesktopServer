"""Authentication and security module for remote desktop server"""
import bcrypt
import json
import time
import logging
from typing import Dict, Optional
from pathlib import Path
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


@dataclass
class User:
    """User account information"""
    username: str
    password_hash: str
    created_at: str
    last_login: Optional[str] = None


class AuthManager:
    """Manages authentication and security"""
    
    def __init__(self, users_file: str = "users.json", 
                 max_attempts: int = 3, 
                 block_duration_minutes: int = 5):
        """
        Initialize authentication manager
        
        Args:
            users_file: Path to users database file
            max_attempts: Maximum failed authentication attempts before blocking
            block_duration_minutes: Duration to block IP after max attempts
        """
        self.users_file = Path(users_file)
        self.max_attempts = max_attempts
        self.block_duration = timedelta(minutes=block_duration_minutes)
        self._users: Dict[str, User] = {}
        self._failed_attempts: Dict[str, list] = {}  # IP -> list of attempt timestamps
        self._blocked_ips: Dict[str, datetime] = {}  # IP -> block expiry time
        
        self._load_users()
        logger.info(f"AuthManager initialized with {len(self._users)} users")
        
    def _load_users(self) -> None:
        """Load users from file"""
        if self.users_file.exists():
            try:
                with open(self.users_file, 'r') as f:
                    data = json.load(f)
                    self._users = {
                        username: User(**user_data)
                        for username, user_data in data.items()
                    }
                logger.info(f"Loaded {len(self._users)} users from {self.users_file}")
            except Exception as e:
                logger.error(f"Error loading users: {e}")
                self._users = {}
        else:
            logger.warning(f"Users file {self.users_file} not found, starting with empty user database")
            
    def _save_users(self) -> None:
        """Save users to file"""
        try:
            with open(self.users_file, 'w') as f:
                data = {
                    username: asdict(user)
                    for username, user in self._users.items()
                }
                json.dump(data, f, indent=2)
            logger.info(f"Saved {len(self._users)} users to {self.users_file}")
        except Exception as e:
            logger.error(f"Error saving users: {e}")
            
    def create_user(self, username: str, password: str) -> bool:
        """
        Create a new user account
        
        Args:
            username: Username
            password: Plain text password
            
        Returns:
            True if user created successfully, False if user already exists
        """
        if username in self._users:
            logger.warning(f"User {username} already exists")
            return False
            
        # Hash password
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        # Create user
        user = User(
            username=username,
            password_hash=password_hash.decode('utf-8'),
            created_at=datetime.now().isoformat()
        )
        
        self._users[username] = user
        self._save_users()
        logger.info(f"Created user: {username}")
        return True
        
    def authenticate(self, username: str, password: str, client_ip: str) -> bool:
        """
        Authenticate user credentials
        
        Args:
            username: Username
            password: Plain text password
            client_ip: Client IP address for rate limiting
            
        Returns:
            True if authentication successful, False otherwise
        """
        # Check if IP is blocked
        if self._is_ip_blocked(client_ip):
            logger.warning(f"Authentication attempt from blocked IP: {client_ip}")
            return False
            
        # Check if user exists
        if username not in self._users:
            self._record_failed_attempt(client_ip)
            logger.warning(f"Authentication failed: user {username} not found")
            return False
            
        user = self._users[username]
        
        # Verify password
        try:
            password_match = bcrypt.checkpw(
                password.encode('utf-8'),
                user.password_hash.encode('utf-8')
            )
        except Exception as e:
            logger.error(f"Error checking password: {e}")
            return False
            
        if password_match:
            # Successful authentication
            self._clear_failed_attempts(client_ip)
            user.last_login = datetime.now().isoformat()
            self._save_users()
            logger.info(f"User {username} authenticated successfully from {client_ip}")
            return True
        else:
            # Failed authentication
            self._record_failed_attempt(client_ip)
            logger.warning(f"Authentication failed for user {username} from {client_ip}")
            return False
            
    def _is_ip_blocked(self, ip: str) -> bool:
        """
        Check if IP address is currently blocked
        
        Args:
            ip: IP address to check
            
        Returns:
            True if IP is blocked, False otherwise
        """
        if ip in self._blocked_ips:
            if datetime.now() < self._blocked_ips[ip]:
                return True
            else:
                # Block expired, remove it
                del self._blocked_ips[ip]
                if ip in self._failed_attempts:
                    del self._failed_attempts[ip]
        return False
        
    def _record_failed_attempt(self, ip: str) -> None:
        """
        Record a failed authentication attempt
        
        Args:
            ip: IP address of failed attempt
        """
        now = datetime.now()
        
        if ip not in self._failed_attempts:
            self._failed_attempts[ip] = []
            
        self._failed_attempts[ip].append(now)
        
        # Remove old attempts (older than block duration)
        cutoff = now - self._block_duration
        self._failed_attempts[ip] = [
            attempt for attempt in self._failed_attempts[ip]
            if attempt > cutoff
        ]
        
        # Check if should block
        if len(self._failed_attempts[ip]) >= self.max_attempts:
            self._blocked_ips[ip] = now + self._block_duration
            logger.warning(f"IP {ip} blocked for {self.block_duration.total_seconds()/60} minutes after {self.max_attempts} failed attempts")
            
    def _clear_failed_attempts(self, ip: str) -> None:
        """
        Clear failed attempts for an IP address
        
        Args:
            ip: IP address to clear
        """
        if ip in self._failed_attempts:
            del self._failed_attempts[ip]
        if ip in self._blocked_ips:
            del self._blocked_ips[ip]
            
    def change_password(self, username: str, old_password: str, new_password: str) -> bool:
        """
        Change user password
        
        Args:
            username: Username
            old_password: Current password
            new_password: New password
            
        Returns:
            True if password changed successfully, False otherwise
        """
        if username not in self._users:
            return False
            
        user = self._users[username]
        
        # Verify old password
        try:
            password_match = bcrypt.checkpw(
                old_password.encode('utf-8'),
                user.password_hash.encode('utf-8')
            )
        except Exception as e:
            logger.error(f"Error checking password: {e}")
            return False
            
        if not password_match:
            return False
            
        # Hash new password
        new_hash = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
        user.password_hash = new_hash.decode('utf-8')
        self._save_users()
        logger.info(f"Password changed for user: {username}")
        return True
        
    def delete_user(self, username: str) -> bool:
        """
        Delete a user account
        
        Args:
            username: Username to delete
            
        Returns:
            True if user deleted, False if user not found
        """
        if username in self._users:
            del self._users[username]
            self._save_users()
            logger.info(f"Deleted user: {username}")
            return True
        return False
        
    def list_users(self) -> list:
        """
        Get list of all usernames
        
        Returns:
            List of usernames
        """
        return list(self._users.keys())
        
    def get_blocked_ips(self) -> Dict[str, str]:
        """
        Get currently blocked IP addresses
        
        Returns:
            Dictionary of IP -> expiry time
        """
        now = datetime.now()
        return {
            ip: expiry.isoformat()
            for ip, expiry in self._blocked_ips.items()
            if expiry > now
        }

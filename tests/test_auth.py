"""
Property-based tests for authentication

**Feature: ios-remote-desktop, Property 21: 连接要求认证**
**Feature: ios-remote-desktop, Property 23: 无效凭据拒绝连接**
**Feature: ios-remote-desktop, Property 24: 暴力破解防护**
**Validates: Requirements 6.1, 6.3, 6.5**
"""
import pytest
import tempfile
import os
from hypothesis import given, strategies as st, settings, assume
from src.server.auth import AuthManager
from pathlib import Path


class TestAuthManagerProperties:
    """Property-based tests for AuthManager"""
    
    def setup_method(self):
        """Create temporary users file for each test"""
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_file.close()
        
    def teardown_method(self):
        """Clean up temporary file"""
        if os.path.exists(self.temp_file.name):
            os.unlink(self.temp_file.name)
    
    @given(
        username=st.text(min_size=3, max_size=20, alphabet=st.characters(min_codepoint=97, max_codepoint=122)),
        password=st.text(min_size=6, max_size=30)
    )
    @settings(max_examples=100, deadline=None)
    def test_connection_requires_authentication(self, username, password):
        """
        Property 21: 连接要求认证
        For any connection attempt, server should require authentication credentials
        
        **Feature: ios-remote-desktop, Property 21: 连接要求认证**
        **Validates: Requirements 6.1**
        """
        auth_manager = AuthManager(users_file=self.temp_file.name)
        
        # Without creating user, authentication should fail (requires valid credentials)
        result = auth_manager.authenticate(username, password, "192.168.1.100")
        assert result is False, "Authentication should fail without valid user account"
        
        # After creating user with correct password, authentication should succeed
        auth_manager.create_user(username, password)
        result = auth_manager.authenticate(username, password, "192.168.1.100")
        assert result is True, "Authentication should succeed with valid credentials"
    
    @given(
        username=st.text(min_size=3, max_size=20, alphabet=st.characters(min_codepoint=97, max_codepoint=122)),
        correct_password=st.text(min_size=6, max_size=30),
        wrong_password=st.text(min_size=6, max_size=30)
    )
    @settings(max_examples=100, deadline=None)
    def test_invalid_credentials_rejected(self, username, correct_password, wrong_password):
        """
        Property 23: 无效凭据拒绝连接
        For any incorrect authentication credentials, server should reject
        connection and log failed attempt
        
        **Feature: ios-remote-desktop, Property 23: 无效凭据拒绝连接**
        **Validates: Requirements 6.3**
        """
        assume(correct_password != wrong_password)
        
        auth_manager = AuthManager(users_file=self.temp_file.name)
        
        # Create user with correct password
        auth_manager.create_user(username, correct_password)
        
        # Try to authenticate with wrong password
        client_ip = "192.168.1.100"
        result = auth_manager.authenticate(username, wrong_password, client_ip)
        
        # Should reject connection
        assert result is False, "Should reject connection with wrong password"
        
        # Should record failed attempt
        assert client_ip in auth_manager._failed_attempts, \
            "Should record failed authentication attempt"
        assert len(auth_manager._failed_attempts[client_ip]) > 0, \
            "Should have at least one failed attempt recorded"
    
    @given(
        username=st.text(min_size=3, max_size=20, alphabet=st.characters(min_codepoint=97, max_codepoint=122)),
        password=st.text(min_size=6, max_size=30)
    )
    @settings(max_examples=50, deadline=None)
    def test_brute_force_protection(self, username, password):
        """
        Property 24: 暴力破解防护
        For any 3 consecutive authentication failures from same IP,
        server should temporarily block that IP for 5 minutes
        
        **Feature: ios-remote-desktop, Property 24: 暴力破解防护**
        **Validates: Requirements 6.5**
        """
        auth_manager = AuthManager(
            users_file=self.temp_file.name,
            max_attempts=3,
            block_duration_minutes=5
        )
        
        # Create user
        auth_manager.create_user(username, password)
        
        client_ip = "192.168.1.100"
        wrong_password = password + "_wrong"
        
        # First 3 failed attempts
        for i in range(3):
            result = auth_manager.authenticate(username, wrong_password, client_ip)
            assert result is False, f"Attempt {i+1} should fail with wrong password"
        
        # IP should now be blocked
        assert auth_manager._is_ip_blocked(client_ip), \
            "IP should be blocked after 3 failed attempts"
        
        # Even with correct password, should be blocked
        result = auth_manager.authenticate(username, password, client_ip)
        assert result is False, "Should reject even correct password when IP is blocked"
        
        # Different IP should still work
        different_ip = "192.168.1.101"
        result = auth_manager.authenticate(username, password, different_ip)
        assert result is True, "Different IP should not be affected by block"
    
    def test_successful_auth_clears_failed_attempts(self):
        """Test that successful authentication clears failed attempts"""
        auth_manager = AuthManager(users_file=self.temp_file.name)
        
        username = "testuser"
        password = "testpass123"
        auth_manager.create_user(username, password)
        
        client_ip = "192.168.1.100"
        
        # Make 2 failed attempts
        auth_manager.authenticate(username, "wrong1", client_ip)
        auth_manager.authenticate(username, "wrong2", client_ip)
        
        assert len(auth_manager._failed_attempts[client_ip]) == 2
        
        # Successful authentication should clear failed attempts
        result = auth_manager.authenticate(username, password, client_ip)
        assert result is True
        assert client_ip not in auth_manager._failed_attempts
    
    def test_user_creation_and_deletion(self):
        """Test user creation and deletion"""
        auth_manager = AuthManager(users_file=self.temp_file.name)
        
        username = "testuser"
        password = "testpass123"
        
        # Create user
        result = auth_manager.create_user(username, password)
        assert result is True
        assert username in auth_manager.list_users()
        
        # Cannot create duplicate user
        result = auth_manager.create_user(username, password)
        assert result is False
        
        # Delete user
        result = auth_manager.delete_user(username)
        assert result is True
        assert username not in auth_manager.list_users()
        
        # Cannot delete non-existent user
        result = auth_manager.delete_user(username)
        assert result is False
    
    def test_password_change(self):
        """Test password change functionality"""
        auth_manager = AuthManager(users_file=self.temp_file.name)
        
        username = "testuser"
        old_password = "oldpass123"
        new_password = "newpass456"
        
        # Create user
        auth_manager.create_user(username, old_password)
        
        # Change password
        result = auth_manager.change_password(username, old_password, new_password)
        assert result is True
        
        # Old password should not work
        result = auth_manager.authenticate(username, old_password, "192.168.1.100")
        assert result is False
        
        # New password should work
        result = auth_manager.authenticate(username, new_password, "192.168.1.100")
        assert result is True
        
        # Cannot change with wrong old password
        result = auth_manager.change_password(username, "wrongold", "anotherpass")
        assert result is False
    
    def test_persistence(self):
        """Test that users are persisted to file"""
        username = "testuser"
        password = "testpass123"
        
        # Create user with first auth manager
        auth_manager1 = AuthManager(users_file=self.temp_file.name)
        auth_manager1.create_user(username, password)
        
        # Create new auth manager with same file
        auth_manager2 = AuthManager(users_file=self.temp_file.name)
        
        # User should exist in new instance
        assert username in auth_manager2.list_users()
        
        # Should be able to authenticate
        result = auth_manager2.authenticate(username, password, "192.168.1.100")
        assert result is True
    
    def test_nonexistent_user(self):
        """Test authentication with non-existent user"""
        auth_manager = AuthManager(users_file=self.temp_file.name)
        
        result = auth_manager.authenticate("nonexistent", "password", "192.168.1.100")
        assert result is False
    
    def test_get_blocked_ips(self):
        """Test getting list of blocked IPs"""
        auth_manager = AuthManager(
            users_file=self.temp_file.name,
            max_attempts=3,
            block_duration_minutes=5
        )
        
        username = "testuser"
        password = "testpass123"
        auth_manager.create_user(username, password)
        
        client_ip = "192.168.1.100"
        
        # Make 3 failed attempts to block IP
        for _ in range(3):
            auth_manager.authenticate(username, "wrong", client_ip)
        
        # Check blocked IPs
        blocked = auth_manager.get_blocked_ips()
        assert client_ip in blocked
        assert isinstance(blocked[client_ip], str)  # ISO format timestamp

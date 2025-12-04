#!/usr/bin/env python3
"""Utility script to create users"""
import sys
import os

# Add project root to Python path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from src.server.auth import AuthManager


def main():
    """Create a new user"""
    auth_manager = AuthManager(users_file="users.json")
    
    print("Create New User")
    print("-" * 40)
    
    username = input("Username: ").strip()
    if not username:
        print("Error: Username cannot be empty")
        return 1
    
    password = input("Password: ").strip()
    if not password:
        print("Error: Password cannot be empty")
        return 1
    
    confirm_password = input("Confirm Password: ").strip()
    if password != confirm_password:
        print("Error: Passwords do not match")
        return 1
    
    if auth_manager.create_user(username, password):
        print(f"\nUser '{username}' created successfully!")
        print(f"\nTotal users: {len(auth_manager.list_users())}")
        print("Users:", ", ".join(auth_manager.list_users()))
        return 0
    else:
        print(f"\nError: User '{username}' already exists")
        return 1


if __name__ == "__main__":
    sys.exit(main())

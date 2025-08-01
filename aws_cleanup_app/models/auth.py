"""
Authentication models and utilities
"""
import hashlib
import secrets
import json
import os
import datetime
from typing import Optional, Dict, Any
from flask_login import UserMixin
from pathlib import Path

class User(UserMixin):
    """User class for Flask-Login"""
    
    def __init__(self, user_id: str, username: str, password_hash: str, is_admin: bool = False):
        self.id = user_id
        self.username = username
        self.password_hash = password_hash
        self.is_admin = is_admin
        # UserMixin provides is_active, is_authenticated, is_anonymous automatically
    
    def check_password(self, password: str) -> bool:
        """Check if provided password matches the stored hash"""
        return self.password_hash == self._hash_password(password)
    
    @staticmethod
    def _hash_password(password: str) -> str:
        """Hash a password using SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert user to dictionary for storage"""
        return {
            'id': self.id,
            'username': self.username,
            'password_hash': self.password_hash,
            'is_admin': self.is_admin
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        """Create user from dictionary"""
        return cls(
            user_id=data['id'],
            username=data['username'],
            password_hash=data['password_hash'],
            is_admin=data.get('is_admin', False)
        )

class AuthManager:
    """Manages user authentication and storage"""
    
    def __init__(self, users_file: str = 'users.json'):
        self.users_file = Path(users_file)
        self.users: Dict[str, User] = {}
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self._load_users()
    
    def _load_users(self):
        """Load users from JSON file"""
        if self.users_file.exists():
            try:
                with open(self.users_file, 'r') as f:
                    users_data = json.load(f)
                    
                    # Handle both list and dict formats
                    if isinstance(users_data, list):
                        # Convert list format to dict format
                        for user_data in users_data:
                            user = User.from_dict(user_data)
                            self.users[user.id] = user
                    else:
                        # Dict format
                        for user_id, user_data in users_data.items():
                            self.users[user_id] = User.from_dict(user_data)
            except (json.JSONDecodeError, KeyError) as e:
                print(f"Error loading users: {e}")
                self.users = {}
        else:
            # Create default admin user
            self._create_default_admin()
    
    def _save_users(self):
        """Save users to JSON file"""
        users_data = {user_id: user.to_dict() for user_id, user in self.users.items()}
        with open(self.users_file, 'w') as f:
            json.dump(users_data, f, indent=2)
    
    def _create_default_admin(self):
        """Create default admin user"""
        admin_user = User(
            user_id='admin',
            username='admin',
            password_hash=User._hash_password('admin123'),
            is_admin=True
        )
        self.users['admin'] = admin_user
        self._save_users()
    
    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """Authenticate user with username and password"""
        for user in self.users.values():
            if user.username == username and user.check_password(password):
                return user
        return None
    
    def get_user(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        return self.users.get(user_id)
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        for user in self.users.values():
            if user.username == username:
                return user
        return None
    
    def list_users(self) -> Dict[str, User]:
        """List all users"""
        return self.users.copy()
    
    def add_user(self, username: str, password: str, is_admin: bool = False) -> bool:
        """Add a new user"""
        # Check if username already exists
        if self.get_user_by_username(username):
            return False
        
        # Generate new user ID
        user_id = secrets.token_hex(8)
        while user_id in self.users:
            user_id = secrets.token_hex(8)
        
        # Create new user
        new_user = User(
            user_id=user_id,
            username=username,
            password_hash=User._hash_password(password),
            is_admin=is_admin
        )
        
        self.users[user_id] = new_user
        self._save_users()
        return True
    
    def update_user_password(self, username: str, new_password: str) -> bool:
        """Update user password"""
        user = self.get_user_by_username(username)
        if user:
            user.password_hash = User._hash_password(new_password)
            self._save_users()
            return True
        return False
    
    def delete_user(self, username: str) -> bool:
        """Delete a user"""
        user = self.get_user_by_username(username)
        if user:
            # Don't allow deleting the last admin
            if user.is_admin:
                admin_count = sum(1 for u in self.users.values() if u.is_admin)
                if admin_count <= 1:
                    return False
            
            del self.users[user.id]
            self._save_users()
            return True
        return False
    
    def create_session(self, user_id: str, ip_address: str = None, user_agent: str = None) -> str:
        """Create a new session for user"""
        session_id = secrets.token_hex(32)
        self.sessions[session_id] = {
            'user_id': user_id,
            'created_at': datetime.datetime.now().isoformat(),
            'ip_address': ip_address,
            'user_agent': user_agent,
            'last_activity': datetime.datetime.now().isoformat()
        }
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session by ID"""
        if session_id in self.sessions:
            # Update last activity
            self.sessions[session_id]['last_activity'] = datetime.datetime.now().isoformat()
            return self.sessions[session_id]
        return None
    
    def delete_session(self, session_id: str):
        """Delete a session"""
        if session_id in self.sessions:
            del self.sessions[session_id]
    
    def cleanup_expired_sessions(self, max_age_hours: int = 24):
        """Remove expired sessions"""
        cutoff_time = datetime.datetime.now() - datetime.timedelta(hours=max_age_hours)
        expired_sessions = []
        
        for session_id, session_data in self.sessions.items():
            last_activity = datetime.datetime.fromisoformat(session_data['last_activity'])
            if last_activity < cutoff_time:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self.sessions[session_id]

# Global auth manager instance
auth_manager = AuthManager()

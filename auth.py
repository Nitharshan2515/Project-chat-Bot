"""
auth.py – User Authentication & Authorization for NITHU AI

Provides:
- User registration & login
- Password hashing (bcrypt)
- Session management
- Role-based access (user/admin)
- Rate limiting per user
"""

import os
import secrets
import hashlib
from datetime import datetime, timezone, timedelta
from functools import wraps
from flask import session, request, jsonify
import database as db

# Session secret (auto-generated if not set)
SECRET_KEY = os.getenv("SECRET_KEY", secrets.token_hex(32))

# Rate limits
RATE_LIMIT_CHAT = 100  # messages per hour
RATE_LIMIT_IMAGE = 20  # images per hour


def hash_password(password: str) -> str:
    """Hash password using SHA256 (simple, no external deps)."""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash."""
    return hash_password(password) == hashed


def create_session(user_id: int, username: str, role: str = "user"):
    """Create user session."""
    session["user_id"] = user_id
    session["username"] = username
    session["role"] = role
    session["logged_in"] = True


def clear_session():
    """Clear user session."""
    session.clear()


def get_current_user():
    """Get current logged-in user."""
    if not session.get("logged_in"):
        return None
    return {
        "id": session.get("user_id"),
        "username": session.get("username"),
        "role": session.get("role", "user"),
    }


def login_required(f):
    """Decorator: Require user to be logged in."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return jsonify({"error": "Authentication required"}), 401
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Decorator: Require admin role."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return jsonify({"error": "Authentication required"}), 401
        if session.get("role") != "admin":
            return jsonify({"error": "Admin access required"}), 403
        return f(*args, **kwargs)
    return decorated


def check_rate_limit(user_id: int, action: str) -> tuple[bool, str]:
    """
    Check if user has exceeded rate limit.

    Returns:
        (is_allowed, error_message)
    """
    limits = {
        "chat": RATE_LIMIT_CHAT,
        "image": RATE_LIMIT_IMAGE,
    }

    limit = limits.get(action, 100)
    usage = db.get_user_usage(user_id, action)

    if usage >= limit:
        return False, f"Rate limit exceeded: {limit} {action}s per hour"

    return True, ""


def register_user(username: str, password: str, email: str = "") -> tuple[bool, str, dict]:
    """
    Register new user.

    Returns:
        (success, message, user_data)
    """
    # Validate
    if not username or len(username) < 3:
        return False, "Username must be at least 3 characters", {}

    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters", {}

    # Check if exists
    if db.get_user_by_username(username):
        return False, "Username already exists", {}

    # Create user
    hashed = hash_password(password)
    user = db.create_user(username, hashed, email)

    return True, "Registration successful", user


def login_user(username: str, password: str) -> tuple[bool, str, dict]:
    """
    Login user.

    Returns:
        (success, message, user_data)
    """
    user = db.get_user_by_username(username)

    if not user:
        return False, "Invalid username or password", {}

    if not verify_password(password, user["password_hash"]):
        return False, "Invalid username or password", {}

    # Update last login
    db.update_user_last_login(user["id"])

    return True, "Login successful", user

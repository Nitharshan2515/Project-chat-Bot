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
from functools import wraps
from datetime import datetime, timedelta, timezone
from flask import session, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import database as db

# ── Configuration ─────────────────────────────────────────────────────────────
SECRET_KEY = os.getenv("SECRET_KEY", secrets.token_hex(32))

# Rate limiting (requests per hour)
RATE_LIMITS = {
    "chat": 100,      # 100 chat messages per hour
    "image": 20,      # 20 image generations per hour
}


# ── Password Hashing ──────────────────────────────────────────────────────────
def hash_password(password: str) -> str:
    """Hash password using Werkzeug PBKDF2."""
    return generate_password_hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """Verify password against Werkzeug hash or legacy SHA-256 hex digest."""
    if not hashed:
        return False
    if len(hashed) == 64 and all(c in "0123456789abcdef" for c in hashed.lower()):
        return hashlib.sha256(password.encode()).hexdigest() == hashed
    return check_password_hash(hashed, password)


# ── User Management ───────────────────────────────────────────────────────────
def register_user(username: str, password: str, email: str = None):
    """
    Register new user.
    Returns: (success: bool, message: str, user_data: dict or None)
    """
    # Validation
    if not username or len(username) < 3:
        return False, "Username must be at least 3 characters", None
    
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters", None
    
    # Check if username exists
    existing = db.get_user_by_username(username)
    if existing:
        return False, "Username already exists", None
    
    # Create user
    password_hash = hash_password(password)
    created = db.create_user(username, password_hash, email or "", role="user")

    if not created or not created.get("id"):
        return False, "Failed to create user", None

    user_data = {
        "id": created["id"],
        "username": username,
        "email": email,
        "role": "user"
    }
    
    return True, "Registration successful", user_data


def login_user(username: str, password: str):
    """
    Login user.
    Returns: (success: bool, message: str, user_data: dict or None)
    """
    # Get user from database
    user = db.get_user_by_username(username)
    
    if not user:
        return False, "Invalid username or password", None
    
    # Verify password
    if not verify_password(password, user["password_hash"]):
        return False, "Invalid username or password", None
    
    user_data = {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "role": user["role"]
    }
    
    return True, "Login successful", user_data


# ── Session Management ────────────────────────────────────────────────────────
def create_session(user_id: int, username: str, role: str):
    """Create user session."""
    session["user_id"] = user_id
    session["username"] = username
    session["role"] = role
    session.permanent = True  # Keep session across browser restarts


def clear_session():
    """Clear user session."""
    session.clear()


def get_current_user():
    """
    Get current logged-in user from session.
    Returns: dict with user info or None if not logged in
    """
    if "user_id" not in session:
        return None
    
    return {
        "id": session["user_id"],
        "username": session["username"],
        "role": session.get("role", "user")
    }


# ── Decorators ────────────────────────────────────────────────────────────────
def login_required(f):
    """
    Decorator: Require user to be logged in.
    Returns 401 if not authenticated.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """
    Decorator: Require user to be admin.
    Returns 403 if not admin.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401
        if user["role"] != "admin":
            return jsonify({"error": "Admin access required"}), 403
        return f(*args, **kwargs)
    return decorated_function


# ── Rate Limiting ─────────────────────────────────────────────────────────────
def check_rate_limit(user_id: int, action_type: str) -> tuple[bool, str]:
    """
    Check if user has exceeded rate limit for action.
    
    Args:
        user_id: User ID
        action_type: "chat" or "image"
    
    Returns:
        (allowed: bool, error_message: str)
    """
    limit = RATE_LIMITS.get(action_type, 100)
    
    # Count actions in last hour (UTC to match database timestamps)
    one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    count = db.count_user_actions(user_id, action_type, one_hour_ago)
    
    if count >= limit:
        return False, f"Rate limit exceeded. Max {limit} {action_type} requests per hour."
    
    return True, ""


# ── Helper Functions ──────────────────────────────────────────────────────────
def is_admin(user_id: int = None) -> bool:
    """Check if user is admin."""
    if user_id:
        user = db.get_user_by_id(user_id)
        return user and user["role"] == "admin"
    
    # Check current session
    user = get_current_user()
    return user and user["role"] == "admin"


def get_user_stats(user_id: int) -> dict:
    """Get user statistics."""
    return {
        "total_chats": db.count_user_actions(user_id, "chat"),
        "total_images": db.count_user_actions(user_id, "image"),
        "total_conversations": len(db.get_user_conversations(user_id)),
    }

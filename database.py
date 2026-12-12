"""
database.py – SQLite persistence layer for NITHU AI.

Tables:
  conversations  – one row per chat session.
  messages       – one row per message, linked to a conversation.
"""

import sqlite3
import os
from datetime import datetime, timezone, timedelta

# ── Path ────────────────────────────────────────────────────────────────────
DB_DIR  = os.path.join(os.path.dirname(__file__), "instance")
DB_PATH = os.path.join(DB_DIR, "nithu.db")


# ── Bootstrap ────────────────────────────────────────────────────────────────
def get_connection() -> sqlite3.Connection:
    """Return a connection with foreign keys enforced and row_factory set."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Create tables if they do not exist yet."""
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                username        TEXT    NOT NULL UNIQUE,
                password_hash   TEXT    NOT NULL,
                email           TEXT,
                role            TEXT    NOT NULL DEFAULT 'user',
                created_at      TEXT    NOT NULL,
                last_login_at   TEXT
            );

            CREATE TABLE IF NOT EXISTS conversations (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL,
                title      TEXT    NOT NULL DEFAULT 'New Chat',
                type       TEXT    NOT NULL DEFAULT 'chat',
                created_at TEXT    NOT NULL,
                updated_at TEXT    NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS messages (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL
                    REFERENCES conversations(id) ON DELETE CASCADE,
                role            TEXT NOT NULL CHECK(role IN ('user','assistant','system')),
                content         TEXT NOT NULL,
                created_at      TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS usage_logs (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL,
                action     TEXT NOT NULL,
                timestamp  TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # Add columns to existing tables if they don't exist
        try:
            conn.execute("ALTER TABLE conversations ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
        except sqlite3.OperationalError:
            pass

        try:
            conn.execute("ALTER TABLE conversations ADD COLUMN type TEXT NOT NULL DEFAULT 'chat'")
        except sqlite3.OperationalError:
            pass


# ── Helpers ──────────────────────────────────────────────────────────────────
def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _row_to_dict(row: sqlite3.Row) -> dict:
    return dict(row) if row else {}


# ── Conversations ─────────────────────────────────────────────────────────────
def create_conversation(title: str = "New Chat", conv_type: str = "chat", user_id: int = 1) -> dict:
    now = _now()
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO conversations (user_id, title, type, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, title[:120], conv_type, now, now),
        )
        return {"id": cur.lastrowid, "user_id": user_id, "title": title, "type": conv_type, "created_at": now, "updated_at": now}


def list_conversations() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM conversations ORDER BY updated_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_conversation(conv_id: int) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM conversations WHERE id = ?", (conv_id,)
        ).fetchone()
    return _row_to_dict(row) if row else None


def rename_conversation(conv_id: int, new_title: str) -> bool:
    new_title = new_title.strip()[:120] or "New Chat"
    with get_connection() as conn:
        cur = conn.execute(
            "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
            (new_title, _now(), conv_id),
        )
    return cur.rowcount > 0


def delete_conversation(conv_id: int) -> bool:
    with get_connection() as conn:
        cur = conn.execute(
            "DELETE FROM conversations WHERE id = ?", (conv_id,)
        )
    return cur.rowcount > 0


def delete_all_conversations() -> int:
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM conversations")
    return cur.rowcount


# ── Messages ──────────────────────────────────────────────────────────────────
def save_message(conv_id: int, role: str, content: str) -> dict:
    now = _now()
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (conv_id, role, content, now),
        )
        # bump conversation updated_at
        conn.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conv_id),
        )
    return {"id": cur.lastrowid, "conversation_id": conv_id,
            "role": role, "content": content, "created_at": now}


def get_messages(conv_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC, id ASC",
            (conv_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def delete_last_assistant_message(conv_id: int) -> bool:
    """Delete the most recent message in a conversation if it is an assistant reply."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, role FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT 1",
            (conv_id,),
        ).fetchone()
        if row and row["role"] == "assistant":
            conn.execute("DELETE FROM messages WHERE id = ?", (row["id"],))
            return True
    return False


def get_default_user_id() -> int:
    """Return the primary user id (falling back to the first user in the table)."""
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM users ORDER BY id ASC LIMIT 1").fetchone()
        if row:
            return int(row["id"])
    return 1


def touch_conversation(conv_id: int) -> None:
    """Update the conversation's updated_at without changing anything else."""
    with get_connection() as conn:
        conn.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (_now(), conv_id),
        )



# ── Users ─────────────────────────────────────────────────────────────────────
def create_user(username: str, password_hash: str, email: str = "", role: str = "user") -> dict:
    """Create a new user."""
    now = _now()
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, email, role, created_at) VALUES (?, ?, ?, ?, ?)",
            (username, password_hash, email, role, now),
        )
        return {
            "id": cur.lastrowid,
            "username": username,
            "email": email,
            "role": role,
            "created_at": now,
        }


def get_user_by_username(username: str) -> dict | None:
    """Get user by username."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
    return _row_to_dict(row) if row else None


def get_user_by_id(user_id: int) -> dict | None:
    """Get user by ID."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    return _row_to_dict(row) if row else None


def update_user_last_login(user_id: int) -> None:
    """Update user's last login timestamp."""
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET last_login_at = ? WHERE id = ?",
            (_now(), user_id),
        )


def list_all_users() -> list[dict]:
    """List all users (admin only)."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, username, email, role, created_at, last_login_at FROM users ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


# ── Usage Tracking ─────────────────────────────────────────────────────────────
def log_usage(user_id: int, action: str) -> None:
    """Log user action for rate limiting."""
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO usage_logs (user_id, action, timestamp) VALUES (?, ?, ?)",
            (user_id, action, _now()),
        )


def get_user_usage(user_id: int, action: str, hours: int = 1) -> int:
    """Get user usage count in last N hours."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    cutoff_str = cutoff.strftime("%Y-%m-%dT%H:%M:%SZ")

    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM usage_logs WHERE user_id = ? AND action = ? AND timestamp >= ?",
            (user_id, action, cutoff_str),
        ).fetchone()

    return row[0] if row else 0


def count_user_actions(user_id: int, action: str, since: datetime = None) -> int:
    """
    Count user actions since a specific datetime.
    If since is None, count all actions.
    """
    if since:
        cutoff_str = since.strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM usage_logs WHERE user_id = ? AND action = ? AND timestamp >= ?",
                (user_id, action, cutoff_str),
            ).fetchone()
    else:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM usage_logs WHERE user_id = ? AND action = ?",
                (user_id, action),
            ).fetchone()

    return row[0] if row else 0


def get_user_conversations(user_id: int) -> list[dict]:
    """Get all conversations for a specific user."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM conversations WHERE user_id = ? ORDER BY updated_at DESC",
            (user_id,)
        ).fetchall()
    return [dict(r) for r in rows]


# ── Admin Stats ────────────────────────────────────────────────────────────────
def get_admin_stats() -> dict:
    """Get statistics for admin dashboard."""
    with get_connection() as conn:
        total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total_convs = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        total_msgs = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]

        # Active users (logged in last 24h)
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        cutoff_str = cutoff.strftime("%Y-%m-%dT%H:%M:%SZ")
        active_users = conn.execute(
            "SELECT COUNT(*) FROM users WHERE last_login_at >= ?", (cutoff_str,)
        ).fetchone()[0]

        # Usage today
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        chat_today = conn.execute(
            "SELECT COUNT(*) FROM usage_logs WHERE action = 'chat' AND timestamp LIKE ?",
            (f"{today}%",)
        ).fetchone()[0]

        image_today = conn.execute(
            "SELECT COUNT(*) FROM usage_logs WHERE action = 'image' AND timestamp LIKE ?",
            (f"{today}%",)
        ).fetchone()[0]

    return {
        "total_users": total_users,
        "active_users_24h": active_users,
        "total_conversations": total_convs,
        "total_messages": total_msgs,
        "chat_requests_today": chat_today,
        "image_generations_today": image_today,
    }

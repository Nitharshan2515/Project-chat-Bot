"""
database.py – SQLite persistence layer for NITHU AI.

Tables:
  conversations  – one row per chat session.
  messages       – one row per message, linked to a conversation.
"""

import sqlite3
import os
from datetime import datetime, timezone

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
            CREATE TABLE IF NOT EXISTS conversations (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                title      TEXT    NOT NULL DEFAULT 'New Chat',
                created_at TEXT    NOT NULL,
                updated_at TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL
                    REFERENCES conversations(id) ON DELETE CASCADE,
                role            TEXT NOT NULL CHECK(role IN ('user','assistant','system')),
                content         TEXT NOT NULL,
                created_at      TEXT NOT NULL
            );
        """)


# ── Helpers ──────────────────────────────────────────────────────────────────
def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _row_to_dict(row: sqlite3.Row) -> dict:
    return dict(row) if row else {}


# ── Conversations ─────────────────────────────────────────────────────────────
def create_conversation(title: str = "New Chat") -> dict:
    now = _now()
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO conversations (title, created_at, updated_at) VALUES (?, ?, ?)",
            (title[:120], now, now),
        )
        return {"id": cur.lastrowid, "title": title, "created_at": now, "updated_at": now}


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
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conv_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def touch_conversation(conv_id: int) -> None:
    """Update the conversation's updated_at without changing anything else."""
    with get_connection() as conn:
        conn.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (_now(), conv_id),
        )

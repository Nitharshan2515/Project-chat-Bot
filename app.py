"""
app.py – NITHU AI Flask backend.

Routes:
  GET  /                           → chat interface
  GET  /health                     → health check
  GET  /api/conversations          → list all conversations
  POST /api/conversations          → create conversation
  GET  /api/conversations/<id>     → get messages for a conversation
  PATCH /api/conversations/<id>    → rename conversation
  DELETE /api/conversations/<id>   → delete one conversation
  DELETE /api/conversations        → delete ALL conversations
  POST /api/chat                   → send message, get AI reply
"""

import os
import logging
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

import database as db
import ai_service

# ── Setup ─────────────────────────────────────────────────────────────────────
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger(__name__)

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

# Initialise SQLite tables on startup
db.init_db()
log.info("Database initialised at %s", db.DB_PATH)


# ── Helpers ───────────────────────────────────────────────────────────────────
def _error(message: str, status: int = 400):
    return jsonify({"error": message}), status


def _ok(payload: dict, status: int = 200):
    return jsonify(payload), status


MAX_MESSAGE_LEN = 8000   # characters per message


# ── Frontend ──────────────────────────────────────────────────────────────────
@app.route("/")
def home():
    return render_template("index.html")


# ── Health ────────────────────────────────────────────────────────────────────
@app.route("/health")
def health():
    api_key_set = bool(
        os.getenv("OPENAI_API_KEY", "").strip()
        and os.getenv("OPENAI_API_KEY") not in ("your_api_key_here", "sk-...")
    )
    return _ok({
        "status": "ok",
        "api_key_configured": api_key_set,
        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "db": db.DB_PATH,
    })


# ── Conversations ─────────────────────────────────────────────────────────────
@app.route("/api/conversations", methods=["GET"])
def list_conversations():
    return _ok({"conversations": db.list_conversations()})


@app.route("/api/conversations", methods=["POST"])
def create_conversation():
    data  = request.get_json(silent=True) or {}
    title = str(data.get("title", "New Chat"))[:120].strip() or "New Chat"
    conv  = db.create_conversation(title)
    return _ok({"conversation": conv}, 201)


@app.route("/api/conversations/<int:conv_id>", methods=["GET"])
def get_conversation(conv_id: int):
    conv = db.get_conversation(conv_id)
    if not conv:
        return _error("Conversation not found.", 404)
    messages = db.get_messages(conv_id)
    return _ok({"conversation": conv, "messages": messages})


@app.route("/api/conversations/<int:conv_id>", methods=["PATCH"])
def rename_conversation(conv_id: int):
    data  = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title:
        return _error("Title cannot be empty.")
    if not db.rename_conversation(conv_id, title):
        return _error("Conversation not found.", 404)
    return _ok({"ok": True, "title": title})


@app.route("/api/conversations/<int:conv_id>", methods=["DELETE"])
def delete_conversation(conv_id: int):
    if not db.delete_conversation(conv_id):
        return _error("Conversation not found.", 404)
    return _ok({"ok": True})


@app.route("/api/conversations", methods=["DELETE"])
def delete_all_conversations():
    deleted = db.delete_all_conversations()
    return _ok({"ok": True, "deleted": deleted})


# ── Chat ──────────────────────────────────────────────────────────────────────
@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}

    # ── Validate input ────────────────────────────────────────────────────────
    conv_id = data.get("conversation_id")
    user_text = str(data.get("message", "")).strip()

    if not user_text:
        return _error("Message cannot be empty.")
    if len(user_text) > MAX_MESSAGE_LEN:
        return _error(f"Message is too long (max {MAX_MESSAGE_LEN} characters).")

    # ── Resolve / create conversation ─────────────────────────────────────────
    if conv_id:
        conv = db.get_conversation(int(conv_id))
        if not conv:
            return _error("Conversation not found.", 404)
    else:
        # Auto-create a conversation titled after the first message
        title = (user_text[:60] + "…") if len(user_text) > 60 else user_text
        conv  = db.create_conversation(title)
        conv_id = conv["id"]

    # ── Load history from DB ──────────────────────────────────────────────────
    history = db.get_messages(conv_id)

    # Build the messages list for OpenAI (last 20 turns to stay within limits)
    openai_messages = [
        {"role": m["role"], "content": m["content"]}
        for m in history
        if m["role"] in ("user", "assistant")
    ][-20:]

    # Append the new user message
    openai_messages.append({"role": "user", "content": user_text})

    # ── Call AI ───────────────────────────────────────────────────────────────
    try:
        reply = ai_service.get_ai_reply(openai_messages)
    except ValueError as exc:
        # User-friendly error — safe to show on the frontend
        return _error(str(exc), 503)
    except Exception:
        log.exception("Unexpected error during AI call")
        return _error("Something went wrong. Please try again.", 500)

    # ── Persist messages ──────────────────────────────────────────────────────
    db.save_message(conv_id, "user",      user_text)
    db.save_message(conv_id, "assistant", reply)

    # Auto-title: if this is the very first exchange, use the user message
    conv_data = db.get_conversation(conv_id)
    if conv_data and conv_data["title"] == "New Chat":
        title = (user_text[:60] + "…") if len(user_text) > 60 else user_text
        db.rename_conversation(conv_id, title)

    return _ok({
        "reply":           reply,
        "conversation_id": conv_id,
    })


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Get port from environment variable (for cloud hosting)
    port = int(os.getenv("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)

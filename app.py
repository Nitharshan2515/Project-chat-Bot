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
from flask import Flask, render_template, request, jsonify, session
from dotenv import load_dotenv

import database as db
import ai_service
import free_image_service  # FREE open-source image generation
import auth  # User authentication

# ── Setup ─────────────────────────────────────────────────────────────────────
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger(__name__)

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False
app.config["SECRET_KEY"] = auth.SECRET_KEY  # Session management

# Initialise SQLite tables on startup
db.init_db()
log.info("Database initialised at %s", db.DB_PATH)

# Create default admin user if doesn't exist
if not db.get_user_by_username("admin"):
    admin_hash = auth.hash_password("admin123")  # Change this!
    db.create_user("admin", admin_hash, "admin@nithu.ai", "admin")
    log.info("Default admin user created: admin/admin123")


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
    status = ai_service.get_provider_status()
    return _ok({
        "status": "ok",
        "provider": status["provider"],
        "api_key_configured": status["api_key_configured"],
        "model": status["model"],
        "db": db.DB_PATH,
    })


# ── Authentication ────────────────────────────────────────────────────────────
@app.route("/api/auth/register", methods=["POST"])
def register():
    """User registration."""
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", "")).strip()
    email = str(data.get("email", "")).strip()

    success, message, user_data = auth.register_user(username, password, email)

    if not success:
        return _error(message, 400)

    # Auto-login after registration
    auth.create_session(user_data["id"], user_data["username"], user_data["role"])

    return _ok({
        "message": message,
        "user": {
            "id": user_data["id"],
            "username": user_data["username"],
            "role": user_data["role"],
        }
    })


@app.route("/api/auth/login", methods=["POST"])
def login():
    """User login."""
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", "")).strip()

    success, message, user_data = auth.login_user(username, password)

    if not success:
        return _error(message, 401)

    # Create session
    auth.create_session(user_data["id"], user_data["username"], user_data["role"])

    return _ok({
        "message": message,
        "user": {
            "id": user_data["id"],
            "username": user_data["username"],
            "role": user_data["role"],
        }
    })


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    """User logout."""
    auth.clear_session()
    return _ok({"message": "Logged out successfully"})


@app.route("/api/auth/me", methods=["GET"])
def get_current_user_info():
    """Get current user info."""
    user = auth.get_current_user()
    if not user:
        return _error("Not authenticated", 401)
    return _ok({"user": user})


# ── Admin Dashboard ───────────────────────────────────────────────────────────
@app.route("/api/admin/stats", methods=["GET"])
@auth.admin_required
def admin_stats():
    """Get admin statistics."""
    stats = db.get_admin_stats()
    return _ok(stats)


@app.route("/api/admin/users", methods=["GET"])
@auth.admin_required
def admin_list_users():
    """List all users."""
    users = db.list_all_users()
    return _ok({"users": users})


# ── Conversations ─────────────────────────────────────────────────────────────
@app.route("/api/conversations", methods=["GET"])
def list_conversations():
    """List conversations for current user."""
    user_id = db.get_default_user_id()
    convs = db.get_user_conversations(user_id)
    return _ok({"conversations": convs})


@app.route("/api/conversations", methods=["POST"])
def create_conversation():
    """Create conversation for current user."""
    user_id = db.get_default_user_id()
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "New Chat"))[:120].strip() or "New Chat"
    conv_type = str(data.get("type", "chat"))

    conv = db.create_conversation(title, conv_type, user_id)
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
    user_id = db.get_default_user_id()
    data = request.get_json(silent=True) or {}

    # ── Validate input ────────────────────────────────────────────────────────
    raw_conv_id = data.get("conversation_id")
    conv_id = None
    if raw_conv_id is not None and raw_conv_id != "":
        try:
            conv_id = int(raw_conv_id)
        except (TypeError, ValueError):
            return _error("Invalid conversation_id.")

    user_text = str(data.get("message", "")).strip()
    regenerate = bool(data.get("regenerate", False))

    if not user_text:
        return _error("Message cannot be empty.")
    if len(user_text) > MAX_MESSAGE_LEN:
        return _error(f"Message is too long (max {MAX_MESSAGE_LEN} characters).")

    # ── Check if this is an image generation request ──────────────────────────
    is_image_request, image_prompt, options = free_image_service.detect_image_request(user_text)

    if is_image_request and image_prompt:
        allowed, error_msg = auth.check_rate_limit(user_id, "image")
        if not allowed:
            return _error(error_msg, 429)

        try:
            req_style = str(data.get("style") or "").strip()
            req_ratio = str(data.get("aspect_ratio") or "").strip()
            style = req_style if req_style in free_image_service.STYLE_PRESETS else options.get("style", "realistic")
            aspect_ratio = req_ratio if req_ratio in free_image_service.ASPECT_RATIOS else options.get("aspect_ratio", "1:1")

            result = free_image_service.generate_image(
                image_prompt,
                style=style,
                aspect_ratio=aspect_ratio,
            )

            if not result.get("success"):
                return _error(result.get("error", "Image generation failed."), 503)

            image_url = result["url"]
            enhanced_prompt = result.get("enhanced_prompt", image_prompt)
            model = result.get("model", "pollinations/flux")

            reply = (
                f"🎨 **Generated Image**\n\n*{enhanced_prompt}*\n\n"
                f"![Generated Image]({image_url})\n\n"
                f"📐 Size: {aspect_ratio} | 🎭 Style: {style}\n"
                f"💡 Model: {model.split('/')[-1]}"
            )

            if conv_id:
                conv = db.get_conversation(conv_id)
                if not conv or conv["user_id"] != user_id:
                    return _error("Conversation not found.", 404)
            else:
                title = f"🎨 {image_prompt[:50]}" if len(image_prompt) > 50 else f"🎨 {image_prompt}"
                conv = db.create_conversation(title, conv_type="image", user_id=user_id)
                conv_id = conv["id"]

            if regenerate:
                db.delete_last_assistant_message(conv_id)
            else:
                db.save_message(conv_id, "user", user_text)
            db.save_message(conv_id, "assistant", reply)
            db.log_usage(user_id, "image")

            return _ok({
                "reply": reply,
                "conversation_id": conv_id,
                "is_image": True,
                "image_url": image_url,
                "image_path": result.get("image_path"),
                "style": style,
                "aspect_ratio": aspect_ratio,
            })

        except Exception:
            log.exception("Unexpected error during image generation")
            return _error("Image generation failed. Please try again.", 500)

    # ── Regular chat (not image request) ──────────────────────────────────────
    allowed, error_msg = auth.check_rate_limit(user_id, "chat")
    if not allowed:
        return _error(error_msg, 429)

    if conv_id:
        conv = db.get_conversation(conv_id)
        if not conv or conv["user_id"] != user_id:
            return _error("Conversation not found.", 404)
    else:
        title = (user_text[:60] + "…") if len(user_text) > 60 else user_text
        conv = db.create_conversation(title, user_id=user_id)
        conv_id = conv["id"]

    if regenerate:
        db.delete_last_assistant_message(conv_id)

    # ── Load history from DB ──────────────────────────────────────────────────
    history = db.get_messages(conv_id)
    chat_messages = [
        {"role": m["role"], "content": m["content"]}
        for m in history
        if m["role"] in ("user", "assistant")
    ][-20:]

    if not (regenerate and chat_messages and chat_messages[-1]["role"] == "user" and chat_messages[-1]["content"] == user_text):
        chat_messages.append({"role": "user", "content": user_text})
        user_already_saved = False
    else:
        user_already_saved = True

    # ── Call AI ───────────────────────────────────────────────────────────────
    try:
        reply = ai_service.get_ai_reply(chat_messages)
    except ValueError as exc:
        return _error(str(exc), 503)
    except Exception:
        log.exception("Unexpected error during AI call")
        return _error("Something went wrong. Please try again.", 500)

    # ── Persist messages ──────────────────────────────────────────────────────
    if not user_already_saved:
        db.save_message(conv_id, "user", user_text)
    db.save_message(conv_id, "assistant", reply)
    db.log_usage(user_id, "chat")

    conv_data = db.get_conversation(conv_id)
    if conv_data and conv_data["title"] == "New Chat":
        title = (user_text[:60] + "…") if len(user_text) > 60 else user_text
        db.rename_conversation(conv_id, title)

    return _ok({
        "reply": reply,
        "conversation_id": conv_id,
    })


# ── Image Generation API ──────────────────────────────────────────────────────
@app.route("/api/image/generate", methods=["POST"])
def api_generate_image():
    """Direct image generation endpoint (alternative to chat)."""
    data = request.get_json(silent=True) or {}

    prompt = str(data.get("prompt", "")).strip()
    style = data.get("style", "realistic")
    aspect_ratio = data.get("aspect_ratio", "1:1")

    if not prompt:
        return _error("Prompt cannot be empty.")

    try:
        result = free_image_service.generate_image(prompt, style, aspect_ratio)

        if not result.get("success"):
            return _error(result.get("error", "Generation failed."), 503)

        return _ok({
            "success": True,
            "image_url": result["url"],
            "image_path": result.get("image_path"),
            "enhanced_prompt": result.get("enhanced_prompt"),
            "model": result.get("model"),
            "style": style,
            "aspect_ratio": aspect_ratio,
        })

    except Exception as exc:
        log.exception("Error in api_generate_image")
        return _error("Image generation failed.", 500)


@app.route("/api/image/styles", methods=["GET"])
def get_image_styles():
    """Get available image styles."""
    return _ok({
        "styles": list(free_image_service.STYLE_PRESETS.keys()),
        "aspect_ratios": list(free_image_service.ASPECT_RATIOS.keys()),
    })


@app.route("/api/image/cleanup", methods=["POST"])
@auth.admin_required
def cleanup_images():
    """Clean up old generated images (admin only)."""
    try:
        days = max(1, int(request.args.get("days", 7)))
    except (TypeError, ValueError):
        return _error("Invalid 'days' parameter.")
    deleted = free_image_service.cleanup_old_images(days)
    return _ok({"deleted": deleted, "days": days})


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Get port from environment variable (for cloud hosting)
    port = int(os.getenv("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)

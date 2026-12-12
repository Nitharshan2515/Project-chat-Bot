# 💜 NITHU AI — Your Personal AI Assistant

![NITHU AI Banner](static/images/banner.svg)

A beautiful, professional AI chatbot built with Flask, OpenAI API, and SQLite.

---

## ✅ SETUP COMPLETE

Everything is built and ready! Your NITHU AI is fully configured.

---

## 🚀 HOW TO START

### 1. Start the server

Open PowerShell in this folder and run:

```powershell
python app.py
```

You'll see:
```
* Running on http://127.0.0.1:5000
```

### 2. Open in browser

Go to: **http://localhost:5000**

### 3. Start chatting!

Type your message and press Enter or click Send.

---

## ⚠️ IMPORTANT: Billing Setup Required

Your API key is configured, but **OpenAI billing must be set up** before the chat will work.

### Add Credits (One-Time Setup):

1. Go to: **https://platform.openai.com/settings/billing/overview**
2. Click **"Add payment method"**
3. Add a credit/debit card
4. Add minimum **$5 credits**
5. Come back and refresh your chat — it will work immediately!

**Without credits, you'll see error messages when sending messages.**

---

## 🎨 BRANDING & IMAGES

NITHU AI வுக்கான எல்லா logo மற்றும் images `static/images/` folder-ல் உள்ளன:

### Available Images:

1. **`logo.svg`** - Main logo (200x200px)
   - Use for general branding
   - Purple gradient circle with "N"
   - Animated sparkles

2. **`icon-512.svg`** - App icon (512x512px)
   - Use for app icons, profile pictures
   - High resolution with dark background
   - Perfect for mobile home screen

3. **`favicon.svg`** - Browser tab icon (64x64px)
   - Automatically loads in browser tabs
   - Simple, clean design
   - Optimized for small sizes

4. **`banner.svg`** - Social media banner (1200x630px)
   - Use for social media posts
   - GitHub repository cover
   - Website headers
   - Includes logo, title, and feature tags

### How to Use:

```html
<!-- In HTML -->
<img src="{{ url_for('static', filename='images/logo.svg') }}" alt="NITHU AI Logo">

<!-- Direct path -->
<img src="/static/images/logo.svg" alt="NITHU AI">
```

### Brand Colors:

```css
Primary Purple:   #a855f7
Secondary Purple: #8b5cf6
Dark Purple:      #7c3aed
Background:       #0a0a14
Text:             #ffffff
```

---

## 🎯 FEATURES

### Core Features
- ✅ Real OpenAI GPT-4o-mini integration
- ✅ **FREE AI Image Generation** (Stable Diffusion XL - NO API key!)
- ✅ Persistent chat history (SQLite database)
- ✅ Multiple conversations (sidebar)
- ✅ Rename & delete conversations
- ✅ Search chat history
- ✅ Copy AI responses
- ✅ Regenerate responses
- ✅ Code blocks with syntax highlighting
- ✅ Code copy buttons
- ✅ Markdown rendering

### Image Generation (NEW! 🎨)
- 🎨 **100% FREE** - Uses Hugging Face public API (no cost!)
- 🖼️ Stable Diffusion XL, SD 2.1, SD 1.5
- 🎭 6 Style Presets (Realistic, Anime, 3D, Cinematic, Artistic, Illustration)
- 📐 5 Aspect Ratios (1:1, 16:9, 9:16, 4:3, 3:2)
- 💾 Auto-save generated images
- 📱 Mobile-responsive image display
- 🔄 Regenerate & download images
- 🏠 Optional local model support (offline, unlimited)

**Commands:** `generate cat`, `create sunset`, `draw landscape`

📖 [Full Image Generation Guide](IMAGE_GENERATION_GUIDE.md)

### Design
- 💜 Premium dark glassmorphism theme
- 🎨 Purple/violet gradient accents
- ✨ Smooth animations & transitions
- 📱 Fully responsive (mobile + desktop)
- ⌨️ Enter to send, Shift+Enter for new line
- 🔢 Character counter
- ⏳ Animated typing indicator

### Nithu's Personality
- Friendly, intelligent, and helpful
- **Multilingual support:**
  - English
  - Tamil (தமிழ்)
  - Tanglish (Tamil in English letters)
- Expert at coding, education, creative writing
- Natural conversational style

---

## 📂 PROJECT STRUCTURE

```
c:\Project  chat Bot\
│
├── app.py                  # Flask backend (9 API routes)
├── database.py             # SQLite operations
├── ai_service.py           # OpenAI API integration
├── requirements.txt        # Python dependencies
├── .env                    # API key (DO NOT SHARE!)
├── .gitignore             # Protects secrets
│
├── templates/
│   └── index.html         # Main UI
│
├── static/
│   ├── css/
│   │   └── style.css      # Premium theme
│   └── js/
│       └── app.js         # Frontend logic
│
└── instance/
    └── nithu.db           # Your conversations (auto-created)
```

---

## 🔐 SECURITY

### API Key Safety

Your `.env` file contains your OpenAI API key. **Never share or commit it!**

**What's already protected:**
- ✅ `.env` is in `.gitignore`
- ✅ Database files are ignored
- ✅ API key never sent to browser
- ✅ `.env.example` has safe placeholders

**If you shared your key publicly:**
1. Go to: https://platform.openai.com/api-keys
2. Click on your key
3. Click **"Revoke"**
4. Create a new key
5. Update `.env` with the new key

---

## 🛠️ API ROUTES

| Route | Method | Purpose |
|-------|--------|---------|
| `/` | GET | Load chat interface |
| `/health` | GET | Check system status |
| `/api/conversations` | GET | List all conversations |
| `/api/conversations` | POST | Create new conversation |
| `/api/conversations` | DELETE | Delete all conversations |
| `/api/conversations/<id>` | GET | Get conversation messages |
| `/api/conversations/<id>` | PATCH | Rename conversation |
| `/api/conversations/<id>` | DELETE | Delete one conversation |
| `/api/chat` | POST | Send message, get AI reply |

---

## 🧪 TESTING

### Quick health check:

```powershell
python -c "from app import app; c = app.test_client(); print(c.get('/health').get_json())"
```

Should show:
```json
{
  "status": "ok",
  "api_key_configured": true,
  "model": "gpt-4o-mini",
  "db": "C:\\Project  chat Bot\\instance\\nithu.db"
}
```

---

## 🐛 TROUBLESHOOTING

### "API key not configured"
- Check `.env` file has `OPENAI_API_KEY=sk-proj-...`
- Restart Flask server (`Ctrl+C` then `python app.py`)

### "Rate limit" or "quota exceeded"
- Add billing credits at: https://platform.openai.com/settings/billing

### "Could not connect to OpenAI"
- Check internet connection
- Verify API key hasn't been revoked

### Chat messages timeout
- This means billing isn't set up yet
- Add credits (see section above)

### Conversations not saving
- Check `instance/nithu.db` exists
- Database is auto-created on first run

---

## 💡 USAGE TIPS

### Keyboard Shortcuts
- **Enter** — Send message
- **Shift + Enter** — New line in message
- **Escape** — Close modals

### Best Practices
- Keep messages under 8,000 characters
- Use code fences in questions: \`\`\`python ... \`\`\`
- Ask follow-up questions in the same conversation for context
- Rename conversations with descriptive titles
- Use "New Chat" for unrelated topics

### Language Switching
Nithu automatically detects and responds in:
- **English:** "How do I sort an array?"
- **Tamil:** "array-யை எப்படி sort பண்றது?"
- **Tanglish:** "Array-a epdiyea sort pannurathu?"

---

## 🔄 STARTING/STOPPING

### Start Flask:
```powershell
python app.py
```

### Stop Flask:
Press `Ctrl + C` in the terminal

### Run in background (optional):
```powershell
Start-Process python -ArgumentList "app.py" -WindowStyle Hidden
```

---

## 📊 MONITORING

### Check API usage:
https://platform.openai.com/usage

### View conversation count:
```powershell
python -c "import database as db; db.init_db(); print(f'Conversations: {len(db.list_conversations())}')"
```

### Database size:
```powershell
(Get-Item "instance\nithu.db").Length / 1KB
```

---

## 🎨 CUSTOMIZATION

### Change AI model:

Edit `.env`:
```
OPENAI_MODEL=gpt-4o        # More capable, more expensive
OPENAI_MODEL=gpt-4o-mini   # Fast and affordable (default)
```

### Change theme colors:

Edit `static/css/style.css` — look for `:root` variables:
```css
:root {
  --purple-500: #a855f7;  /* Change accent color */
  --bg-base: #0a0a14;     /* Change background */
}
```

### Modify Nithu's personality:

Edit `ai_service.py` — change `SYSTEM_PROMPT` variable.

---

## 📦 DEPENDENCIES

All installed via `requirements.txt`:

- **Flask** 3.0.0+ — Web framework
- **openai** 1.30.0+ — OpenAI SDK
- **python-dotenv** 1.0.0+ — Environment variables

### Install/update:
```powershell
pip install -r requirements.txt
```

---

## 🚨 ERROR MESSAGES EXPLAINED

| Error | Meaning | Solution |
|-------|---------|----------|
| "OPENAI_API_KEY is not set" | Missing API key | Add key to `.env` |
| "API key is invalid" | Wrong/revoked key | Get new key from OpenAI |
| "Rate limit exceeded" | No billing credits | Add credits |
| "Model not available" | Model access denied | Use gpt-4o-mini |
| "Could not connect" | Network issue | Check internet |
| "Message too long" | >8000 chars | Shorten message |

---

## 🎓 LEARNING RESOURCES

### OpenAI Documentation:
- API Reference: https://platform.openai.com/docs
- Models: https://platform.openai.com/docs/models
- Pricing: https://openai.com/pricing

### Flask Documentation:
- Quickstart: https://flask.palletsprojects.com/quickstart/
- API: https://flask.palletsprojects.com/api/

---

## 📝 LICENSE & CREDITS

**Built for:** Personal use, learning, and development  
**Technologies:** Flask, OpenAI GPT-4o-mini, SQLite, Vanilla JS  
**Design:** Custom glassmorphism dark theme  

---

## 🎯 WHAT'S NEXT

Ready to chat! 🚀

1. **Make sure Flask is running:** `python app.py`
2. **Add OpenAI billing credits** (if not done yet)
3. **Open:** http://localhost:5000
4. **Start chatting with Nithu!** 💜

---

**Need help?** Check the troubleshooting section above or review the error messages in the browser console (F12).

**Everything is built and working — just add credits and you're ready to go!** ✨

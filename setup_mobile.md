# 📱 NITHU AI — Phone-la 24/7 Use Panna Setup

---

## 🚀 QUICK SETUP (5 minutes) — ngrok

ngrok unna local Flask server-a temporary-aa internet-la expose pannum.

### Step 1: ngrok Install pannu

**Option A — Download:**
1. Go to: https://ngrok.com/download
2. Download Windows version
3. Extract `ngrok.exe` to `c:\Project  chat Bot\`

**Option B — winget:**
```powershell
winget install ngrok
```

### Step 2: ngrok Account Setup (Free)

1. Sign up: https://dashboard.ngrok.com/signup
2. Get your authtoken: https://dashboard.ngrok.com/get-started/your-authtoken
3. Run inga:
```powershell
ngrok config add-authtoken YOUR_AUTH_TOKEN_HERE
```

### Step 3: Flask Server Start pannu

```powershell
cd "c:\Project  chat Bot"
python app.py
```

### Step 4: New Terminal-la ngrok Start pannu

```powershell
cd "c:\Project  chat Bot"
ngrok http 5000
```

### Step 5: Phone-la Open pannu!

ngrok unakku oru URL kudukkum:
```
https://abc123.ngrok-free.app
```

Antha URL-a unna phone browser-la open pannu — NITHU AI ready! 🎉

---

## ⚠️ ngrok Limitations

- ❌ Computer off-aa irundhaa work aagaadhu
- ❌ Free plan-la URL change aagidum (restart panna pudhu URL)
- ❌ 2 hours time limit (reconnect pannanum)
- ✅ Quick testing-ku best
- ✅ Setup easy

---

## 🌐 PERMANENT 24/7 SETUP — Cloud Hosting

Phone-la permanent-aa use panna, proper cloud hosting pannanum.

### Best Free Options:

#### 1. **Render.com** (Recommended — Easy)
- ✅ Free tier available
- ✅ Auto-deploy from GitHub
- ✅ 24/7 uptime
- ✅ Free SSL (https)
- ❌ Sleeps after 15 min inactivity (free tier)

#### 2. **Railway.app**
- ✅ $5 free credits per month
- ✅ Always awake
- ✅ Fast deployment
- ✅ Free SSL

#### 3. **PythonAnywhere**
- ✅ Free tier permanent
- ✅ 24/7 uptime
- ✅ Easy Flask setup
- ❌ Slower performance

#### 4. **Fly.io**
- ✅ Free tier good
- ✅ Fast worldwide
- ✅ Always awake
- ❌ Credit card required

---

## 📦 DEPLOYMENT STEPS (Render.com)

### Step 1: GitHub Setup

```powershell
cd "c:\Project  chat Bot"

# Initialize git (if not done)
git init
git add .
git commit -m "Initial commit - NITHU AI"

# Create GitHub repo and push
# (Follow GitHub instructions to create a new repo)
git remote add origin https://github.com/YOUR_USERNAME/nithu-ai.git
git branch -M main
git push -u origin main
```

### Step 2: Create Production Config

Naan unakku files create pannuren — wait!

---

## 🔒 SECURITY NOTES

### .env File
- ❌ Never commit `.env` to GitHub
- ✅ Use Render's environment variables
- ✅ `.gitignore` already configured

### API Key
- When deploying, add `OPENAI_API_KEY` as environment variable in Render dashboard
- Never hardcode in code

---

## 💰 COST OPTIONS

### Free (with limitations)
- **ngrok:** Temporary URL, computer must stay on
- **Render Free:** Sleeps after 15min, wakes on request (5-10 sec delay)
- **PythonAnywhere Free:** Always on, slower

### Paid (24/7 no limits)
- **Render Starter:** $7/month — always awake
- **Railway:** $5/month credits — fast
- **Heroku Eco:** $5/month — reliable

---

## 🎯 RECOMMENDATION

### For Testing (Now):
✅ Use **ngrok** — 5 minutes setup, test immediately

### For Permanent 24/7:
✅ Use **Render.com** or **Railway.app** — $5-7/month, fully automated

Naan ippo render deployment files create pannuven — ready ah?

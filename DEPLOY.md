# 🚀 NITHU AI — Deployment Guide

Complete guide to deploy NITHU AI for 24/7 mobile access.

---

## 📱 QUICK START (5 Minutes)

### Method 1: ngrok (Temporary Access)

**Requirements:**
- ngrok installed (https://ngrok.com/download)
- ngrok account (free)

**Steps:**

```powershell
# 1. Run the quick-start script
start_mobile.bat

# Or manually:
# Terminal 1:
python app.py

# Terminal 2:
ngrok http 5000
```

Copy the ngrok HTTPS URL → Open on phone!

**Pros:** Instant access  
**Cons:** Computer must stay on, URL changes on restart

---

## 🌐 PRODUCTION DEPLOYMENT (15 Minutes)

### Recommended Platform: Render.com

**Why Render?**
- ✅ Free tier available
- ✅ Auto-deploy from GitHub
- ✅ 24/7 uptime
- ✅ Free SSL
- ✅ No credit card needed (free tier)

---

## 📦 STEP-BY-STEP RENDER DEPLOYMENT

### Prerequisites

1. **Git installed:**
   ```powershell
   winget install Git.Git
   ```

2. **GitHub account:** https://github.com/signup

3. **Render account:** https://render.com (sign up with GitHub)

---

### STEP 1: Prepare Repository

```powershell
cd "c:\Project  chat Bot"

# Initialize git (if not done)
git init

# Add all files
git add .

# Commit
git commit -m "Initial commit - NITHU AI"
```

---

### STEP 2: Create GitHub Repository

1. Go to: https://github.com/new
2. Repository name: `nithu-ai`
3. Description: `Personal AI Assistant`
4. **Private** (recommended for security)
5. Click "Create repository"

---

### STEP 3: Push to GitHub

```powershell
# Replace YOUR_USERNAME with your GitHub username
git remote add origin https://github.com/YOUR_USERNAME/nithu-ai.git
git branch -M main
git push -u origin main
```

**Security Check:** Verify `.env` is NOT in GitHub!
- Go to your GitHub repo
- If you see `.env` file → it's exposed! Delete it immediately
- `.gitignore` should prevent this

---

### STEP 4: Deploy on Render

#### 4a. Create Web Service

1. Login to Render: https://dashboard.render.com
2. Click **"New +"** → **"Web Service"**
3. Click **"Connect a repository"**
4. Find `nithu-ai` → Click **"Connect"**

#### 4b. Configure Settings

```
Name:              nithu-ai
Region:            Singapore (or closest)
Branch:            main
Runtime:           Python 3
Build Command:     pip install -r requirements.txt
Start Command:     gunicorn app:app
Instance Type:     Free
```

#### 4c. Add Environment Variables

Click **"Advanced"** → **"Add Environment Variable"**

Add:
```
OPENAI_API_KEY = your-actual-api-key-here
OPENAI_MODEL   = gpt-6-luna
```

**CRITICAL:** Use your real API key (from https://platform.openai.com/api-keys)

#### 4d. Deploy

Click **"Create Web Service"**

Render will:
1. Clone your repo
2. Install dependencies (2-3 min)
3. Start the app
4. Assign a URL: `https://nithu-ai.onrender.com`

**Wait for:** Green "Live" badge

---

### STEP 5: Access on Phone

1. Copy URL: `https://nithu-ai.onrender.com`
2. Open in phone browser
3. Test chat functionality
4. Add to Home Screen (see below)

---

## 🏠 ADD TO HOME SCREEN (PWA)

### iOS (iPhone/iPad):

1. Open URL in **Safari**
2. Tap **Share** button (box with arrow)
3. Scroll down → **"Add to Home Screen"**
4. Name: **NITHU AI**
5. Tap **"Add"**

Icon appears on home screen!

### Android:

1. Open URL in **Chrome**
2. Tap **⋮** (three dots)
3. **"Add to Home screen"**
4. Name: **NITHU AI**
5. Tap **"Add"**

Icon appears on home screen!

---

## 🔄 AUTOMATIC UPDATES

When you change code locally:

```powershell
cd "c:\Project  chat Bot"

# Make your changes, then:
git add .
git commit -m "Updated feature X"
git push
```

Render automatically:
- Detects the push
- Rebuilds the app
- Deploys new version
- Zero downtime!

---

## 💰 PRICING

### Free Tier (Render)
- **Cost:** $0
- **Uptime:** 24/7
- **Bandwidth:** 100 GB/month
- **Limitation:** Sleeps after 15 min inactivity
- **Wake time:** 5-10 seconds
- **Best for:** Personal use, low traffic

### Starter Tier ($7/month)
- **Cost:** $7/month
- **Uptime:** Always awake
- **Bandwidth:** 100 GB/month
- **Performance:** Faster
- **Best for:** Daily heavy use

**How to upgrade:**
1. Dashboard → Your service
2. Settings → Instance Type
3. Select "Starter" → Add payment

---

## 🔒 SECURITY BEST PRACTICES

### ✅ DO:

1. **Keep `.env` private**
   - Never commit to GitHub
   - Use Render environment variables

2. **Use strong API keys**
   - Revoke exposed keys immediately
   - Generate new ones

3. **Keep repo private**
   - Personal projects should be private on GitHub

4. **Monitor usage**
   - Check OpenAI usage: https://platform.openai.com/usage
   - Set spending limits

### ❌ DON'T:

1. **Don't share `.env` file**
2. **Don't commit API keys**
3. **Don't share your Render URL publicly** (unless intended)
4. **Don't skip security updates**

---

## 📊 MONITORING

### Render Dashboard

Shows real-time:
- CPU usage
- Memory usage
- Request count
- Response times
- Error logs

Access: https://dashboard.render.com → Your service

### Health Check

```
GET https://nithu-ai.onrender.com/health
```

Returns:
```json
{
  "status": "ok",
  "api_key_configured": true,
  "model": "gpt-6-luna",
  "db": "/path/to/nithu.db"
}
```

---

## 🐛 TROUBLESHOOTING

### Build Failed?

**Check logs:**
1. Render dashboard → Your service → Logs
2. Look for red error messages

**Common issues:**
- Missing dependencies in `requirements.txt`
- Python version mismatch
- Syntax errors

**Fix:**
```powershell
# Fix locally, then:
git add .
git commit -m "Fix build error"
git push
```

### App Not Starting?

**Check:**
1. Environment variables set correctly
2. `gunicorn` in `requirements.txt`
3. Start command is `gunicorn app:app`

### Database Errors?

Render's filesystem is ephemeral (resets on deploy).

**Solution for persistent storage:**
- Use Render PostgreSQL (free tier available)
- Or switch to managed database
- Or accept chat history resets on redeploy

**For now:** Chat history resets on redeploy (acceptable for personal use)

### API Key Errors?

1. Verify key in Render environment variables
2. Check key is valid: https://platform.openai.com/api-keys
3. Ensure billing is set up: https://platform.openai.com/settings/billing

### App Sleeping Too Much?

Free tier sleeps after 15 min.

**Solutions:**
1. Accept 5-10 sec wake time (free)
2. Upgrade to Starter tier ($7/month)
3. Use external ping service (keep-alive)

---

## 🌍 ALTERNATIVE PLATFORMS

### Railway.app

**Pros:**
- $5 free credits/month
- Always awake (even free)
- Fast deployment

**Setup:**
1. https://railway.app
2. Connect GitHub
3. Deploy `nithu-ai`
4. Add environment variables

### PythonAnywhere

**Pros:**
- Free tier permanent
- Always awake
- Simple setup

**Cons:**
- Slower performance
- Limited resources

**Setup:**
https://help.pythonanywhere.com/pages/Flask/

### Fly.io

**Pros:**
- Free tier good
- Very fast worldwide
- Always awake

**Cons:**
- Credit card required

**Setup:**
https://fly.io/docs/languages-and-frameworks/python/

---

## 📱 MOBILE EXPERIENCE

NITHU AI is fully optimized for mobile:

- ✅ Responsive layout
- ✅ Touch-friendly buttons
- ✅ Mobile sidebar (hamburger menu)
- ✅ Smooth animations
- ✅ Fast loading
- ✅ Offline-capable (PWA)

**Browser support:**
- Safari (iOS)
- Chrome (Android/iOS)
- Firefox (Android/iOS)
- Edge (Android/iOS)

---

## 🎯 DEPLOYMENT CHECKLIST

### Before Deploying:

- [ ] `.env` not in git
- [ ] `.gitignore` configured
- [ ] `requirements.txt` has `gunicorn`
- [ ] `Procfile` created
- [ ] API key ready
- [ ] OpenAI billing set up

### After Deploying:

- [ ] App builds successfully
- [ ] Green "Live" badge on Render
- [ ] Health endpoint returns OK
- [ ] Can send messages
- [ ] AI responds correctly
- [ ] Mobile layout works
- [ ] Added to home screen

---

## 🚀 DEPLOYMENT COMMANDS (Quick Reference)

```powershell
# First time setup
cd "c:\Project  chat Bot"
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/nithu-ai.git
git push -u origin main

# Updates
git add .
git commit -m "Updated X"
git push

# Check status
git status

# View logs (if issues)
git log --oneline -5
```

---

## 📞 SUPPORT

### Issues?

1. **Check logs** (Render dashboard)
2. **Review this guide**
3. **Test locally first** (`python app.py`)
4. **Check GitHub Issues** (if public repo)

### Render Support

- Docs: https://render.com/docs
- Community: https://community.render.com
- Status: https://status.render.com

---

## ✨ YOU'RE READY!

Your NITHU AI is now:
- ✅ Deployed to production
- ✅ Accessible from anywhere
- ✅ Available on mobile 24/7
- ✅ Auto-updating from GitHub
- ✅ Secured with HTTPS

**Enjoy your personal AI assistant on the go!** 🚀📱💜

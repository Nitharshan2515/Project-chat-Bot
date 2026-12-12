# 🚀 DEPLOY NITHU AI NOW - 10 MINUTE GUIDE

## ✅ YOU ARE READY!

Everything is prepared. Just follow these steps.

---

## 📋 STEP 1: Run Deployment Script (1 minute)

Open PowerShell in this folder and run:

```powershell
.\deploy.ps1
```

This will:
- ✅ Initialize Git
- ✅ Stage all files
- ✅ Create commit
- ✅ Set branch to main

---

## 📋 STEP 2: Create GitHub Repository (2 minutes)

1. Go to: https://github.com/new

2. Configure:
   - **Repository name:** `nithu-ai-chatbot`
   - **Visibility:** Private (recommended)
   - **DON'T** initialize with README

3. Click **"Create repository"**

---

## 📋 STEP 3: Push to GitHub (1 minute)

GitHub will show you commands. Run these in PowerShell:

```powershell
git remote add origin https://github.com/YOUR-USERNAME/nithu-ai-chatbot.git
git push -u origin main
```

**Replace `YOUR-USERNAME` with your GitHub username!**

---

## 📋 STEP 4: Deploy to Render (5 minutes)

1. Go to: https://render.com

2. Click **"Get Started for Free"**

3. Sign up with **GitHub**

4. After signup, click **"New +" → "Web Service"**

5. Click **"Connect a repository"**

6. Find and select: `nithu-ai-chatbot`

7. Configure the service:

   **Basic Settings:**
   ```
   Name: nithu-ai
   Region: Singapore (or closest to you)
   Branch: main
   Root Directory: (leave empty)
   Runtime: Python 3
   ```

   **Build & Deploy:**
   ```
   Build Command: pip install -r requirements.txt
   Start Command: gunicorn app:app --bind 0.0.0.0:$PORT
   ```

   **Instance Type:**
   ```
   Plan: Free
   ```

8. Click **"Advanced"** to add environment variables

9. Add these environment variables:

   Click **"Add Environment Variable"** for each:

   | Key | Value |
   |-----|-------|
   | `OPENAI_API_KEY` | Your OpenAI API key |
   | `OPENAI_MODEL` | `gpt-4o-mini` |
   | `SECRET_KEY` | Any random 32-character string |

   **Example SECRET_KEY:** `a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6`

10. Click **"Create Web Service"**

---

## 📋 STEP 5: Wait for Deployment (5-10 minutes)

Watch the logs in Render dashboard.

You'll see:
```
==> Installing dependencies...
==> Starting service...
==> Service is live 🎉
```

When done, you'll get your URL:
```
https://nithu-ai.onrender.com
```

(Or whatever name you chose)

---

## 📋 STEP 6: Test Your Deployment (2 minutes)

### On Desktop:

1. Open your Render URL
2. You should see NITHU AI interface
3. Try chatting: `hello`
4. Try image: `generate cat`

### On Mobile:

1. Open URL on your phone
2. Test chat
3. Test image generation
4. Try "Add to Home Screen"

---

## 🔑 DEFAULT LOGIN

```
Username: admin
Password: admin123
```

**⚠️ CHANGE THIS AFTER FIRST LOGIN!**

---

## ✅ SUCCESS CHECKLIST

Your deployment is successful when:

- [ ] Website loads from anywhere
- [ ] Can access on mobile
- [ ] Chat works
- [ ] Image generation works (may take 30s)
- [ ] Can add to home screen
- [ ] Admin dashboard accessible
- [ ] No localhost URLs visible

---

## 🐛 TROUBLESHOOTING

### "Build failed"
- Check Render logs
- Verify requirements.txt is correct
- Check Python version (should be 3.11+)

### "Service unavailable"
- Wait 30 seconds (waking from sleep)
- Free tier sleeps after 15min inactivity

### "Module not found"
- Missing dependency in requirements.txt
- Check build logs

### "OpenAI error"
- Verify OPENAI_API_KEY is set correctly
- Check API key has credits

---

## 🎉 YOU'RE LIVE!

Once deployed, share with friends:

```
🎉 NITHU AI is now live!

Visit: https://your-url.onrender.com

Features:
✨ AI Chat (GPT-4o-mini)
🎨 FREE Image Generation
📱 Works on mobile
🏠 Add to home screen

Try:
• "hello" - Chat
• "generate cat" - Create AI image

Enjoy! 🚀
```

---

## 🔄 UPDATING LATER

To update your live site:

```powershell
# Make code changes
# Then:

git add .
git commit -m "Updated features"
git push

# Render auto-deploys!
```

---

## 📊 ADMIN DASHBOARD

Access at: `https://your-url.com/api/admin/stats`

Login: `admin` / `admin123`

See:
- Total users
- Active users
- Usage statistics
- And more!

---

## 🎯 WHAT'S NEXT?

After deployment:

1. **Test everything** on mobile
2. **Change admin password**
3. **Share URL** with friends
4. **Monitor usage** in admin dashboard
5. **Add custom domain** (optional)

---

## 💡 TIPS

1. **Keep awake:** Use uptimerobot.com to ping every 10 min
2. **Custom domain:** Available on Render (needs DNS)
3. **Analytics:** Add Google Analytics if desired
4. **Upgrade:** $7/month for always-on service

---

## 📞 NEED HELP?

- Check Render dashboard logs
- Review environment variables
- Test locally: `python app.py`
- Verify API keys are correct

---

**Ready to deploy? Start with STEP 1!** 🚀

**Good luck!** 💜

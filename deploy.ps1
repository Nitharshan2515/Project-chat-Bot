# NITHU AI - Automated Deployment Script
# This script prepares and pushes your code to GitHub

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "   NITHU AI - Deployment Script" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Check if git is initialized
Write-Host "[1/5] Checking Git repository..." -ForegroundColor Yellow

if (-not (Test-Path .git)) {
    Write-Host "  → Initializing Git repository..." -ForegroundColor Gray
    git init
    Write-Host "  ✓ Git initialized" -ForegroundColor Green
} else {
    Write-Host "  ✓ Git repository exists" -ForegroundColor Green
}

# Step 2: Stage all files
Write-Host ""
Write-Host "[2/5] Staging files..." -ForegroundColor Yellow
git add .
Write-Host "  ✓ All files staged" -ForegroundColor Green

# Step 3: Commit
Write-Host ""
Write-Host "[3/5] Creating commit..." -ForegroundColor Yellow
$commitMessage = "NITHU AI - Ready for worldwide deployment"
git commit -m $commitMessage
Write-Host "  ✓ Commit created" -ForegroundColor Green

# Step 4: Set branch to main
Write-Host ""
Write-Host "[4/5] Setting branch to main..." -ForegroundColor Yellow
git branch -M main
Write-Host "  ✓ Branch set to main" -ForegroundColor Green

# Step 5: Instructions for GitHub
Write-Host ""
Write-Host "[5/5] Next Steps:" -ForegroundColor Yellow
Write-Host ""
Write-Host "  1. Create GitHub repository:" -ForegroundColor White
Write-Host "     → Go to: https://github.com/new" -ForegroundColor Gray
Write-Host "     → Repository name: nithu-ai-chatbot" -ForegroundColor Gray
Write-Host "     → Make it Private" -ForegroundColor Gray
Write-Host "     → Click 'Create Repository'" -ForegroundColor Gray
Write-Host ""
Write-Host "  2. Push your code:" -ForegroundColor White
Write-Host "     → Copy this command:" -ForegroundColor Gray
Write-Host ""
Write-Host "     git remote add origin https://github.com/YOUR-USERNAME/nithu-ai-chatbot.git" -ForegroundColor Cyan
Write-Host "     git push -u origin main" -ForegroundColor Cyan
Write-Host ""
Write-Host "  3. Deploy to Render:" -ForegroundColor White
Write-Host "     → Go to: https://render.com" -ForegroundColor Gray
Write-Host "     → Sign up (FREE)" -ForegroundColor Gray
Write-Host "     → New + → Web Service" -ForegroundColor Gray
Write-Host "     → Connect your repository" -ForegroundColor Gray
Write-Host "     → Configure and Deploy!" -ForegroundColor Gray
Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "✓ Ready to deploy!" -ForegroundColor Green
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Need help? Check DEPLOYMENT_GUIDE.md" -ForegroundColor Yellow
Write-Host ""

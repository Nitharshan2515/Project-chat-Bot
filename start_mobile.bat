@echo off
REM Quick start script for NITHU AI mobile access via ngrok

echo ========================================
echo   NITHU AI - Mobile Access Setup
echo ========================================
echo.

REM Check if ngrok is installed
where ngrok >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: ngrok is not installed!
    echo.
    echo Download from: https://ngrok.com/download
    echo Or install with: winget install ngrok
    echo.
    pause
    exit /b 1
)

echo Starting Flask server...
start "NITHU AI Server" cmd /k python app.py

timeout /t 5 /nobreak >nul

echo.
echo Starting ngrok tunnel...
echo.
echo Your NITHU AI will be available at a public URL.
echo Copy the HTTPS URL and open it on your phone!
echo.
echo Press Ctrl+C in this window to stop ngrok.
echo Close the Flask server window to stop the app.
echo.

ngrok http 5000

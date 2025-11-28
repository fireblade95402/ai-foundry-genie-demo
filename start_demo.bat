@echo off
title Consumer Intelligence Portal - Starting...
echo ================================================
echo Starting Consumer Intelligence Portal Demo...
echo ================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python and try again
    pause
    exit /b 1
)

echo [1/2] Checking Python installation...
python --version
echo.

echo [2/2] Installing/updating Python dependencies...
echo This may take a minute on first run...
cd /d %~dp0backend
pip install -q -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    echo Please check your internet connection and try again
    pause
    exit /b 1
)
echo Dependencies installed successfully!
echo.

REM Start the Flask backend in a new window
title Consumer Intelligence Portal - Running
echo.
echo ================================================
echo Starting Flask backend server...
echo ================================================
echo.
echo A new window will open with the server logs.
echo IMPORTANT: Keep that window open while using the demo!
echo.
start "Consumer Intelligence Backend" cmd /k "cd /d %~dp0backend && python app.py"

REM Wait for the server to start
echo Waiting for server to initialize...
echo.
ping localhost -n 9 >nul

REM Open the frontend in the default browser
echo Opening browser to http://localhost:5001...
echo.
start "" "http://localhost:5001"

echo.
echo ================================================
echo          DEMO IS NOW RUNNING!
echo ================================================
echo.
echo ^>^> Backend Server: Check the "Consumer Intelligence Backend" window
echo ^>^> Frontend URL:   http://localhost:5001
echo ^>^> API Endpoint:   http://localhost:5001/api
echo.
echo ================================================
echo.
echo KEEP THIS WINDOW OPEN!
echo.
echo When you're done with the demo:
echo   1. Close the browser
echo   2. Press any key here to stop the backend server
echo.
pause >nul

REM Kill the Flask server when user presses a key
echo.
echo Stopping backend server...
taskkill /FI "WindowTitle eq Consumer Intelligence Backend*" /F >nul 2>&1
echo.
echo Demo stopped. You can close this window now.
echo.
timeout /t 3 /nobreak >nul

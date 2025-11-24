@echo off
echo Starting KakaoTalk Gemini Bot...
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Check if .env exists
if not exist .env (
    echo ERROR: .env file not found!
    echo Please run setup.bat first
    pause
    exit /b 1
)

REM Run the application
echo Starting server on http://localhost:5000
python src\app.py

pause

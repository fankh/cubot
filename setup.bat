@echo off
echo ========================================
echo KakaoTalk Gemini Token Bot Setup
echo ========================================
echo.

REM Check Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.10+ from https://www.python.org/
    pause
    exit /b 1
)

REM Create virtual environment if not exists
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install packages individually for better error handling
echo.
echo Installing packages...
echo.

echo [1/8] Installing Flask...
pip install flask==3.0.0 flask-cors==4.0.0

echo [2/8] Installing Google Gemini AI...
pip install google-generativeai==0.3.2

echo [3/8] Installing Database (SQLite)...
pip install sqlalchemy==1.4.46

echo [4/8] Installing HTTP tools...
pip install requests urllib3

echo [5/8] Installing utilities...
pip install python-dotenv

echo [6/8] Installing JSON tools...
pip install jsonschema python-json-logger

echo [7/8] Installing testing tools...
pip install pytest pytest-asyncio pytest-mock

echo [8/8] Installing deployment tools...
pip install gunicorn

REM Create .env file if not exists
if not exist .env (
    echo.
    echo Creating .env file from template...
    copy .env.template .env
    echo.
    echo IMPORTANT: Edit .env file with your Gemini API key!
    notepad .env
)

REM Create logs directory
if not exist logs mkdir logs

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Make sure you added your GEMINI_API_KEY in .env
echo 2. Run the bot: python src\app.py
echo 3. Configure KakaoTalk webhook URL: http://your-server:5000/webhook
echo.
pause

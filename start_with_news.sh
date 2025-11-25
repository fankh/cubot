#!/bin/bash
# Quick start script for KakaoTalk Bot with News Scheduler

echo "=========================================="
echo "  Starting KakaoTalk Bot with News"
echo "=========================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Error: Virtual environment not found!"
    echo "Please run: python3 -m venv venv"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "Warning: .env file not found!"
    echo "Creating from template..."
    cp .env.template .env
    echo "Please edit .env and add your API keys"
    exit 1
fi

# Check for required environment variables
if ! grep -q "KAKAO_REST_API_KEY=your_rest_api_key_here" .env; then
    echo "✓ KakaoTalk API key configured"
else
    echo "⚠ Warning: KakaoTalk API key not configured in .env"
fi

# Check if dependencies are installed
echo "Checking dependencies..."
if ! python -c "import feedparser" 2>/dev/null; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

echo ""
echo "Starting application..."
echo "News collection scheduled for: 08:00 KST"
echo "News distribution scheduled for: 10:30 KST"
echo ""
echo "Press Ctrl+C to stop"
echo "=========================================="
echo ""

# Start the application
python src/app_with_news.py

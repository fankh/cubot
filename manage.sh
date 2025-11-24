#!/bin/bash

# KakaoTalk Bot Management Script
# Usage: ./manage.sh [start|stop|restart|status|logs|test]

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
SERVICE_NAME="kakaobot"

case "$1" in
    start)
        echo "Starting KakaoTalk Bot..."
        sudo systemctl start $SERVICE_NAME
        sleep 2
        sudo systemctl status $SERVICE_NAME --no-pager
        ;;
    
    stop)
        echo "Stopping KakaoTalk Bot..."
        sudo systemctl stop $SERVICE_NAME
        ;;
    
    restart)
        echo "Restarting KakaoTalk Bot..."
        sudo systemctl restart $SERVICE_NAME
        sleep 2
        sudo systemctl status $SERVICE_NAME --no-pager
        ;;
    
    status)
        sudo systemctl status $SERVICE_NAME
        ;;
    
    logs)
        echo "Showing recent logs (Ctrl+C to exit)..."
        sudo journalctl -u $SERVICE_NAME -f
        ;;
    
    test)
        echo "Testing bot..."
        curl -s http://localhost:5000/ | python -m json.tool
        echo ""
        echo "Testing webhook..."
        curl -s -X POST http://localhost:5000/webhook \
            -H "Content-Type: application/json" \
            -d '{"userRequest":{"user":{"id":"test"},"utterance":"Hello"}}' \
            | python -m json.tool
        ;;
    
    enable)
        echo "Enabling bot to start on boot..."
        sudo systemctl enable $SERVICE_NAME
        ;;
    
    disable)
        echo "Disabling bot from starting on boot..."
        sudo systemctl disable $SERVICE_NAME
        ;;
    
    update)
        echo "Updating bot code and restarting..."
        cd $SCRIPT_DIR
        git pull
        source venv/bin/activate
        pip install -r requirements.txt
        sudo systemctl restart $SERVICE_NAME
        ;;
    
    *)
        echo "Usage: $0 {start|stop|restart|status|logs|test|enable|disable|update}"
        exit 1
        ;;
esac

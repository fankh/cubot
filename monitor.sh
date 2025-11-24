#!/bin/bash

# Real-time monitoring dashboard
watch -n 2 '
echo "======================================"
echo "KakaoTalk Bot Monitor - $(date)"
echo "======================================"
echo ""
echo "SERVICE STATUS:"
systemctl is-active kakaobot
echo ""
echo "MEMORY USAGE:"
ps aux | grep "python.*app.py" | grep -v grep | awk "{print \$4 \"% memory\"}"
echo ""
echo "CPU USAGE:"
ps aux | grep "python.*app.py" | grep -v grep | awk "{print \$3 \"% CPU\"}"
echo ""
echo "DATABASE SIZE:"
du -h /opt/kakao-gpt-token-bot/kakaobot.db 2>/dev/null || echo "No database yet"
echo ""
echo "LAST 5 REQUESTS:"
tail -5 /opt/kakao-gpt-token-bot/logs/kakaobot.log | grep "Webhook received"
echo ""
echo "ERROR COUNT (last hour):"
grep -c ERROR /opt/kakao-gpt-token-bot/logs/kakaobot_error.log 2>/dev/null || echo "0"
'

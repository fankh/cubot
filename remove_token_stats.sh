#!/bin/bash

echo "Removing token statistics from bot responses..."

# Backup current handler
cp src/handlers/kakao_handler.py src/handlers/kakao_handler.py.backup

# Create new handler without token stats
cat > src/handlers/kakao_handler.py << 'HANDLER'
"""
KakaoTalk i Open Builder Handler
Formats responses for KakaoTalk chatbot (without token statistics)
"""

import json
import logging

logger = logging.getLogger(__name__)

class KakaoHandler:
    def __init__(self):
        self.version = "2.0"
    
    def format_response(self, message, input_tokens, output_tokens, total_tokens):
        """Format response for KakaoTalk i Open Builder"""
        # Log tokens internally but don't display them
        logger.debug(f"Tokens - Input: {input_tokens}, Output: {output_tokens}, Total: {total_tokens}")
        
        response = {
            "version": self.version,
            "template": {
                "outputs": [
                    {
                        "simpleText": {
                            "text": message
                        }
                    }
                ],
                "quickReplies": [
                    {
                        "label": "New Question",
                        "action": "message",
                        "messageText": "New question"
                    },
                    {
                        "label": "Help",
                        "action": "message",
                        "messageText": "/help"
                    }
                ]
            }
        }
        
        return response
    
    def format_error_response(self, error_message):
        """Format error response"""
        return {
            "version": self.version,
            "template": {
                "outputs": [
                    {
                        "simpleText": {
                            "text": f"Error: {error_message}\n\nPlease try again later."
                        }
                    }
                ]
            }
        }
HANDLER

echo "Handler updated successfully!"

# Restart the bot
if systemctl is-active --quiet kakaobot; then
    echo "Restarting kakaobot service..."
    sudo systemctl restart kakaobot
    echo "Service restarted!"
else
    echo "Bot is not running as a service. Please restart manually."
fi

echo "Done! Token statistics have been removed from responses."

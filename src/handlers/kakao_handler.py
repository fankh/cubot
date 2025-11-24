"""
KakaoTalk i Open Builder Handler
Formats responses for KakaoTalk chatbot
"""

import json
import logging

logger = logging.getLogger(__name__)

class KakaoHandler:
    def __init__(self):
        self.version = "2.0"
    
    def format_response(self, message, input_tokens, output_tokens, total_tokens):
        """Format response for KakaoTalk i Open Builder"""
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
                ]
            }
        }
        
        return response
    
    def format_simple_response(self, message):
        """Format simple response without any extras"""
        return {
            "version": self.version,
            "template": {
                "outputs": [
                    {
                        "simpleText": {
                            "text": message
                        }
                    }
                ]
            }
        }
    
    def format_error_response(self, error_message):
        """Format error response"""
        return {
            "version": self.version,
            "template": {
                "outputs": [
                    {
                        "simpleText": {
                            "text": f"오류가 발생했습니다: {error_message}\n\n잠시 후 다시 시도해주세요."
                        }
                    }
                ]
            }
        }

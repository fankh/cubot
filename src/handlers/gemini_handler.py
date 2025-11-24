"""
Google Gemini Handler using REST API
Compatible with Python 3.6+
Updated for new Gemini API
"""

import os
import json
import requests
import logging

logger = logging.getLogger(__name__)

class GeminiHandler:
    def __init__(self):
        self.api_key = os.getenv('GEMINI_API_KEY')
        # Try different model names - use a known working model as default
        self.model_name = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash')
        
        if not self.api_key:
            logger.warning("GEMINI_API_KEY not found in environment variables")
        
        # Updated API endpoint
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"
    
    def get_response(self, user_message):
        """
        Get response from Gemini using REST API
        Returns: (response_text, output_token_count)
        """
        if not self.api_key:
            return "Please set GEMINI_API_KEY in .env file", 0
            
        try:
            # Construct API URL
            url = "{}/{}:generateContent?key={}".format(
                self.base_url,
                self.model_name,
                self.api_key
            )
            
            payload = {
                "system_instruction": {
                    "parts": [{
                        "text": "You are a helpful assistant for a KakaoTalk chatbot. Always respond in Korean. Keep your responses CONCISE and TO THE POINT - aim for 2-3 sentences maximum unless more detail is specifically requested. Be friendly but brief."
                    }]
                },
                "contents": [{
                    "parts": [{
                        "text": user_message
                    }]
                }],
                "generationConfig": {
                    "temperature": 0.7,
                    "topK": 40,
                    "topP": 0.95,
                    "maxOutputTokens": 512,
                }
            }
            
            headers = {"Content-Type": "application/json"}
            response = requests.post(url, json=payload, headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                logger.debug("Gemini API response: {}".format(json.dumps(result, ensure_ascii=False)))

                if 'candidates' in result and len(result['candidates']) > 0:
                    candidate = result['candidates'][0]
                    finish_reason = candidate.get('finishReason', '')

                    if 'content' in candidate and 'parts' in candidate['content'] and len(candidate['content']['parts']) > 0:
                        response_text = candidate['content']['parts'][0]['text']
                    elif finish_reason == 'MAX_TOKENS':
                        logger.warning("Response hit MAX_TOKENS limit, increase maxOutputTokens")
                        response_text = "응답이 너무 길어 생성을 완료하지 못했습니다. 더 간단한 질문으로 다시 시도해주세요."
                        output_tokens = 0
                        return response_text, output_tokens
                    else:
                        logger.error("Unexpected response structure: {}".format(json.dumps(candidate, ensure_ascii=False)))
                        response_text = "No response generated."
                else:
                    logger.error("No candidates in response: {}".format(json.dumps(result, ensure_ascii=False)))
                    response_text = "No response generated."
            elif response.status_code == 404:
                # Try alternative model names
                logger.error("Model not found, trying alternative models")
                return self._try_alternative_models(user_message)
            else:
                logger.error("API Error {}: {}".format(response.status_code, response.text))
                response_text = "API Error: {}".format(response.status_code)
            
            # Estimate tokens (1.2 tokens per word average)
            output_tokens = int(len(response_text.split()) * 1.2)
            return response_text, output_tokens
            
        except Exception as e:
            logger.error("Gemini API error: {}".format(str(e)))
            return "Error: {}".format(str(e)), 0
    
    def _try_alternative_models(self, user_message):
        """Try alternative model names if the default fails"""
        alternative_models = [
            "gemini-2.0-flash",
            "gemini-2.0-flash-001",
            "gemini-flash-latest",
            "gemini-pro-latest"
        ]
        
        for model in alternative_models:
            try:
                url = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent?key={}".format(
                    model,
                    self.api_key
                )
                
                payload = {
                    "contents": [{
                        "parts": [{
                            "text": user_message
                        }]
                    }]
                }
                
                response = requests.post(url, json=payload)
                
                if response.status_code == 200:
                    result = response.json()
                    if 'candidates' in result:
                        logger.info("Working model found: {}".format(model))
                        # Update the model name for future use
                        self.model_name = model
                        response_text = result['candidates'][0]['content']['parts'][0]['text']
                        output_tokens = int(len(response_text.split()) * 1.2)
                        return response_text, output_tokens
            except:
                continue
        
        return "Could not find a working Gemini model. Please check API key and model availability.", 0
    
    def count_tokens(self, text):
        """Estimate token count"""
        return int(len(text.split()) * 1.2)

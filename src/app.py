"""
KakaoTalk Gemini Token Counter Bot
Only responds to messages starting with "!질문"
Shows help manual for other messages
"""

import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify
from dotenv import load_dotenv

# Import handlers
from handlers.kakao_handler import KakaoHandler
from handlers.gemini_handler import GeminiHandler
from utils.token_counter import TokenCounter
from utils.database_simple import Database

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
app.config['JSON_AS_ASCII'] = False

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO')),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize handlers
kakao_handler = KakaoHandler()
gemini_handler = GeminiHandler()
token_counter = TokenCounter()
db = Database()

# Help manual text
HELP_TEXT = """📖 사용 방법

명령어 목록:
- !질문 [내용] - AI에게 질문하기
- !도움말 - 이 도움말 보기
- !통계 - 나의 사용 통계 보기

사용 예시:
!질문 오늘 날씨 어때?
!질문 어디로 놀러가는게 좋을까?
!질문 맛있는 요리 레시피 추천해줘

💡 Tip: 질문은 반드시 '!질문'으로 시작해야 합니다."""

@app.route('/', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'KakaoTalk Gemini Token Bot',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/webhook', methods=['POST'])
def webhook():
    """
    Main webhook endpoint for KakaoTalk i Open Builder
    """
    try:
        # Parse incoming request
        body = request.get_json()
        logger.info("Received webhook: {}".format(json.dumps(body, ensure_ascii=False)))
        
        # Extract user message
        user_id = body.get('userRequest', {}).get('user', {}).get('id')
        user_message = body.get('userRequest', {}).get('utterance', '')
        
        # Handle !도움말 command
        if user_message.startswith('!도움말'):
            response = kakao_handler.format_simple_response(HELP_TEXT)
            return jsonify(response)
        
        # Handle !통계 command
        elif user_message.startswith('!통계'):
            stats = db.get_user_stats(user_id)
            stats_text = f"""📊 나의 사용 통계

총 질문 수: {stats.get('total_conversations', 0)}회
오늘 질문 수: {stats.get('today_conversations', 0)}회
첫 사용일: {stats.get('first_conversation', '없음')[:10] if stats.get('first_conversation') else '없음'}
마지막 사용: {stats.get('last_conversation', '없음')[:10] if stats.get('last_conversation') else '없음'}

더 많은 질문을 해보세요! 🚀"""
            
            response = kakao_handler.format_simple_response(stats_text)
            return jsonify(response)
        
        # Handle !질문 command
        elif user_message.startswith('!질문'):
            # Remove "!질문" prefix and strip whitespace
            actual_question = user_message[3:].strip()
            
            # Check if there's an actual question after the prefix
            if not actual_question:
                response = kakao_handler.format_simple_response(
                    "❓ 질문 내용을 입력해주세요.\n\n예시:\n!질문 오늘 날씨는 어때?\n!질문 파이썬 공부 방법 알려줘"
                )
                return jsonify(response)
            
            logger.info("Processing question from {}: {}".format(user_id, actual_question[:100]))
            
            # Count input tokens
            input_tokens = token_counter.count_tokens(actual_question)
            
            # Get response from Gemini
            response_text, output_tokens = gemini_handler.get_response(actual_question)

            # Check if response is an error
            if response_text.startswith("Error:") or response_text.startswith("API Error") or output_tokens == 0:
                # Return error response without storing in database
                error_msg = "죄송합니다. 응답을 생성하는 중 문제가 발생했습니다.\n잠시 후 다시 시도해주세요."
                response = kakao_handler.format_simple_response(error_msg)
                logger.warning("Gemini error: {}".format(response_text))
                logger.debug("Error response payload: {}".format(json.dumps(response, ensure_ascii=False)))
                return jsonify(response)

            # Store conversation
            db.store_conversation(
                user_id=user_id,
                user_message=actual_question,
                bot_response=response_text,
                input_tokens=input_tokens,
                output_tokens=output_tokens
            )

            # Format response for KakaoTalk
            response = kakao_handler.format_response(
                message=response_text,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens
            )

            logger.info("Response sent successfully")
            logger.debug("Response payload: {}".format(json.dumps(response, ensure_ascii=False)))
            return jsonify(response)
        
        else:
            # For any other message, show help manual
            response = kakao_handler.format_simple_response(HELP_TEXT)
            return jsonify(response)
        
    except Exception as e:
        logger.error("Error processing webhook: {}".format(str(e)))
        return jsonify(kakao_handler.format_error_response(str(e)))

@app.route('/stats/<user_id>', methods=['GET'])
def get_user_stats(user_id):
    """Get token usage statistics for a user"""
    try:
        stats = db.get_user_stats(user_id)
        return jsonify(stats)
    except Exception as e:
        logger.error("Error getting stats: {}".format(str(e)))
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    logger.info("Starting server on {}:{}".format(host, port))
    logger.info("Bot responds to: !질문, !도움말, !통계")
    app.run(host=host, port=port, debug=debug)

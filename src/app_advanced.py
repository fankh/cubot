"""
Advanced KakaoTalk Bot with Command System
"""

import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify
from dotenv import load_dotenv

from handlers.kakao_handler import KakaoHandler
from handlers.gemini_handler import GeminiHandler
from utils.token_counter import TokenCounter
from utils.database_simple import Database

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
app.config['JSON_AS_ASCII'] = False

logging.basicConfig(
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO')),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

kakao_handler = KakaoHandler()
gemini_handler = GeminiHandler()
token_counter = TokenCounter()
db = Database()

# Command definitions
COMMANDS = {
    '!질문': 'AI에게 질문하기',
    '!도움말': '사용 가능한 명령어 보기',
    '!통계': '나의 사용 통계 보기'
}

@app.route('/', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'service': 'KakaoTalk Gemini Token Bot',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/webhook', methods=['POST'])
def webhook():
    try:
        body = request.get_json()
        logger.info("Received webhook: {}".format(json.dumps(body, ensure_ascii=False)))
        
        user_id = body.get('userRequest', {}).get('user', {}).get('id')
        user_message = body.get('userRequest', {}).get('utterance', '')
        
        # Check for commands
        if user_message.startswith('!도움말'):
            help_text = "사용 가능한 명령어:\n\n"
            for cmd, desc in COMMANDS.items():
                help_text += f"{cmd} - {desc}\n"
            help_text += "\n예시: !질문 오늘 날씨 어때?"
            
            response = kakao_handler.format_simple_response(help_text)
            return jsonify(response)
        
        elif user_message.startswith('!통계'):
            stats = db.get_user_stats(user_id)
            stats_text = f"""📊 사용 통계
            
총 대화 수: {stats.get('total_conversations', 0)}
오늘 대화 수: {stats.get('today_conversations', 0)}
첫 대화: {stats.get('first_conversation', 'Never')[:10] if stats.get('first_conversation') else '없음'}
마지막 대화: {stats.get('last_conversation', 'Never')[:10] if stats.get('last_conversation') else '없음'}"""
            
            response = kakao_handler.format_simple_response(stats_text)
            return jsonify(response)
        
        elif user_message.startswith('!질문'):
            # Process question
            actual_question = user_message[3:].strip()
            
            if not actual_question:
                response = kakao_handler.format_simple_response(
                    "!질문 다음에 질문 내용을 입력해주세요.\n예: !질문 파이썬이 뭐야?"
                )
                return jsonify(response)
            
            # Get Gemini response
            input_tokens = token_counter.count_tokens(actual_question)
            response_text, output_tokens = gemini_handler.get_response(actual_question)
            
            # Store conversation
            db.store_conversation(
                user_id=user_id,
                user_message=actual_question,
                bot_response=response_text,
                input_tokens=input_tokens,
                output_tokens=output_tokens
            )
            
            response = kakao_handler.format_response(
                message=response_text,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens
            )
            return jsonify(response)
        
        else:
            # Not a recognized command
            response = kakao_handler.format_simple_response(
                "명령어를 사용해주세요.\n\n!도움말 - 사용법 보기\n!질문 [내용] - AI에게 질문하기"
            )
            return jsonify(response)
        
    except Exception as e:
        logger.error("Error processing webhook: {}".format(str(e)))
        return jsonify(kakao_handler.format_error_response(str(e)))

if __name__ == '__main__':
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    logger.info("Starting server on {}:{}".format(host, port))
    logger.info("Commands: {}".format(', '.join(COMMANDS.keys())))
    app.run(host=host, port=port, debug=debug)

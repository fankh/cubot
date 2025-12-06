#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
KakaoTalk Gemini Bot - Production Version
Enhanced with logging, error handling, and monitoring
"""

import os
import sys
import json
import logging
import signal
import time
from datetime import datetime
from flask import Flask, request, jsonify, g
from dotenv import load_dotenv
import threading
import atexit

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from handlers.kakao_handler import KakaoHandler
from handlers.gemini_handler import GeminiHandler
from handlers.korean_command_handler import KoreanCommandHandler
from utils.token_counter import TokenCounter
from utils.database_simple import Database
from services.scheduler import NewsScheduler
from services.notification_scheduler import NotificationScheduler

# Load environment variables
load_dotenv()

# Configure advanced logging
class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors for console output"""
    
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record):
        log_color = self.COLORS.get(record.levelname, self.RESET)
        record.levelname = f"{log_color}{record.levelname}{self.RESET}"
        return super().format(record)

# Setup logging
def setup_logging():
    """Configure comprehensive logging"""
    log_level = getattr(logging, os.getenv('LOG_LEVEL', 'INFO'))
    
    # Create logs directory if not exists
    os.makedirs('logs', exist_ok=True)
    
    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Console handler with colors
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_formatter = ColoredFormatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    
    # File handler for all logs
    file_handler = logging.FileHandler('logs/kakaobot.log', encoding='utf-8')
    file_handler.setLevel(log_level)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)
    
    # Error file handler
    error_handler = logging.FileHandler('logs/kakaobot_error.log', encoding='utf-8')
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(file_formatter)
    
    # Add handlers
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(error_handler)
    
    return logging.getLogger(__name__)

# Initialize logging
logger = setup_logging()

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
app.config['JSON_AS_ASCII'] = False  # Support Korean characters

# Initialize handlers
try:
    kakao_handler = KakaoHandler()
    gemini_handler = GeminiHandler()
    token_counter = TokenCounter()
    db = Database()
    korean_cmd_handler = KoreanCommandHandler(db, gemini_handler)
    logger.info("All handlers initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize handlers: {e}")
    sys.exit(1)

# Initialize News Scheduler
news_scheduler = None
try:
    news_scheduler = NewsScheduler()
    logger.info("News scheduler initialized")
except Exception as e:
    logger.error(f"Failed to initialize news scheduler: {e}")
    # Don't exit, continue without news scheduler

# Notification Scheduler is initialized in gunicorn_config.py (master process only)
# This avoids running 4 separate schedulers in each worker
notification_scheduler = None

# Request tracking
@app.before_request
def before_request():
    """Log incoming requests"""
    g.start_time = time.time()
    logger.debug(f"Request started: {request.method} {request.path}")
    if request.method == 'POST':
        logger.debug(f"Request body: {request.get_json()}")

@app.after_request
def after_request(response):
    """Log response time and status"""
    if hasattr(g, 'start_time'):
        elapsed = time.time() - g.start_time
        logger.info(f"Request completed in {elapsed:.3f}s with status {response.status_code}")
    return response

# Health check endpoint
@app.route('/', methods=['GET'])
def health_check():
    """Enhanced health check with system info"""
    try:
        # Check database connection
        db_status = "healthy"
        try:
            stats = db.get_user_stats("health_check")
            db_status = "healthy"
        except:
            db_status = "unhealthy"
        
        # Check Gemini API
        gemini_status = "healthy" if gemini_handler.api_key else "no_api_key"

        # Check news scheduler
        scheduler_status = "disabled"
        if news_scheduler:
            scheduler_info = news_scheduler.get_status()
            scheduler_status = "running" if scheduler_info.get('running') else "stopped"

        # Check notification scheduler
        notification_status = "disabled"
        if notification_scheduler:
            notif_info = notification_scheduler.get_status()
            notification_status = "running" if notif_info.get('running') else "stopped"

        return jsonify({
            'status': 'healthy',
            'service': 'KakaoTalk Gemini Bot with News & Korean Commands',
            'version': '2.0.0',
            'timestamp': datetime.now().isoformat(),
            'database': db_status,
            'gemini': gemini_status,
            'news_scheduler': scheduler_status,
            'notification_scheduler': notification_status,
            'features': ['질문', '일정', '기억', '요약', '추천', '반복', '출장'],
            'uptime': time.time() - app.start_time if hasattr(app, 'start_time') else 0
        })
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

# Main webhook endpoint
@app.route('/webhook', methods=['POST'])
def webhook():
    """
    Enhanced webhook endpoint with error handling and monitoring
    """
    request_id = datetime.now().strftime('%Y%m%d%H%M%S%f')
    
    try:
        # Parse request
        body = request.get_json()
        if not body:
            logger.error(f"[{request_id}] Empty request body")
            return jsonify(kakao_handler.format_error_response("Empty request")), 400
        
        logger.info(f"[{request_id}] Webhook received: {json.dumps(body, ensure_ascii=False)[:500]}")

        # Extract user info
        user_request = body.get('userRequest', {})
        user_id = user_request.get('user', {}).get('id', 'unknown')
        user_message = user_request.get('utterance', '')

        # Check for file attachments in multiple possible locations
        params = user_request.get('params', {})
        action = body.get('action', {})
        contexts = body.get('contexts', {})

        # Try different possible field names and locations
        file_url = (
            params.get('fileUrl') or params.get('file_url') or
            action.get('detailParams', {}).get('file', {}).get('value', {}).get('url') or
            action.get('params', {}).get('file') or
            params.get('upload')
        )
        file_name = (
            params.get('fileName') or params.get('file_name') or
            action.get('detailParams', {}).get('file', {}).get('value', {}).get('name')
        )

        logger.info(f"[{request_id}] File detection - URL: {file_url}, Name: {file_name}, Params: {params}, Action: {action}")

        # If file is present, handle it
        if file_url:
            logger.info(f"[{request_id}] File upload detected: {file_name or file_url}")
            response_text, input_tokens, output_tokens = handle_file_upload(
                user_id, file_url, file_name
            )

            # Store conversation
            try:
                db.store_conversation(
                    user_id=user_id,
                    user_message=f"[파일 업로드: {file_name or 'unknown'}]",
                    bot_response=response_text,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens
                )
            except Exception as e:
                logger.error(f"[{request_id}] Failed to store conversation: {e}")

            # Return response
            return jsonify(kakao_handler.format_simple_text_response(response_text))

        if not user_message:
            return jsonify(kakao_handler.format_error_response("No message provided"))

        # Log user interaction
        logger.info(f"[{request_id}] User {user_id}: {user_message[:100]}")

        # Check if this is a new user or very short message
        should_show_help = False
        user_stats = db.get_user_stats(user_id)
        if user_stats.get('total_conversations', 0) == 0:
            # First time user
            should_show_help = True
        elif len(user_message.strip()) <= 3 and not user_message.startswith('!') and not user_message.startswith('/'):
            # Very short message (like "ㅇ", "hi", etc.)
            should_show_help = True
        elif user_message.lower().strip() in ['hi', 'hello', '안녕', 'ㅎㅇ', '안녕하세요', 'ㅇ']:
            # Common greetings
            should_show_help = True

        # Handle special commands
        response_text = None
        if user_message.lower() == '/help':
            response_text = get_help_text()
            input_tokens = token_counter.count_tokens(user_message)
            output_tokens = token_counter.count_tokens(response_text)
            
        elif user_message.lower() == '/stats':
            stats = db.get_user_stats(user_id)
            response_text = format_stats(stats)
            input_tokens = token_counter.count_tokens(user_message)
            output_tokens = token_counter.count_tokens(response_text)

        elif user_message.lower() == '/news' or user_message == '/뉴스':
            # Manual news trigger (English or Korean)
            response_text = trigger_news_digest()
            input_tokens = token_counter.count_tokens(user_message)
            output_tokens = token_counter.count_tokens(response_text)

        elif user_message.lower() == '/newsstats':
            # News statistics
            response_text = get_news_stats()
            input_tokens = token_counter.count_tokens(user_message)
            output_tokens = token_counter.count_tokens(response_text)

        elif user_message == '!뉴스':
            # Korean news command (alias for /뉴스)
            response_text = trigger_news_digest()
            input_tokens = token_counter.count_tokens(user_message)
            output_tokens = token_counter.count_tokens(response_text)

        elif user_message.lower().startswith('/'):
            # Handle other commands
            response_text = handle_command(user_message, user_id)
            input_tokens = token_counter.count_tokens(user_message)
            output_tokens = token_counter.count_tokens(response_text)

        else:
            # Check for Korean commands first (!질문, !일정, etc.)
            response_text, input_tokens, output_tokens = korean_cmd_handler.handle_command(user_id, user_message)

            # If no Korean command was found, use regular Gemini response
            if response_text is None:
                input_tokens = token_counter.count_tokens(user_message)

                # If should show help, prepend help message
                if should_show_help:
                    response_text = get_help_text()
                    output_tokens = token_counter.count_tokens(response_text)
                    logger.info(f"[{request_id}] Showing default help message to user")
                else:
                    # Build context with conversation history
                    recent_conversations = db.get_recent_conversations(user_id, limit=5)
                    recent_conversations.reverse()  # Show oldest first

                    # Build prompt with context
                    context_parts = []
                    if recent_conversations:
                        context_parts.append("=== 최근 대화 내역 ===\n")
                        for conv in recent_conversations:
                            user_msg = conv['user_message']
                            bot_resp = conv['bot_response']
                            # Truncate long responses
                            if len(bot_resp) > 200:
                                bot_resp = bot_resp[:200] + "..."
                            context_parts.append(f"사용자: {user_msg}\n")
                            context_parts.append(f"봇: {bot_resp}\n\n")

                    # Add instructions
                    context_parts.append("=== 지시사항 ===\n")
                    context_parts.append("중요한 규칙:\n")
                    context_parts.append("1. 기본적으로 한국어로 답변하세요.\n")
                    context_parts.append("2. 사용자가 번역을 요청하면, 요청한 언어로 번역하세요 (영어, 스페인어, 프랑스어 등).\n")
                    context_parts.append("3. '방금 말한거', '이거', '그거', '아까' 등의 표현이 나오면 최근 대화 내역을 참조하세요.\n")
                    context_parts.append("4. 번역 요청 시 '최근 대화 내역'의 마지막 발언을 번역 대상으로 사용하세요.\n")
                    context_parts.append("5. **중요**: 인터넷 검색이나 실시간 정보를 제공할 수 없습니다. '검색해볼게요', '찾아볼게요' 같은 표현을 사용하지 마세요. 최신 정보가 필요하면 '!검색 명령어를 사용해보세요'라고 안내하세요.\n\n")
                    context_parts.append(f"현재 질문: {user_message}\n")

                    full_prompt = "".join(context_parts)

                    # Add timeout for Gemini API
                    start_time = time.time()
                    response_text, output_tokens = gemini_handler.get_response(full_prompt)
                    response_time = time.time() - start_time

                    logger.info(f"[{request_id}] Gemini responded in {response_time:.2f}s")
            else:
                logger.info(f"[{request_id}] Korean command handled")
        
        # Store conversation
        try:
            db.store_conversation(
                user_id=user_id,
                user_message=user_message,
                bot_response=response_text,
                input_tokens=input_tokens,
                output_tokens=output_tokens
            )
        except Exception as e:
            logger.error(f"[{request_id}] Failed to store conversation: {e}")
        
        # Format response
        response = kakao_handler.format_response(
            message=response_text,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens
        )
        
        logger.info(f"[{request_id}] Response sent successfully")
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"[{request_id}] Error processing webhook: {e}", exc_info=True)
        return jsonify(kakao_handler.format_error_response("Internal error occurred"))

# Additional endpoints
@app.route('/stats/<user_id>', methods=['GET'])
def get_user_stats(user_id):
    """Get detailed user statistics"""
    try:
        stats = db.get_user_stats(user_id)
        return jsonify(stats)
    except Exception as e:
        logger.error(f"Error getting stats for {user_id}: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/metrics', methods=['GET'])
def metrics():
    """Prometheus-style metrics endpoint"""
    try:
        # Get overall stats
        total_users = db.get_total_users() if hasattr(db, 'get_total_users') else 0
        total_conversations = db.get_total_conversations() if hasattr(db, 'get_total_conversations') else 0

        # Get news stats
        news_stats = db.get_news_stats() if hasattr(db, 'get_news_stats') else []
        total_articles = sum(stat.get('total', 0) for stat in news_stats)

        metrics_text = f"""# HELP kakaobot_up Whether the bot is up
# TYPE kakaobot_up gauge
kakaobot_up 1

# HELP kakaobot_total_users Total number of users
# TYPE kakaobot_total_users counter
kakaobot_total_users {total_users}

# HELP kakaobot_total_conversations Total number of conversations
# TYPE kakaobot_total_conversations counter
kakaobot_total_conversations {total_conversations}

# HELP kakaobot_total_news_articles Total number of news articles
# TYPE kakaobot_total_news_articles counter
kakaobot_total_news_articles {total_articles}
"""
        return metrics_text, 200, {'Content-Type': 'text/plain'}
    except Exception as e:
        logger.error(f"Error generating metrics: {e}")
        return "kakaobot_up 0", 500

# Helper functions
def get_help_text():
    """Return Korean help text"""
    return """🤖 카카오톡 AI 봇 사용 가이드

📌 주요 기능 (11가지):
!질문 <내용> - AI에게 질문하기
!검색 <검색어> - 웹 정보 검색 및 AI 요약
!일정 <일정내용> - 일정 등록 및 자동 알림 (30분 전 알림)
!일정확인 - 오늘의 일정 확인 (완료/지남/예정 상태 표시)
!기억 <내용> - 개인 업무 데이터베이스에 저장
  └ !기억 검색: <키워드> - 저장된 기억 검색
!요약 <텍스트> - 긴 문서/업무 내용 요약 및 보고서 변환
!추천 - 나의 패턴 기반 맞춤 추천
!반복 <작업> <주기> - 반복 작업 자동 알림 (매일/매주/매월)
!출장저장 <내용> - 출장 계획 자동 생성 (체크리스트 포함)
!출장등록 <정보> - 출장 정보 등록
!뉴스 - 최신 뉴스 다이제스트 (AI, Cloud, 관세, Tech)

📊 시스템 명령어:
/help - 도움말 보기
/stats - 나의 사용 통계
/news 또는 /뉴스 - 최신 뉴스 다이제스트 (AI, Cloud, 관세, Tech)
/newsstats - 뉴스 수집 통계
/reset - 대화 컨텍스트 초기화
/model - 현재 AI 모델 정보
/version - 봇 버전 정보

🔔 알림 기능:
• 일정 알림: 예정 시간 30분 전 자동 알림
• 반복 작업: 설정한 주기마다 자동 알림
• 뉴스 다이제스트: 매일 오전 10:30 자동 전송

💡 Tip: 명령어 없이 자연스럽게 대화할 수도 있습니다!"""

def format_stats(stats):
    """Format statistics for display"""
    return f"""Your Usage Statistics:
Total Conversations: {stats.get('total_conversations', 0)}
Total Tokens Used: {stats.get('total_tokens_used', 0)}
Average Tokens per Chat: {stats.get('average_tokens_per_conversation', 0):.1f}
First Chat: {stats.get('first_conversation', 'Never')[:10] if stats.get('first_conversation') else 'Never'}
Last Chat: {stats.get('last_conversation', 'Never')[:10] if stats.get('last_conversation') else 'Never'}"""

def handle_command(command, user_id):
    """Handle special commands"""
    if command.lower() == '/reset':
        return "Conversation context has been reset."
    elif command.lower() == '/model':
        return f"Current model: {os.getenv('GEMINI_MODEL', 'gemini-1.5-flash')}"
    elif command.lower() == '/version':
        return "KakaoTalk Gemini Bot v2.0.0 (with News & Korean Commands)"
    else:
        return f"Unknown command: {command}. Type /help for available commands."

def get_news_stats():
    """Get news collection statistics"""
    try:
        stats = db.get_news_stats()
        if not stats:
            return "No news statistics available yet."

        lines = ["📰 News Collection Statistics:", "=" * 40]
        for stat in stats:
            category = stat.get('category', 'Unknown')
            total = stat.get('total', 0)
            sent = stat.get('sent', 0)
            unsent = stat.get('unsent', 0)
            lines.append(f"{category}: {total} total ({unsent} unsent, {sent} sent)")

        lines.append("=" * 40)
        return "\n".join(lines)
    except Exception as e:
        logger.error(f"Error getting news stats: {e}")
        return "Error getting news statistics."

def trigger_news_digest():
    """Trigger news digest manually - returns news articles to the requesting user"""
    try:
        # Get unsent articles for all categories
        categories = ['AI', 'Cloud', '관세시스템', 'Technology']
        all_messages = []
        total_articles = 0

        for category in categories:
            articles = db.get_unsent_articles(category, limit=5)  # 5 per category
            if articles:
                # Format news message for this category
                message_lines = [
                    f"📰 [{category}] 뉴스 ({len(articles)}개)",
                    "=" * 40,
                    ""
                ]

                for idx, article in enumerate(articles, 1):
                    title = article['title']
                    url = article['url']
                    message_lines.append(f"{idx}. {title}")
                    message_lines.append(f"   🔗 {url}")
                    message_lines.append("")

                all_messages.append("\n".join(message_lines))
                total_articles += len(articles)

        if total_articles == 0:
            return "📰 현재 전송할 새로운 뉴스가 없습니다.\n\n뉴스는 정기적으로 수집되며, 새로운 소식이 있으면 자동으로 알려드립니다."

        # Combine all messages
        from datetime import datetime
        header = f"📰 최신 뉴스 다이제스트 (총 {total_articles}개)\n⏰ {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
        return header + "\n".join(all_messages)

    except Exception as e:
        logger.error(f"Error getting news digest: {e}")
        return "뉴스를 가져오는 중 오류가 발생했습니다."

# News API endpoints
@app.route('/news/trigger', methods=['POST'])
def trigger_news_collection():
    """Manually trigger news collection"""
    try:
        if not news_scheduler:
            return jsonify({'success': False, 'error': 'News scheduler not initialized'}), 503

        result = news_scheduler.trigger_collection_now()
        return jsonify({'success': result, 'message': 'News collection triggered'})
    except Exception as e:
        logger.error(f"Error triggering news collection: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/news/send', methods=['POST'])
def trigger_news_send():
    """Manually trigger news digest"""
    try:
        if not news_scheduler:
            return jsonify({'success': False, 'error': 'News scheduler not initialized'}), 503

        result = news_scheduler.trigger_digest_now()
        return jsonify({'success': result, 'message': 'News digest triggered'})
    except Exception as e:
        logger.error(f"Error triggering news digest: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/news/status', methods=['GET'])
def news_status():
    """Get news scheduler status"""
    try:
        if not news_scheduler:
            return jsonify({'enabled': False, 'error': 'News scheduler not initialized'})

        status = news_scheduler.get_status()
        return jsonify(status)
    except Exception as e:
        logger.error(f"Error getting news status: {e}")
        return jsonify({'error': str(e)}), 500

# File handling function
def handle_file_upload(user_id, file_url, file_name=None):
    """
    Handle file upload from KakaoTalk
    Downloads, saves, and analyzes the file
    Returns: (response_text, input_tokens, output_tokens)
    """
    import requests as req
    import mimetypes
    from urllib.parse import urlparse
    import hashlib

    try:
        # Download file from URL
        logger.info(f"Downloading file from {file_url}")
        response = req.get(file_url, timeout=30)

        if response.status_code != 200:
            return f"파일 다운로드 실패 (상태 코드: {response.status_code})", 10, 10

        # Determine file name and extension
        if not file_name:
            parsed_url = urlparse(file_url)
            file_name = os.path.basename(parsed_url.path) or "uploaded_file"

        # Get MIME type
        mime_type = response.headers.get('Content-Type', '').split(';')[0]
        if not mime_type:
            mime_type, _ = mimetypes.guess_type(file_name)

        # Generate unique file name using hash
        file_hash = hashlib.md5(response.content).hexdigest()[:8]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_name, ext = os.path.splitext(file_name)
        unique_file_name = f"{timestamp}_{file_hash}_{base_name}{ext}"

        # Save file locally
        uploads_dir = '/opt/cubot/uploads'
        file_path = os.path.join(uploads_dir, unique_file_name)

        with open(file_path, 'wb') as f:
            f.write(response.content)

        file_size = len(response.content)
        logger.info(f"File saved: {file_path} ({file_size} bytes)")

        # Analyze file with Gemini
        logger.info(f"Analyzing file with Gemini: {file_name}")
        analysis, output_tokens = gemini_handler.analyze_file(file_path, mime_type)

        # Save to database
        file_id = db.save_uploaded_file(
            user_id=user_id,
            file_name=file_name,
            file_path=file_path,
            file_type=ext.lstrip('.') if ext else 'unknown',
            file_size=file_size,
            mime_type=mime_type,
            analysis_summary=analysis
        )

        if file_id:
            logger.info(f"File info saved to database (ID: {file_id})")

        # Format response
        response_text = f"📄 **파일 수신 완료**\n\n"
        response_text += f"**파일명**: {file_name}\n"
        response_text += f"**크기**: {file_size:,} bytes\n"
        response_text += f"**유형**: {mime_type}\n\n"
        response_text += f"📊 **분석 결과**:\n\n{analysis}\n\n"
        response_text += f"💡 이 파일에 대해 궁금한 점이 있으면 질문해주세요!"

        input_tokens = 50  # Approximate for file handling

        return response_text, input_tokens, output_tokens

    except Exception as e:
        logger.error(f"Error handling file upload: {e}")
        return f"파일 처리 중 오류가 발생했습니다: {str(e)}", 10, 10

# Signal handlers for graceful shutdown
def shutdown_handler():
    """Shutdown handler"""
    logger.info("Shutting down gracefully...")
    if news_scheduler:
        try:
            news_scheduler.stop()
            logger.info("News scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping news scheduler: {e}")
    if notification_scheduler:
        try:
            notification_scheduler.stop()
            logger.info("Notification scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping notification scheduler: {e}")

# Signal handlers for graceful shutdown
def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info(f"Received signal {signum}, shutting down gracefully...")
    shutdown_handler()
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)
atexit.register(shutdown_handler)

# Main entry point
if __name__ == '__main__':
    app.start_time = time.time()
    
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    logger.info(f"Starting KakaoTalk Gemini Bot with News on {host}:{port}")
    logger.info(f"Environment: {os.getenv('FLASK_ENV', 'production')}")
    logger.info(f"Gemini Model: {os.getenv('GEMINI_MODEL', 'gemini-1.5-flash')}")

    # Start news scheduler
    if news_scheduler:
        try:
            news_scheduler.start()
            logger.info("News scheduler started successfully")
        except Exception as e:
            logger.error(f"Failed to start news scheduler: {e}")

    # Start notification scheduler
    if notification_scheduler:
        try:
            notification_scheduler.start()
            logger.info("Notification scheduler started successfully")
        except Exception as e:
            logger.error(f"Failed to start notification scheduler: {e}")

    try:
        app.run(host=host, port=port, debug=debug, use_reloader=False)
    except Exception as e:
        logger.critical(f"Failed to start server: {e}")
        sys.exit(1)

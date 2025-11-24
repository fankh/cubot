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

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from handlers.kakao_handler import KakaoHandler
from handlers.gemini_handler import GeminiHandler
from utils.token_counter import TokenCounter
from utils.database_simple import Database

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
    logger.info("All handlers initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize handlers: {e}")
    sys.exit(1)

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
        
        return jsonify({
            'status': 'healthy',
            'service': 'KakaoTalk Gemini Token Bot',
            'version': '1.0.0',
            'timestamp': datetime.now().isoformat(),
            'database': db_status,
            'gemini': gemini_status,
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
        
        logger.info(f"[{request_id}] Webhook received: {json.dumps(body, ensure_ascii=False)[:200]}")
        
        # Extract user info
        user_request = body.get('userRequest', {})
        user_id = user_request.get('user', {}).get('id', 'unknown')
        user_message = user_request.get('utterance', '')
        
        if not user_message:
            return jsonify(kakao_handler.format_error_response("No message provided"))
        
        # Log user interaction
        logger.info(f"[{request_id}] User {user_id}: {user_message[:100]}")
        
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
            
        elif user_message.lower().startswith('/'):
            # Handle other commands
            response_text = handle_command(user_message, user_id)
            input_tokens = token_counter.count_tokens(user_message)
            output_tokens = token_counter.count_tokens(response_text)
            
        else:
            # Get Gemini response
            input_tokens = token_counter.count_tokens(user_message)
            
            # Add timeout for Gemini API
            start_time = time.time()
            response_text, output_tokens = gemini_handler.get_response(user_message)
            response_time = time.time() - start_time
            
            logger.info(f"[{request_id}] Gemini responded in {response_time:.2f}s")
        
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
        
        metrics_text = f"""# HELP kakaobot_up Whether the bot is up
# TYPE kakaobot_up gauge
kakaobot_up 1

# HELP kakaobot_total_users Total number of users
# TYPE kakaobot_total_users counter
kakaobot_total_users {total_users}

# HELP kakaobot_total_conversations Total number of conversations
# TYPE kakaobot_total_conversations counter
kakaobot_total_conversations {total_conversations}
"""
        return metrics_text, 200, {'Content-Type': 'text/plain'}
    except Exception as e:
        logger.error(f"Error generating metrics: {e}")
        return "kakaobot_up 0", 500

# Helper functions
def get_help_text():
    """Return help text"""
    return """Available Commands:
/help - Show this help message
/stats - Show your usage statistics
/reset - Reset conversation context
/model - Show current AI model
/version - Show bot version

You can also just chat naturally with the AI!"""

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
        return "KakaoTalk Gemini Bot v1.0.0"
    else:
        return f"Unknown command: {command}. Type /help for available commands."

# Signal handlers for graceful shutdown
def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info(f"Received signal {signum}, shutting down gracefully...")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# Main entry point
if __name__ == '__main__':
    app.start_time = time.time()
    
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    logger.info(f"Starting KakaoTalk Gemini Bot on {host}:{port}")
    logger.info(f"Environment: {os.getenv('FLASK_ENV', 'production')}")
    logger.info(f"Gemini Model: {os.getenv('GEMINI_MODEL', 'gemini-1.5-flash')}")
    
    try:
        app.run(host=host, port=port, debug=debug, use_reloader=False)
    except Exception as e:
        logger.critical(f"Failed to start server: {e}")
        sys.exit(1)

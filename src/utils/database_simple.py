"""
Enhanced Database Handler with Additional Features
"""

import os
import sqlite3
from datetime import datetime, timedelta
import logging
import threading
import json

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        """Initialize database connection with connection pooling"""
        self.db_path = os.getenv('DATABASE_PATH', 'kakaobot.db')
        self.local = threading.local()
        
        # Initialize database
        self._init_database()
        
        logger.info(f"Database initialized: {self.db_path}")
    
    def _init_database(self):
        """Initialize database schema"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Create conversations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                user_message TEXT NOT NULL,
                bot_response TEXT NOT NULL,
                input_tokens INTEGER NOT NULL,
                output_tokens INTEGER NOT NULL,
                total_tokens INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                response_time REAL DEFAULT 0
            )
        ''')
        
        # Create users table for user management
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                total_messages INTEGER DEFAULT 0,
                is_blocked BOOLEAN DEFAULT 0
            )
        ''')
        
        # Create indexes for performance
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_user_id
            ON conversations(user_id, created_at DESC)
        ''')

        # Create news_articles table for news scraping
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS news_articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                url TEXT NOT NULL UNIQUE,
                published_date TIMESTAMP,
                collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_sent BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create indexes for news articles
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_news_category
            ON news_articles(category, collected_at DESC)
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_news_sent
            ON news_articles(is_sent, collected_at DESC)
        ''')

        conn.commit()
    
    def _get_connection(self):
        """Get thread-local database connection"""
        if not hasattr(self.local, 'conn'):
            self.local.conn = sqlite3.connect(
                self.db_path, 
                check_same_thread=False,
                timeout=10.0
            )
            self.local.conn.row_factory = sqlite3.Row
        return self.local.conn
    
    def store_conversation(self, user_id, user_message, bot_response, 
                          input_tokens, output_tokens, response_time=0):
        """Store conversation with user tracking"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Store conversation
            cursor.execute('''
                INSERT INTO conversations 
                (user_id, user_message, bot_response, input_tokens, 
                 output_tokens, total_tokens, response_time)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, user_message, bot_response, input_tokens, 
                  output_tokens, input_tokens + output_tokens, response_time))
            
            # Update user info
            cursor.execute('''
                INSERT INTO users (user_id, total_messages)
                VALUES (?, 1)
                ON CONFLICT(user_id) DO UPDATE SET
                    last_seen = CURRENT_TIMESTAMP,
                    total_messages = total_messages + 1
            ''', (user_id,))
            
            conn.commit()
            logger.debug(f"Conversation stored for user {user_id}")
            
        except Exception as e:
            logger.error(f"Error storing conversation: {e}")
            conn.rollback()
    
    def get_user_stats(self, user_id):
        """Get comprehensive user statistics"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Get conversation stats
            cursor.execute('''
                SELECT 
                    COUNT(*) as count,
                    SUM(total_tokens) as total_tokens,
                    SUM(input_tokens) as input_tokens,
                    SUM(output_tokens) as output_tokens,
                    AVG(total_tokens) as avg_tokens,
                    MIN(created_at) as first_conv,
                    MAX(created_at) as last_conv,
                    AVG(response_time) as avg_response_time
                FROM conversations 
                WHERE user_id = ?
            ''', (user_id,))
            
            result = cursor.fetchone()
            
            # Get today's stats
            cursor.execute('''
                SELECT COUNT(*) as today_count,
                       SUM(total_tokens) as today_tokens
                FROM conversations 
                WHERE user_id = ? 
                AND date(created_at) = date('now')
            ''', (user_id,))
            
            today_result = cursor.fetchone()
            
            if result and result['count'] > 0:
                return {
                    'user_id': user_id,
                    'total_conversations': result['count'],
                    'total_tokens_used': result['total_tokens'] or 0,
                    'total_input_tokens': result['input_tokens'] or 0,
                    'total_output_tokens': result['output_tokens'] or 0,
                    'average_tokens_per_conversation': round(result['avg_tokens'] or 0, 2),
                    'average_response_time': round(result['avg_response_time'] or 0, 2),
                    'first_conversation': result['first_conv'],
                    'last_conversation': result['last_conv'],
                    'today_conversations': today_result['today_count'] or 0,
                    'today_tokens': today_result['today_tokens'] or 0
                }
            else:
                return {
                    'user_id': user_id,
                    'total_conversations': 0,
                    'total_tokens_used': 0,
                    'average_tokens_per_conversation': 0,
                    'first_conversation': None,
                    'last_conversation': None,
                    'today_conversations': 0,
                    'today_tokens': 0
                }
            
        except Exception as e:
            logger.error(f"Error getting user stats: {e}")
            return {'error': str(e)}
    
    def get_recent_conversations(self, user_id, limit=10):
        """Get recent conversations for a user"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM conversations 
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
            ''', (user_id, limit))
            
            return [dict(row) for row in cursor.fetchall()]
            
        except Exception as e:
            logger.error(f"Error getting recent conversations: {e}")
            return []
    
    def get_total_users(self):
        """Get total number of unique users"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(DISTINCT user_id) FROM conversations')
            return cursor.fetchone()[0]
        except:
            return 0
    
    def get_total_conversations(self):
        """Get total number of conversations"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM conversations')
            return cursor.fetchone()[0]
        except:
            return 0
    
    def cleanup_old_conversations(self, days=30):
        """Clean up old conversations"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cutoff_date = datetime.now() - timedelta(days=days)

            cursor.execute('''
                DELETE FROM conversations
                WHERE created_at < ?
            ''', (cutoff_date,))

            deleted = cursor.rowcount
            conn.commit()
            logger.info(f"Cleaned up {deleted} old conversations")
            return deleted
        except Exception as e:
            logger.error(f"Error cleaning up: {e}")
            return 0

    # News Article Management Methods

    def save_article(self, category, title, url, published_date=None):
        """Save a news article (duplicate URLs will be ignored)"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                INSERT OR IGNORE INTO news_articles
                (category, title, url, published_date)
                VALUES (?, ?, ?, ?)
            ''', (category, title, url, published_date))

            conn.commit()

            if cursor.rowcount > 0:
                logger.debug(f"Article saved: {title[:50]}... ({category})")
                return True
            else:
                logger.debug(f"Duplicate article skipped: {url}")
                return False

        except Exception as e:
            logger.error(f"Error saving article: {e}")
            conn.rollback()
            return False

    def get_unsent_articles(self, category, limit=10):
        """Get unsent articles for a category"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT id, category, title, url, published_date, collected_at
                FROM news_articles
                WHERE category = ? AND is_sent = 0
                ORDER BY collected_at DESC
                LIMIT ?
            ''', (category, limit))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting unsent articles: {e}")
            return []

    def mark_articles_as_sent(self, article_ids):
        """Mark articles as sent"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            placeholders = ','.join('?' * len(article_ids))
            cursor.execute(f'''
                UPDATE news_articles
                SET is_sent = 1
                WHERE id IN ({placeholders})
            ''', article_ids)

            conn.commit()
            logger.info(f"Marked {cursor.rowcount} articles as sent")
            return cursor.rowcount

        except Exception as e:
            logger.error(f"Error marking articles as sent: {e}")
            conn.rollback()
            return 0

    def get_all_users(self):
        """Get all user IDs from the users table"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT user_id
                FROM users
                WHERE is_blocked = 0
                ORDER BY last_seen DESC
            ''')

            return [row['user_id'] for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting all users: {e}")
            return []

    def get_news_stats(self):
        """Get statistics about news articles"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT
                    category,
                    COUNT(*) as total,
                    SUM(CASE WHEN is_sent = 1 THEN 1 ELSE 0 END) as sent,
                    SUM(CASE WHEN is_sent = 0 THEN 1 ELSE 0 END) as unsent
                FROM news_articles
                GROUP BY category
            ''')

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting news stats: {e}")
            return []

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

        # Create schedules table (일정)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                schedule_time TIMESTAMP NOT NULL,
                notification_time TIMESTAMP,
                is_notified BOOLEAN DEFAULT 0,
                is_completed BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_schedule_user_time
            ON schedules(user_id, schedule_time, is_notified)
        ''')

        # Create memories table (기억 - personal work database)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                tags TEXT,
                category TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_memory_user
            ON memories(user_id, created_at DESC)
        ''')

        # Create recurring_tasks table (반복)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS recurring_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                frequency TEXT NOT NULL,
                next_run TIMESTAMP NOT NULL,
                last_run TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_recurring_user_active
            ON recurring_tasks(user_id, is_active, next_run)
        ''')

        # Create business_trips table (출장)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS business_trips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                destination TEXT NOT NULL,
                purpose TEXT,
                start_date TIMESTAMP NOT NULL,
                end_date TIMESTAMP NOT NULL,
                budget REAL,
                notes TEXT,
                status TEXT DEFAULT 'planned',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_trip_user_date
            ON business_trips(user_id, start_date DESC)
        ''')

        # Create user_activity_log table (for recommendations - 추천)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                activity_type TEXT NOT NULL,
                activity_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_activity_user_type
            ON user_activity_log(user_id, activity_type, created_at DESC)
        ''')

        # Create uploaded_files table for file analysis
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS uploaded_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                file_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_type TEXT,
                file_size INTEGER,
                mime_type TEXT,
                analysis_summary TEXT,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_file_user_time
            ON uploaded_files(user_id, uploaded_at DESC)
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

    # Schedule Management Methods (일정)

    def add_schedule(self, user_id, title, description, schedule_time, notification_time=None):
        """Add a new schedule"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO schedules
                (user_id, title, description, schedule_time, notification_time)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, title, description, schedule_time, notification_time))

            conn.commit()
            logger.info(f"Schedule added for user {user_id}: {title}")
            return cursor.lastrowid

        except Exception as e:
            logger.error(f"Error adding schedule: {e}")
            conn.rollback()
            return None

    def get_upcoming_schedules(self, user_id, limit=10):
        """Get upcoming schedules for a user (future schedules only)"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT *
                FROM schedules
                WHERE user_id = ?
                AND is_completed = 0
                AND schedule_time >= datetime('now', 'localtime')
                ORDER BY schedule_time ASC
                LIMIT ?
            ''', (user_id, limit))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting schedules: {e}")
            return []

    def get_today_schedules(self, user_id):
        """Get all schedules for today for a specific user"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT *
                FROM schedules
                WHERE user_id = ?
                AND date(schedule_time) = date('now', 'localtime')
                ORDER BY schedule_time ASC
            ''', (user_id,))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting today's schedules: {e}")
            return []

    def get_pending_notifications(self):
        """Get schedules that need notification"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT *
                FROM schedules
                WHERE is_notified = 0
                AND is_completed = 0
                AND notification_time <= datetime('now', 'localtime')
            ''')

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting pending notifications: {e}")
            return []

    def mark_schedule_notified(self, schedule_id):
        """Mark a schedule as notified"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                UPDATE schedules
                SET is_notified = 1
                WHERE id = ?
            ''', (schedule_id,))

            conn.commit()
            return True

        except Exception as e:
            logger.error(f"Error marking schedule notified: {e}")
            conn.rollback()
            return False

    # Memory Management Methods (기억)

    def add_memory(self, user_id, title, content, tags=None, category=None):
        """Add a new memory to personal work database"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO memories
                (user_id, title, content, tags, category)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, title, content, tags, category))

            conn.commit()
            logger.info(f"Memory added for user {user_id}: {title}")
            return cursor.lastrowid

        except Exception as e:
            logger.error(f"Error adding memory: {e}")
            conn.rollback()
            return None

    def search_memories(self, user_id, keyword=None, category=None, limit=10):
        """Search user's memories"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            if keyword:
                cursor.execute('''
                    SELECT *
                    FROM memories
                    WHERE user_id = ?
                    AND (title LIKE ? OR content LIKE ? OR tags LIKE ?)
                    ORDER BY created_at DESC
                    LIMIT ?
                ''', (user_id, f'%{keyword}%', f'%{keyword}%', f'%{keyword}%', limit))
            elif category:
                cursor.execute('''
                    SELECT *
                    FROM memories
                    WHERE user_id = ? AND category = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                ''', (user_id, category, limit))
            else:
                cursor.execute('''
                    SELECT *
                    FROM memories
                    WHERE user_id = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                ''', (user_id, limit))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error searching memories: {e}")
            return []

    # Recurring Task Methods (반복)

    def add_recurring_task(self, user_id, title, description, frequency, next_run):
        """Add a recurring task"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO recurring_tasks
                (user_id, title, description, frequency, next_run)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, title, description, frequency, next_run))

            conn.commit()
            logger.info(f"Recurring task added for user {user_id}: {title}")
            return cursor.lastrowid

        except Exception as e:
            logger.error(f"Error adding recurring task: {e}")
            conn.rollback()
            return None

    def get_due_recurring_tasks(self):
        """Get recurring tasks that are due"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT *
                FROM recurring_tasks
                WHERE is_active = 1
                AND next_run <= datetime('now', 'localtime')
            ''')

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting due tasks: {e}")
            return []

    def update_recurring_task_run(self, task_id, next_run):
        """Update recurring task after execution"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                UPDATE recurring_tasks
                SET last_run = datetime('now'),
                    next_run = ?
                WHERE id = ?
            ''', (next_run, task_id))

            conn.commit()
            return True

        except Exception as e:
            logger.error(f"Error updating recurring task: {e}")
            conn.rollback()
            return False

    # Business Trip Methods (출장)

    def add_business_trip(self, user_id, destination, purpose, start_date, end_date, budget=None, notes=None):
        """Add a business trip"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO business_trips
                (user_id, destination, purpose, start_date, end_date, budget, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, destination, purpose, start_date, end_date, budget, notes))

            conn.commit()
            logger.info(f"Business trip added for user {user_id}: {destination}")
            return cursor.lastrowid

        except Exception as e:
            logger.error(f"Error adding business trip: {e}")
            conn.rollback()
            return None

    def get_business_trips(self, user_id, status=None, limit=10):
        """Get business trips for a user"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            if status:
                cursor.execute('''
                    SELECT *
                    FROM business_trips
                    WHERE user_id = ? AND status = ?
                    ORDER BY start_date DESC
                    LIMIT ?
                ''', (user_id, status, limit))
            else:
                cursor.execute('''
                    SELECT *
                    FROM business_trips
                    WHERE user_id = ?
                    ORDER BY start_date DESC
                    LIMIT ?
                ''', (user_id, limit))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting business trips: {e}")
            return []

    # User Activity Logging (for recommendations)

    def log_activity(self, user_id, activity_type, activity_data=None):
        """Log user activity for recommendations"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            activity_json = json.dumps(activity_data) if activity_data else None

            cursor.execute('''
                INSERT INTO user_activity_log
                (user_id, activity_type, activity_data)
                VALUES (?, ?, ?)
            ''', (user_id, activity_type, activity_json))

            conn.commit()
            return True

        except Exception as e:
            logger.error(f"Error logging activity: {e}")
            conn.rollback()
            return False

    def get_user_activity_patterns(self, user_id, days=30):
        """Get user activity patterns for recommendations"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT activity_type, COUNT(*) as count
                FROM user_activity_log
                WHERE user_id = ?
                AND created_at >= datetime('now', ? || ' days')
                GROUP BY activity_type
                ORDER BY count DESC
            ''', (user_id, -days))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting activity patterns: {e}")
            return []

    # File Upload Methods

    def save_uploaded_file(self, user_id, file_name, file_path, file_type=None,
                          file_size=None, mime_type=None, analysis_summary=None):
        """Save uploaded file information"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO uploaded_files
                (user_id, file_name, file_path, file_type, file_size, mime_type, analysis_summary)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, file_name, file_path, file_type, file_size, mime_type, analysis_summary))

            conn.commit()
            return cursor.lastrowid

        except Exception as e:
            logger.error(f"Error saving uploaded file: {e}")
            conn.rollback()
            return None

    def get_user_files(self, user_id, limit=10):
        """Get user's uploaded files"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT *
                FROM uploaded_files
                WHERE user_id = ?
                ORDER BY uploaded_at DESC
                LIMIT ?
            ''', (user_id, limit))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting user files: {e}")
            return []

    def get_latest_file(self, user_id):
        """Get user's most recently uploaded file"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT *
                FROM uploaded_files
                WHERE user_id = ?
                ORDER BY uploaded_at DESC
                LIMIT 1
            ''', (user_id,))

            result = cursor.fetchone()
            return dict(result) if result else None

        except Exception as e:
            logger.error(f"Error getting latest file: {e}")
            return None

    def update_file_analysis(self, file_id, analysis_summary):
        """Update file analysis summary"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                UPDATE uploaded_files
                SET analysis_summary = ?
                WHERE id = ?
            ''', (analysis_summary, file_id))

            conn.commit()
            return True

        except Exception as e:
            logger.error(f"Error updating file analysis: {e}")
            conn.rollback()
            return False

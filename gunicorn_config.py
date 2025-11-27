"""
Gunicorn Configuration with News Scheduler
"""

import os
import sys
import logging

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Gunicorn settings
bind = "0.0.0.0:5000"
workers = 4
timeout = 120
accesslog = "/opt/cubot/logs/access.log"
errorlog = "/opt/cubot/logs/error.log"
loglevel = "info"
chdir = "/opt/cubot/src"

# Worker settings
worker_class = "sync"
worker_connections = 1000

logger = None
news_scheduler = None
notification_scheduler = None
db = None

def on_starting(server):
    """Called just before the master process is initialized"""
    global logger
    logger = logging.getLogger("gunicorn.error")
    logger.info("Gunicorn is starting...")

def when_ready(server):
    """Called just after the server is started"""
    global news_scheduler, notification_scheduler, db, logger

    try:
        # Import here to avoid issues
        from services.scheduler import NewsScheduler
        from services.notification_scheduler import NotificationScheduler
        from utils.database_simple import Database
        from utils.alimtalk_sender import AlimtalkSender, MockAlimtalkSender

        # Initialize database
        logger.info("Initializing database in master process...")
        db = Database()

        # Initialize Alimtalk sender
        logger.info("Initializing Alimtalk sender...")
        use_mock = os.getenv('ALIMTALK_MOCK_MODE', 'true').lower() == 'true'
        if use_mock:
            alimtalk = MockAlimtalkSender()
            logger.info("Using MOCK Alimtalk sender (for testing)")
        else:
            alimtalk = AlimtalkSender()
            logger.info("Using REAL Alimtalk sender")

        # Start news scheduler
        logger.info("Starting news scheduler from master process...")
        news_scheduler = NewsScheduler()
        news_scheduler.start()
        logger.info("News scheduler started successfully in master process")

        # Start notification scheduler with Alimtalk
        logger.info("Starting notification scheduler from master process...")
        notification_scheduler = NotificationScheduler(db, alimtalk_sender=alimtalk)
        notification_scheduler.start()
        logger.info("Notification scheduler started successfully in master process")

    except Exception as e:
        logger.error(f"Failed to start schedulers: {e}")

def on_exit(server):
    """Called just before the master process exits"""
    global news_scheduler, notification_scheduler, logger

    if news_scheduler:
        try:
            logger.info("Stopping news scheduler...")
            news_scheduler.stop()
            logger.info("News scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping news scheduler: {e}")

    if notification_scheduler:
        try:
            logger.info("Stopping notification scheduler...")
            notification_scheduler.stop()
            logger.info("Notification scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping notification scheduler: {e}")

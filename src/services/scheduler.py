"""
News Scheduler - Schedules news collection and distribution
"""

import os
import sys
import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
import pytz

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from services.news_collector import run_news_collection
from utils.kakao_sender import run_daily_digest

logger = logging.getLogger(__name__)


class NewsScheduler:
    """Scheduler for news collection and distribution"""

    def __init__(self):
        """Initialize News Scheduler"""
        # Get configuration from environment
        self.enabled = os.getenv('NEWS_ENABLED', 'true').lower() == 'true'
        self.collect_time = os.getenv('NEWS_COLLECT_TIME', '08:00')  # 8:00 AM KST
        self.send_time = os.getenv('NEWS_SEND_TIME', '10:30')  # 10:30 AM KST

        # Get timezone (default: Asia/Seoul for KST)
        timezone_name = os.getenv('TIMEZONE', 'Asia/Seoul')
        self.timezone = pytz.timezone(timezone_name)

        # Parse time strings
        self.collect_hour, self.collect_minute = map(int, self.collect_time.split(':'))
        self.send_hour, self.send_minute = map(int, self.send_time.split(':'))

        # Create scheduler
        self.scheduler = BackgroundScheduler(timezone=self.timezone)

        # Add job listener
        self.scheduler.add_listener(self._job_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)

        logger.info(f"News Scheduler initialized (Timezone: {timezone_name})")
        logger.info(f"News enabled: {self.enabled}")
        logger.info(f"Collection time: {self.collect_time} KST")
        logger.info(f"Send time: {self.send_time} KST")

    def _job_listener(self, event):
        """Listen to job execution events"""
        if event.exception:
            logger.error(f"Job {event.job_id} failed: {event.exception}")
        else:
            logger.info(f"Job {event.job_id} executed successfully")

    def _news_collection_job(self):
        """News collection job wrapper"""
        try:
            logger.info("Executing scheduled news collection...")
            result = run_news_collection()

            if result['success']:
                logger.info(
                    f"News collection completed: "
                    f"{result['total_articles_saved']} articles saved"
                )
            else:
                logger.error(f"News collection failed: {result.get('error', 'Unknown error')}")

        except Exception as e:
            logger.error(f"Error in news collection job: {e}")

    def _news_digest_job(self):
        """News digest distribution job wrapper"""
        try:
            logger.info("Executing scheduled news digest distribution...")
            result = run_daily_digest()

            if result['success']:
                logger.info(
                    f"News digest sent: "
                    f"{result['users_success']}/{result['users_total']} users, "
                    f"{result['total_messages_sent']} messages"
                )
            else:
                logger.error(f"News digest failed: {result.get('error', 'Unknown error')}")

        except Exception as e:
            logger.error(f"Error in news digest job: {e}")

    def add_jobs(self):
        """Add scheduled jobs"""
        if not self.enabled:
            logger.warning("News scheduler is disabled")
            return

        # Add news collection job (8:00 AM KST)
        self.scheduler.add_job(
            self._news_collection_job,
            trigger=CronTrigger(
                hour=self.collect_hour,
                minute=self.collect_minute,
                timezone=self.timezone
            ),
            id='news_collection',
            name='News Collection',
            replace_existing=True
        )
        logger.info(f"Added job: News Collection at {self.collect_time} KST")

        # Add news digest job (10:30 AM KST)
        self.scheduler.add_job(
            self._news_digest_job,
            trigger=CronTrigger(
                hour=self.send_hour,
                minute=self.send_minute,
                timezone=self.timezone
            ),
            id='news_digest',
            name='News Digest Distribution',
            replace_existing=True
        )
        logger.info(f"Added job: News Digest Distribution at {self.send_time} KST")

    def start(self):
        """Start the scheduler"""
        if not self.enabled:
            logger.warning("News scheduler is disabled, not starting")
            return False

        try:
            self.add_jobs()
            self.scheduler.start()
            logger.info("News scheduler started successfully")

            # Log next run times
            jobs = self.scheduler.get_jobs()
            for job in jobs:
                next_run = job.next_run_time
                logger.info(f"Next run for '{job.name}': {next_run}")

            return True

        except Exception as e:
            logger.error(f"Error starting scheduler: {e}")
            return False

    def stop(self):
        """Stop the scheduler"""
        try:
            if self.scheduler.running:
                self.scheduler.shutdown(wait=True)
                logger.info("News scheduler stopped")
                return True
            else:
                logger.warning("Scheduler is not running")
                return False

        except Exception as e:
            logger.error(f"Error stopping scheduler: {e}")
            return False

    def get_status(self):
        """Get scheduler status"""
        try:
            status = {
                'enabled': self.enabled,
                'running': self.scheduler.running if hasattr(self.scheduler, 'running') else False,
                'timezone': str(self.timezone),
                'collect_time': self.collect_time,
                'send_time': self.send_time,
                'jobs': []
            }

            if self.scheduler.running:
                for job in self.scheduler.get_jobs():
                    job_info = {
                        'id': job.id,
                        'name': job.name,
                        'next_run': job.next_run_time.isoformat() if job.next_run_time else None
                    }
                    status['jobs'].append(job_info)

            return status

        except Exception as e:
            logger.error(f"Error getting scheduler status: {e}")
            return {
                'enabled': self.enabled,
                'running': False,
                'error': str(e)
            }

    def trigger_collection_now(self):
        """Manually trigger news collection"""
        try:
            logger.info("Manually triggering news collection...")
            self._news_collection_job()
            return True
        except Exception as e:
            logger.error(f"Error triggering collection: {e}")
            return False

    def trigger_digest_now(self):
        """Manually trigger news digest"""
        try:
            logger.info("Manually triggering news digest...")
            self._news_digest_job()
            return True
        except Exception as e:
            logger.error(f"Error triggering digest: {e}")
            return False


# Global scheduler instance
_scheduler_instance = None


def get_scheduler():
    """Get global scheduler instance"""
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = NewsScheduler()
    return _scheduler_instance


def start_scheduler():
    """Start global scheduler"""
    scheduler = get_scheduler()
    return scheduler.start()


def stop_scheduler():
    """Stop global scheduler"""
    scheduler = get_scheduler()
    return scheduler.stop()


if __name__ == '__main__':
    # Test the scheduler
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Create scheduler
    scheduler = NewsScheduler()

    # Get status
    status = scheduler.get_status()
    print("\n" + "=" * 60)
    print("SCHEDULER STATUS")
    print("=" * 60)
    print(f"Enabled: {status['enabled']}")
    print(f"Running: {status['running']}")
    print(f"Timezone: {status['timezone']}")
    print(f"Collection Time: {status['collect_time']}")
    print(f"Send Time: {status['send_time']}")
    print("=" * 60)

    # Test manual trigger
    print("\nTesting manual trigger...")
    print("Note: This will actually collect news if enabled.")
    print("Uncomment the following lines to test:")
    print("# scheduler.trigger_collection_now()")
    print("# scheduler.trigger_digest_now()")

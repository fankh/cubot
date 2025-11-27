#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Notification Scheduler
Handles schedule notifications and recurring task reminders
"""

import os
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

logger = logging.getLogger(__name__)


class NotificationScheduler:
    """Scheduler for user notifications (schedules and recurring tasks)"""

    def __init__(self, db, alimtalk_sender=None):
        """
        Initialize notification scheduler

        Args:
            db: Database instance
            alimtalk_sender: AlimtalkSender instance (optional, for actual message sending)
        """
        self.db = db
        self.alimtalk_sender = alimtalk_sender
        self.timezone = pytz.timezone(os.getenv('TIMEZONE', 'Asia/Seoul'))
        self.scheduler = BackgroundScheduler(timezone=self.timezone)
        self.running = False

        logger.info("Notification scheduler initialized")

    def start(self):
        """Start the notification scheduler"""
        if self.running:
            logger.warning("Notification scheduler already running")
            return

        try:
            self.add_jobs()
            self.scheduler.start()
            self.running = True
            logger.info("Notification scheduler started")
        except Exception as e:
            logger.error(f"Failed to start notification scheduler: {e}")
            raise

    def stop(self):
        """Stop the notification scheduler"""
        if not self.running:
            return

        try:
            self.scheduler.shutdown(wait=False)
            self.running = False
            logger.info("Notification scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping notification scheduler: {e}")

    def add_jobs(self):
        """Add scheduled jobs"""
        # Check for schedule notifications every minute
        self.scheduler.add_job(
            self._check_schedule_notifications,
            trigger=CronTrigger(minute='*', timezone=self.timezone),
            id='schedule_notifications',
            name='Check schedule notifications',
            replace_existing=True
        )
        logger.info("Added schedule notification job (runs every minute)")

        # Check for recurring task notifications every minute
        self.scheduler.add_job(
            self._check_recurring_tasks,
            trigger=CronTrigger(minute='*', timezone=self.timezone),
            id='recurring_task_notifications',
            name='Check recurring task notifications',
            replace_existing=True
        )
        logger.info("Added recurring task notification job (runs every minute)")

        logger.info("Notification jobs added to scheduler")

    def _check_schedule_notifications(self):
        """Check and send schedule notifications"""
        logger.debug("Checking for pending schedule notifications...")
        try:
            pending = self.db.get_pending_notifications()

            if not pending:
                logger.debug("No pending notifications found")
                return

            logger.info(f"Found {len(pending)} pending notifications")

            for schedule in pending:
                user_id = schedule['user_id']
                title = schedule['title']
                description = schedule.get('description', '')
                schedule_time = schedule['schedule_time']

                # Send notification using Alimtalk
                success = self._send_schedule_notification(
                    user_id=user_id,
                    title=title,
                    schedule_time=schedule_time,
                    description=description
                )

                if success:
                    # Mark as notified only if sent successfully
                    self.db.mark_schedule_notified(schedule['id'])
                    logger.info(f"Schedule notification sent to {user_id}: {title}")
                else:
                    logger.warning(f"Failed to send notification to {user_id}: {title}")

        except Exception as e:
            logger.error(f"Error checking schedule notifications: {e}")

    def _check_recurring_tasks(self):
        """Check and send recurring task notifications"""
        try:
            due_tasks = self.db.get_due_recurring_tasks()

            if not due_tasks:
                return

            logger.info(f"Found {len(due_tasks)} due recurring tasks")

            for task in due_tasks:
                user_id = task['user_id']
                title = task['title']
                description = task.get('description', '')
                frequency = task['frequency']

                # Send notification using Alimtalk
                success = self._send_recurring_notification(
                    user_id=user_id,
                    title=title,
                    frequency=frequency,
                    description=description
                )

                if success:
                    # Calculate next run time based on frequency
                    next_run = self._calculate_next_run(task)

                    # Update task
                    self.db.update_recurring_task_run(task['id'], next_run)

                    logger.info(f"Recurring task notification sent to {user_id}: {title}")
                else:
                    logger.warning(f"Failed to send recurring task notification to {user_id}: {title}")

        except Exception as e:
            logger.error(f"Error checking recurring tasks: {e}")

    def _calculate_next_run(self, task):
        """Calculate next run time for recurring task"""
        frequency = task['frequency']
        now = datetime.now()

        try:
            # Parse frequency format: "daily:|weekly:Monday|monthly:1"
            if ':' in frequency:
                freq_type, freq_detail = frequency.split(':', 1)
            else:
                freq_type = frequency
                freq_detail = ''

            if freq_type == 'daily':
                # Run daily at the same time
                next_run = now + timedelta(days=1)
            elif freq_type == 'weekly':
                # Run weekly on specific day
                next_run = now + timedelta(days=7)
            elif freq_type == 'monthly':
                # Run monthly on specific date
                if now.month == 12:
                    next_run = now.replace(year=now.year + 1, month=1)
                else:
                    next_run = now.replace(month=now.month + 1)
            else:
                # Default: daily
                next_run = now + timedelta(days=1)

            return next_run.strftime('%Y-%m-%d %H:%M:%S')

        except Exception as e:
            logger.error(f"Error calculating next run: {e}")
            # Fallback: 1 day from now
            return (now + timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')

    def _send_schedule_notification(self, user_id: str, title: str, schedule_time: str, description: str = "") -> bool:
        """Send schedule notification to user via Alimtalk"""
        try:
            if self.alimtalk_sender:
                # Use Alimtalk sender
                return self.alimtalk_sender.send_schedule_notification(
                    user_id=user_id,
                    title=title,
                    schedule_time=schedule_time,
                    description=description
                )
            else:
                # Mock: just log the notification
                message = f"""⏰ 일정 알림

📌 {title}
🕐 {schedule_time}"""
                if description:
                    message += f"\n📝 {description}"

                logger.info(f"[MOCK NOTIFICATION] To {user_id}:\n{message}")
                return True

        except Exception as e:
            logger.error(f"Error sending schedule notification to {user_id}: {e}")
            return False

    def _send_recurring_notification(self, user_id: str, title: str, frequency: str, description: str = "") -> bool:
        """Send recurring task notification to user via Alimtalk"""
        try:
            if self.alimtalk_sender:
                # Use Alimtalk sender
                return self.alimtalk_sender.send_recurring_task_notification(
                    user_id=user_id,
                    title=title,
                    frequency=frequency,
                    description=description
                )
            else:
                # Mock: just log the notification
                message = f"""🔁 반복 작업 알림

📌 {title}
⏰ {frequency}"""
                if description:
                    message += f"\n📝 {description}"

                logger.info(f"[MOCK NOTIFICATION] To {user_id}:\n{message}")
                return True

        except Exception as e:
            logger.error(f"Error sending recurring notification to {user_id}: {e}")
            return False

    def trigger_check_now(self):
        """Manually trigger notification check"""
        try:
            logger.info("Manual notification check triggered")
            self._check_schedule_notifications()
            self._check_recurring_tasks()
            return True
        except Exception as e:
            logger.error(f"Error in manual notification check: {e}")
            return False

    def get_status(self):
        """Get scheduler status"""
        return {
            'running': self.running,
            'jobs': [
                {
                    'id': job.id,
                    'name': job.name,
                    'next_run': job.next_run_time.isoformat() if job.next_run_time else None
                }
                for job in self.scheduler.get_jobs()
            ] if self.running else []
        }

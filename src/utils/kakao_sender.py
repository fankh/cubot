"""
KakaoTalk Messaging API Handler - Send messages to users
"""

import os
import sys
import logging
import time
import requests
from datetime import datetime
from typing import List, Dict, Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from utils.database_simple import Database

logger = logging.getLogger(__name__)


class KakaoSender:
    """KakaoTalk Messaging API Handler"""

    def __init__(self):
        """Initialize KakaoTalk Sender"""
        self.database = Database()

        # Get KakaoTalk API credentials from environment
        self.rest_api_key = os.getenv('KAKAO_REST_API_KEY')
        self.app_key = os.getenv('KAKAO_APP_KEY')

        # API endpoints
        self.message_api_url = "https://kapi.kakao.com/v2/api/talk/memo/default/send"

        # Validate credentials
        if not self.rest_api_key:
            logger.warning("KAKAO_REST_API_KEY not found in environment")

        logger.info("KakaoTalk Sender initialized")

    def format_news_message(self, category: str, articles: List[Dict[str, any]]) -> str:
        """
        Format news articles into a message

        Args:
            category: News category
            articles: List of article dictionaries

        Returns:
            Formatted message string
        """
        if not articles:
            return f"📰 [{category}] 뉴스\n\n오늘은 새로운 뉴스가 없습니다."

        # Build message
        message_lines = [
            f"📰 [{category}] 뉴스 ({len(articles)}개)",
            f"{'=' * 40}",
            ""
        ]

        # Add each article
        for idx, article in enumerate(articles, 1):
            title = article['title']
            url = article['url']

            message_lines.append(f"{idx}. {title}")
            message_lines.append(f"   🔗 {url}")
            message_lines.append("")

        # Add footer
        message_lines.append(f"{'=' * 40}")
        message_lines.append(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        return "\n".join(message_lines)

    def send_message_via_rest_api(self, access_token: str, message: str) -> bool:
        """
        Send message using KakaoTalk REST API (Me message)

        Note: This requires user's access token. For production, you should
        implement proper OAuth flow and token management.

        Args:
            access_token: User's KakaoTalk access token
            message: Message text to send

        Returns:
            True if successful, False otherwise
        """
        try:
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/x-www-form-urlencoded"
            }

            data = {
                "template_object": {
                    "object_type": "text",
                    "text": message,
                    "link": {
                        "web_url": "https://developers.kakao.com",
                        "mobile_web_url": "https://developers.kakao.com"
                    }
                }
            }

            response = requests.post(
                self.message_api_url,
                headers=headers,
                data=data,
                timeout=10
            )

            if response.status_code == 200:
                logger.info("Message sent successfully via REST API")
                return True
            else:
                logger.error(f"Failed to send message: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            logger.error(f"Error sending message via REST API: {e}")
            return False

    def send_message_to_user(self, user_id: str, message: str) -> bool:
        """
        Send message to a specific user

        Note: This is a placeholder for actual KakaoTalk messaging.
        In production, you need to implement proper KakaoTalk messaging:
        - Option 1: Use KakaoTalk i Open Builder with proactive messaging (if available)
        - Option 2: Use KakaoTalk Channel (Talk) for broadcasting
        - Option 3: Use KakaoTalk Developers API with OAuth tokens

        For now, this logs the message that would be sent.

        Args:
            user_id: User ID to send message to
            message: Message text

        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Sending message to user: {user_id}")
            logger.debug(f"Message preview: {message[:100]}...")

            # TODO: Implement actual KakaoTalk messaging
            # For now, just log the message
            logger.info(f"[MOCK] Message to {user_id}:\n{message}")

            # In production, you would:
            # 1. Get user's access token from your token storage
            # 2. Call send_message_via_rest_api() or other KakaoTalk API
            # 3. Handle rate limiting and errors

            return True

        except Exception as e:
            logger.error(f"Error sending message to user {user_id}: {e}")
            return False

    def send_news_digest_to_user(self, user_id: str, categories: List[str]) -> Dict[str, any]:
        """
        Send news digest to a user for specified categories

        Args:
            user_id: User ID
            categories: List of categories to send

        Returns:
            Dictionary with send results
        """
        try:
            results = {
                'user_id': user_id,
                'categories_sent': 0,
                'total_articles': 0,
                'success': True,
                'details': []
            }

            for category in categories:
                # Get unsent articles for this category
                articles = self.database.get_unsent_articles(category, limit=10)

                if not articles:
                    logger.info(f"No unsent articles for {category}, skipping")
                    continue

                # Format message
                message = self.format_news_message(category, articles)

                # Send message
                sent = self.send_message_to_user(user_id, message)

                if sent:
                    results['categories_sent'] += 1
                    results['total_articles'] += len(articles)

                    # Collect article IDs to mark as sent
                    article_ids = [article['id'] for article in articles]
                    results['details'].append({
                        'category': category,
                        'sent': True,
                        'articles': len(articles),
                        'article_ids': article_ids
                    })
                else:
                    results['success'] = False
                    results['details'].append({
                        'category': category,
                        'sent': False,
                        'error': 'Failed to send message'
                    })

                # Rate limiting: wait between messages
                time.sleep(1)

            return results

        except Exception as e:
            logger.error(f"Error sending news digest to user {user_id}: {e}")
            return {
                'user_id': user_id,
                'success': False,
                'error': str(e)
            }

    def send_daily_digest(self) -> Dict[str, any]:
        """
        Send daily news digest to all users

        Returns:
            Dictionary with send results
        """
        try:
            logger.info("=" * 60)
            logger.info("Starting daily news digest distribution")
            logger.info("=" * 60)

            start_time = datetime.now()

            # Get all categories
            categories = ['AI', 'Cloud', '관세시스템', 'Technology']

            # Get all users
            users = self.database.get_all_users()

            if not users:
                logger.warning("No users found in database")
                return {
                    'success': True,
                    'users_processed': 0,
                    'total_messages_sent': 0,
                    'timestamp': start_time.isoformat()
                }

            logger.info(f"Found {len(users)} users to notify")

            # Send to each user
            users_success = 0
            total_messages = 0
            article_ids_to_mark = set()

            for user_id in users:
                logger.info(f"Processing user: {user_id}")

                result = self.send_news_digest_to_user(user_id, categories)

                if result['success']:
                    users_success += 1
                    total_messages += result['categories_sent']

                    # Collect article IDs to mark as sent
                    for detail in result.get('details', []):
                        if detail.get('sent') and 'article_ids' in detail:
                            article_ids_to_mark.update(detail['article_ids'])

                # Rate limiting: wait between users
                time.sleep(2)

            # Mark all sent articles as sent
            if article_ids_to_mark:
                marked_count = self.database.mark_articles_as_sent(list(article_ids_to_mark))
                logger.info(f"Marked {marked_count} articles as sent")

            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            summary = {
                'success': True,
                'timestamp': start_time.isoformat(),
                'duration_seconds': duration,
                'users_total': len(users),
                'users_success': users_success,
                'total_messages_sent': total_messages,
                'articles_marked_sent': len(article_ids_to_mark)
            }

            logger.info("=" * 60)
            logger.info(f"Daily digest distribution completed in {duration:.2f} seconds")
            logger.info(f"Users processed: {users_success}/{len(users)}")
            logger.info(f"Total messages sent: {total_messages}")
            logger.info("=" * 60)

            return summary

        except Exception as e:
            logger.error(f"Error in send_daily_digest: {e}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }


# Convenience function for scheduled jobs
def run_daily_digest():
    """Run daily news digest (for use with scheduler)"""
    sender = KakaoSender()
    return sender.send_daily_digest()


if __name__ == '__main__':
    # Test the KakaoTalk sender
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    sender = KakaoSender()

    # Test message formatting
    test_articles = [
        {
            'id': 1,
            'title': 'Test Article 1',
            'url': 'https://example.com/1',
            'published_date': datetime.now()
        },
        {
            'id': 2,
            'title': 'Test Article 2',
            'url': 'https://example.com/2',
            'published_date': datetime.now()
        }
    ]

    message = sender.format_news_message('AI', test_articles)
    print("\n" + "=" * 60)
    print("FORMATTED MESSAGE PREVIEW")
    print("=" * 60)
    print(message)
    print("=" * 60)

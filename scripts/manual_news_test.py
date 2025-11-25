#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Manual News System Test Script

This script allows you to manually test the news collection and distribution system
without waiting for scheduled times.
"""

import os
import sys
import logging
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

from dotenv import load_dotenv
from services.news_collector import NewsCollector
from utils.kakao_sender import KakaoSender
from utils.database_simple import Database

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)


def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def test_database():
    """Test database connection and schema"""
    print_header("TEST 1: Database Connection and Schema")

    try:
        db = Database()
        print("✓ Database connection successful")

        # Test news_articles table exists
        conn = db._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='news_articles'")
        result = cursor.fetchone()

        if result:
            print("✓ news_articles table exists")

            # Get table schema
            cursor.execute("PRAGMA table_info(news_articles)")
            columns = cursor.fetchall()
            print("\nTable schema:")
            for col in columns:
                print(f"  - {col[1]} ({col[2]})")

            # Get current article count
            cursor.execute("SELECT COUNT(*) FROM news_articles")
            count = cursor.fetchone()[0]
            print(f"\n✓ Current article count: {count}")

            return True
        else:
            print("✗ news_articles table does not exist")
            return False

    except Exception as e:
        print(f"✗ Database test failed: {e}")
        return False


def test_rss_parser():
    """Test RSS feed parsing"""
    print_header("TEST 2: RSS Feed Parsing")

    try:
        from utils.rss_parser import RSSParser

        parser = RSSParser()
        print("✓ RSS Parser initialized")

        # Test with AI category
        test_url = "https://news.google.com/rss/search?q=AI&hl=en&gl=US&ceid=US:en"
        print(f"\nTesting feed: {test_url}")

        articles = parser.fetch_and_parse_feed(test_url, "AI")

        if articles:
            print(f"✓ Successfully fetched {len(articles)} articles")
            print("\nSample article:")
            article = articles[0]
            print(f"  Title: {article['title'][:80]}...")
            print(f"  URL: {article['url'][:80]}...")
            print(f"  Published: {article['published_date']}")
            return True
        else:
            print("✗ No articles fetched")
            return False

    except Exception as e:
        print(f"✗ RSS Parser test failed: {e}")
        logger.exception("RSS Parser test error")
        return False


def test_news_collection():
    """Test news collection for all categories"""
    print_header("TEST 3: News Collection")

    try:
        collector = NewsCollector()
        print("✓ News Collector initialized")

        print("\nCollecting news for all categories...")
        result = collector.collect_all_news()

        if result['success']:
            print(f"✓ Collection successful in {result['duration_seconds']:.2f}s")
            print(f"  Total articles fetched: {result['total_articles_fetched']}")
            print(f"  Total articles saved: {result['total_articles_saved']}")

            print("\nDetails by category:")
            for category_result in result['results']:
                category = category_result['category']
                fetched = category_result['articles_fetched']
                saved = category_result['articles_saved']
                status = "✓" if category_result['success'] else "✗"
                print(f"  {status} {category}: {fetched} fetched, {saved} saved")

            return True
        else:
            print(f"✗ Collection failed: {result.get('error', 'Unknown error')}")
            return False

    except Exception as e:
        print(f"✗ News collection test failed: {e}")
        logger.exception("News collection test error")
        return False


def test_message_formatting():
    """Test message formatting"""
    print_header("TEST 4: Message Formatting")

    try:
        sender = KakaoSender()
        print("✓ KakaoTalk Sender initialized")

        # Get some articles from database
        db = Database()
        articles = db.get_unsent_articles('AI', limit=3)

        if articles:
            print(f"\nFormatting message with {len(articles)} articles...")
            message = sender.format_news_message('AI', articles)

            print("✓ Message formatted successfully")
            print("\nMessage preview:")
            print("-" * 70)
            print(message)
            print("-" * 70)
            return True
        else:
            print("✗ No articles available to format (run collection test first)")
            return False

    except Exception as e:
        print(f"✗ Message formatting test failed: {e}")
        logger.exception("Message formatting test error")
        return False


def test_news_digest():
    """Test news digest distribution (mock)"""
    print_header("TEST 5: News Digest Distribution (Mock)")

    try:
        sender = KakaoSender()
        print("✓ KakaoTalk Sender initialized")

        # Get users
        db = Database()
        users = db.get_all_users()

        print(f"\nFound {len(users)} users")

        if not users:
            print("⚠ No users in database. Digest would not be sent.")
            return True

        print("\nNote: This is a MOCK test. Messages will be logged, not actually sent.")
        print("To send real messages, you need to implement KakaoTalk API integration.")

        result = sender.send_daily_digest()

        if result['success']:
            print(f"✓ Digest distribution completed in {result['duration_seconds']:.2f}s")
            print(f"  Users processed: {result['users_success']}/{result['users_total']}")
            print(f"  Messages sent: {result['total_messages_sent']}")
            print(f"  Articles marked as sent: {result['articles_marked_sent']}")
            return True
        else:
            print(f"✗ Digest distribution failed: {result.get('error', 'Unknown error')}")
            return False

    except Exception as e:
        print(f"✗ News digest test failed: {e}")
        logger.exception("News digest test error")
        return False


def test_scheduler_status():
    """Test scheduler status"""
    print_header("TEST 6: Scheduler Status")

    try:
        from services.scheduler import NewsScheduler

        scheduler = NewsScheduler()
        print("✓ Scheduler initialized")

        status = scheduler.get_status()

        print("\nScheduler Configuration:")
        print(f"  Enabled: {status['enabled']}")
        print(f"  Running: {status['running']}")
        print(f"  Timezone: {status['timezone']}")
        print(f"  Collection Time: {status['collect_time']}")
        print(f"  Send Time: {status['send_time']}")

        if status['running'] and status.get('jobs'):
            print("\nScheduled Jobs:")
            for job in status['jobs']:
                print(f"  - {job['name']}")
                print(f"    Next run: {job['next_run']}")

        return True

    except Exception as e:
        print(f"✗ Scheduler status test failed: {e}")
        logger.exception("Scheduler status test error")
        return False


def show_news_stats():
    """Show current news statistics"""
    print_header("NEWS STATISTICS")

    try:
        db = Database()
        stats = db.get_news_stats()

        if not stats:
            print("No news articles in database yet.")
            return

        print("\nArticles by Category:")
        total_articles = 0
        total_sent = 0
        total_unsent = 0

        for stat in stats:
            category = stat['category']
            total = stat['total']
            sent = stat['sent']
            unsent = stat['unsent']

            print(f"  {category}:")
            print(f"    Total: {total}")
            print(f"    Sent: {sent}")
            print(f"    Unsent: {unsent}")

            total_articles += total
            total_sent += sent
            total_unsent += unsent

        print("\nOverall Statistics:")
        print(f"  Total Articles: {total_articles}")
        print(f"  Total Sent: {total_sent}")
        print(f"  Total Unsent: {total_unsent}")

    except Exception as e:
        print(f"Error getting news stats: {e}")


def run_all_tests():
    """Run all tests"""
    print("\n" + "=" * 70)
    print("  NEWS SYSTEM TEST SUITE")
    print("  " + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    print("=" * 70)

    results = []

    # Run tests
    results.append(("Database", test_database()))
    results.append(("RSS Parser", test_rss_parser()))
    results.append(("News Collection", test_news_collection()))
    results.append(("Message Formatting", test_message_formatting()))
    results.append(("News Digest", test_news_digest()))
    results.append(("Scheduler Status", test_scheduler_status()))

    # Show statistics
    show_news_stats()

    # Summary
    print_header("TEST SUMMARY")
    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All tests passed!")
    else:
        print(f"\n⚠ {total - passed} test(s) failed. Check logs for details.")


def main():
    """Main function"""
    if len(sys.argv) > 1:
        test_name = sys.argv[1].lower()

        if test_name == "db":
            test_database()
        elif test_name == "rss":
            test_rss_parser()
        elif test_name == "collect":
            test_news_collection()
        elif test_name == "format":
            test_message_formatting()
        elif test_name == "digest":
            test_news_digest()
        elif test_name == "scheduler":
            test_scheduler_status()
        elif test_name == "stats":
            show_news_stats()
        elif test_name == "all":
            run_all_tests()
        else:
            print("Unknown test:", test_name)
            print("\nAvailable tests:")
            print("  db         - Test database")
            print("  rss        - Test RSS parser")
            print("  collect    - Test news collection")
            print("  format     - Test message formatting")
            print("  digest     - Test news digest")
            print("  scheduler  - Test scheduler status")
            print("  stats      - Show news statistics")
            print("  all        - Run all tests")
    else:
        run_all_tests()


if __name__ == '__main__':
    main()

"""
News Collector Service - Fetches news from Google RSS feeds
"""

import os
import logging
from datetime import datetime
from typing import Dict, List
from urllib.parse import quote

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from utils.rss_parser import RSSParser
from utils.database_simple import Database

logger = logging.getLogger(__name__)


class NewsCollector:
    """News Collector for fetching and storing news articles"""

    # News categories and their search queries
    CATEGORIES = {
        'AI': 'AI OR "Artificial Intelligence" OR "Machine Learning"',
        'Cloud': 'Cloud OR "Cloud Computing" OR "Cloud Services"',
        '관세시스템': '관세시스템 OR 관세 OR customs OR "customs system"',
        'Technology': 'Technology OR Tech OR "Tech News"'
    }

    def __init__(self):
        """Initialize News Collector"""
        self.rss_parser = RSSParser()
        self.database = Database()

        # Get base RSS URL from environment or use default
        self.base_rss_url = os.getenv(
            'GOOGLE_NEWS_RSS_BASE',
            'https://news.google.com/rss/search?'
        )

        # Get date filter from environment (default: after 2025-11-01)
        self.date_filter = os.getenv('NEWS_DATE_FILTER', 'after:2025-11-01')

        # Get locale settings from environment (Korean by default)
        self.lang = os.getenv('NEWS_LANGUAGE', 'ko')
        self.country = os.getenv('NEWS_COUNTRY', 'KR')

        logger.info("News Collector initialized")

    def _build_rss_url(self, query: str) -> str:
        """
        Build Google News RSS URL with query parameters

        Args:
            query: Search query string

        Returns:
            Complete RSS feed URL
        """
        # Add date filter to query
        full_query = f"{query} {self.date_filter}"

        # Build URL with encoded query
        url = (
            f"{self.base_rss_url}"
            f"q={quote(full_query)}"
            f"&hl={self.lang}"
            f"&gl={self.country}"
            f"&ceid={self.country}:{self.lang}"
        )

        return url

    def collect_category_news(self, category: str) -> Dict[str, any]:
        """
        Collect news for a specific category

        Args:
            category: News category (AI, Cloud, 관세시스템, Technology)

        Returns:
            Dictionary with collection results
        """
        try:
            if category not in self.CATEGORIES:
                logger.error(f"Invalid category: {category}")
                return {
                    'category': category,
                    'success': False,
                    'error': 'Invalid category',
                    'articles_fetched': 0,
                    'articles_saved': 0
                }

            # Get query for category
            query = self.CATEGORIES[category]

            # Build RSS URL
            rss_url = self._build_rss_url(query)

            logger.info(f"Collecting news for category: {category}")
            logger.debug(f"RSS URL: {rss_url}")

            # Fetch and parse RSS feed
            articles = self.rss_parser.fetch_and_parse_feed(rss_url, category)

            # Save articles to database
            articles_saved = 0
            for article in articles:
                saved = self.database.save_article(
                    category=article['category'],
                    title=article['title'],
                    url=article['url'],
                    published_date=article['published_date']
                )
                if saved:
                    articles_saved += 1

            logger.info(
                f"Category {category}: Fetched {len(articles)} articles, "
                f"Saved {articles_saved} new articles"
            )

            return {
                'category': category,
                'success': True,
                'articles_fetched': len(articles),
                'articles_saved': articles_saved,
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error collecting news for {category}: {e}")
            return {
                'category': category,
                'success': False,
                'error': str(e),
                'articles_fetched': 0,
                'articles_saved': 0
            }

    def collect_all_news(self) -> Dict[str, any]:
        """
        Collect news for all categories

        Returns:
            Dictionary with collection results for all categories
        """
        try:
            logger.info("=" * 60)
            logger.info("Starting news collection for all categories")
            logger.info("=" * 60)

            start_time = datetime.now()
            results = []

            # Collect news for each category
            for category in self.CATEGORIES.keys():
                result = self.collect_category_news(category)
                results.append(result)

            # Calculate summary
            total_fetched = sum(r['articles_fetched'] for r in results)
            total_saved = sum(r['articles_saved'] for r in results)
            successful = sum(1 for r in results if r['success'])

            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            summary = {
                'success': True,
                'timestamp': start_time.isoformat(),
                'duration_seconds': duration,
                'categories_processed': len(results),
                'categories_successful': successful,
                'total_articles_fetched': total_fetched,
                'total_articles_saved': total_saved,
                'results': results
            }

            logger.info("=" * 60)
            logger.info(f"News collection completed in {duration:.2f} seconds")
            logger.info(f"Total articles fetched: {total_fetched}")
            logger.info(f"Total articles saved: {total_saved}")
            logger.info(f"Categories successful: {successful}/{len(results)}")
            logger.info("=" * 60)

            return summary

        except Exception as e:
            logger.error(f"Error in collect_all_news: {e}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def get_collection_stats(self) -> Dict[str, any]:
        """
        Get statistics about collected news

        Returns:
            Dictionary with statistics
        """
        try:
            stats = self.database.get_news_stats()

            return {
                'success': True,
                'timestamp': datetime.now().isoformat(),
                'categories': stats
            }

        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {
                'success': False,
                'error': str(e)
            }


# Convenience function for scheduled jobs
def run_news_collection():
    """Run news collection (for use with scheduler)"""
    collector = NewsCollector()
    return collector.collect_all_news()


if __name__ == '__main__':
    # Test the news collector
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    collector = NewsCollector()
    result = collector.collect_all_news()

    print("\n" + "=" * 60)
    print("NEWS COLLECTION RESULT")
    print("=" * 60)
    print(f"Success: {result['success']}")
    print(f"Duration: {result.get('duration_seconds', 0):.2f} seconds")
    print(f"Total Fetched: {result.get('total_articles_fetched', 0)}")
    print(f"Total Saved: {result.get('total_articles_saved', 0)}")
    print("=" * 60)

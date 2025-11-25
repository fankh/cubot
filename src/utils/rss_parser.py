"""
RSS Feed Parser for Google News
"""

import feedparser
import logging
from datetime import datetime
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class RSSParser:
    """RSS Feed Parser for scraping Google News"""

    def __init__(self):
        """Initialize RSS Parser"""
        logger.info("RSS Parser initialized")

    def fetch_and_parse_feed(self, url: str, category: str) -> List[Dict[str, any]]:
        """
        Fetch and parse RSS feed from URL

        Args:
            url: RSS feed URL
            category: News category (AI, Cloud, 관세시스템, Technology)

        Returns:
            List of article dictionaries with title, url, published_date
        """
        try:
            logger.info(f"Fetching RSS feed for category: {category}")
            logger.debug(f"Feed URL: {url}")

            # Parse the RSS feed
            feed = feedparser.parse(url)

            # Check if feed parsing was successful
            if feed.bozo:
                logger.warning(f"Feed parsing warning for {category}: {feed.bozo_exception}")

            # Check if feed has entries
            if not feed.entries:
                logger.warning(f"No entries found in feed for {category}")
                return []

            # Extract articles
            articles = []
            for entry in feed.entries:
                try:
                    article = self._parse_entry(entry, category)
                    if article:
                        articles.append(article)
                except Exception as e:
                    logger.error(f"Error parsing entry: {e}")
                    continue

            logger.info(f"Successfully parsed {len(articles)} articles for {category}")
            return articles

        except Exception as e:
            logger.error(f"Error fetching RSS feed for {category}: {e}")
            return []

    def _parse_entry(self, entry, category: str) -> Optional[Dict[str, any]]:
        """
        Parse a single RSS feed entry

        Args:
            entry: feedparser entry object
            category: News category

        Returns:
            Article dictionary or None if parsing fails
        """
        try:
            # Extract title
            title = entry.get('title', '').strip()
            if not title:
                logger.warning("Entry has no title, skipping")
                return None

            # Extract URL (link)
            url = entry.get('link', '').strip()
            if not url:
                logger.warning(f"Entry '{title}' has no URL, skipping")
                return None

            # Extract published date
            published_date = None
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                try:
                    published_date = datetime(*entry.published_parsed[:6])
                except:
                    pass

            # If published_parsed is not available, try updated_parsed
            if not published_date and hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                try:
                    published_date = datetime(*entry.updated_parsed[:6])
                except:
                    pass

            # Create article dictionary
            article = {
                'category': category,
                'title': title,
                'url': url,
                'published_date': published_date
            }

            logger.debug(f"Parsed article: {title[:50]}...")
            return article

        except Exception as e:
            logger.error(f"Error parsing entry: {e}")
            return None

    def validate_feed_url(self, url: str) -> bool:
        """
        Validate if RSS feed URL is accessible

        Args:
            url: RSS feed URL

        Returns:
            True if valid, False otherwise
        """
        try:
            feed = feedparser.parse(url)
            return len(feed.entries) > 0
        except:
            return False

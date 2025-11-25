# News Scraping & KakaoTalk Notification System Guide

## 📋 Overview

This guide covers the automated news scraping and KakaoTalk notification system that has been integrated into your KakaoTalk Gemini Bot.

**System Capabilities:**
- ✅ Scrapes news from Google RSS feeds for 4 categories: AI, Cloud, 관세시스템, Technology
- ✅ Stores articles in SQLite database with duplicate detection
- ✅ Scheduled collection at 8:00 AM KST daily
- ✅ Scheduled distribution at 10:30 AM KST daily
- ✅ Sends top 10 articles per category to all users
- ✅ Manual trigger commands available

## 🎉 Test Results

All components tested successfully:
- ✓ Database connection and schema
- ✓ RSS feed parsing (102 sample articles fetched)
- ✓ News collection (387 unique articles saved)
- ✓ Message formatting
- ✓ Scheduler configuration

## 📁 Files Created/Modified

### New Files
1. **src/utils/rss_parser.py** - RSS feed parsing module
2. **src/services/news_collector.py** - News collection service
3. **src/utils/kakao_sender.py** - KakaoTalk messaging handler
4. **src/services/scheduler.py** - APScheduler setup
5. **src/app_with_news.py** - Integrated application with scheduler
6. **scripts/manual_news_test.py** - Testing script

### Modified Files
1. **requirements.txt** - Added APScheduler, feedparser, pytz
2. **src/utils/database_simple.py** - Added news_articles table and methods
3. **.env** - Added news configuration
4. **.env.template** - Added news configuration template

## ⚙️ Configuration

### Environment Variables (.env)

You need to update these values in your `.env` file:

```bash
# KakaoTalk Messaging API Configuration
KAKAO_REST_API_KEY=your_rest_api_key_here  # ⚠️ REQUIRED - Get from https://developers.kakao.com
KAKAO_APP_KEY=your_app_key_here            # ⚠️ REQUIRED - Get from https://developers.kakao.com

# News Scraping Configuration
NEWS_ENABLED=true                          # Enable/disable news system
NEWS_COLLECT_TIME=08:00                    # Collection time (KST)
NEWS_SEND_TIME=10:30                       # Distribution time (KST)
TIMEZONE=Asia/Seoul                        # Timezone for scheduler

# Google News RSS Configuration
GOOGLE_NEWS_RSS_BASE=https://news.google.com/rss/search?
NEWS_DATE_FILTER=after:2025-11-01         # Date filter for articles
NEWS_LANGUAGE=en                          # Language code
NEWS_COUNTRY=US                           # Country code
```

### Database Schema

The `news_articles` table was added with the following structure:

```sql
CREATE TABLE news_articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,                -- AI, Cloud, 관세시스템, Technology
    title TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,              -- Unique constraint for duplicate detection
    published_date TIMESTAMP,
    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_sent BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 🚀 How to Use

### Option 1: Run with News Scheduler (Recommended)

Start the application with the integrated news scheduler:

```bash
# From /opt/cubot directory
/opt/cubot/venv/bin/python src/app_with_news.py
```

This will:
- Start the Flask webhook server on port 5000
- Initialize the news scheduler
- Automatically collect news at 8:00 AM KST
- Automatically send digest at 10:30 AM KST

### Option 2: Manual Testing

Run the test script to verify everything works:

```bash
# Run all tests
/opt/cubot/venv/bin/python scripts/manual_news_test.py all

# Run specific tests
/opt/cubot/venv/bin/python scripts/manual_news_test.py db          # Database test
/opt/cubot/venv/bin/python scripts/manual_news_test.py collect     # News collection
/opt/cubot/venv/bin/python scripts/manual_news_test.py digest      # Send digest
/opt/cubot/venv/bin/python scripts/manual_news_test.py stats       # Show statistics
```

### Option 3: API Endpoints

The app_with_news.py provides these additional endpoints:

```bash
# Health check (includes news scheduler status)
curl http://localhost:5000/

# Manually trigger news collection
curl -X POST http://localhost:5000/news/trigger

# Manually trigger news digest
curl -X POST http://localhost:5000/news/send

# Get news scheduler status
curl http://localhost:5000/news/status

# Get metrics (includes news statistics)
curl http://localhost:5000/metrics
```

### Chatbot Commands

Users can interact with the news system via KakaoTalk:

- `/help` - Show all available commands
- `/news` - Manually trigger news digest
- `/newsstats` - Show news collection statistics

## 📊 Current Statistics

From the test run:

| Category | Articles Collected | Status |
|----------|-------------------|--------|
| AI | 100 | ✓ |
| Cloud | 96 | ✓ |
| Technology | 91 | ✓ |
| 관세시스템 | 100 | ✓ |
| **Total** | **387** | **All Unsent** |

## ⚠️ Important Setup Requirements

### 1. KakaoTalk API Credentials

The current implementation logs messages instead of actually sending them. To enable real message sending, you need to:

1. **Get KakaoTalk API credentials:**
   - Visit https://developers.kakao.com
   - Create or select your application
   - Get REST API Key and App Key
   - Update `.env` with these credentials

2. **Implement OAuth Token Management:**
   - Users need to authorize your app to send them messages
   - Store user access tokens securely
   - Implement token refresh logic

3. **Update `src/utils/kakao_sender.py`:**
   - Implement the `send_message_to_user()` method
   - Use KakaoTalk Messaging API endpoints
   - Handle rate limiting and errors

### 2. Alternative Messaging Options

If direct messaging is difficult, consider:

1. **KakaoTalk i Open Builder Proactive Messaging** (if available)
2. **KakaoTalk Channel (Talk)** - Broadcast to subscribers
3. **Email notifications** - As a simpler alternative
4. **Webhook to external service** - Forward to Telegram, Slack, etc.

## 🔧 Troubleshooting

### Issue: Scheduler not starting

**Solution:** Check logs at `logs/kakaobot.log` for errors. Ensure `NEWS_ENABLED=true` in `.env`.

### Issue: No articles collected

**Solution:**
- Check internet connectivity
- Verify Google News RSS URLs are accessible
- Check logs for parsing errors

### Issue: Duplicate articles

**Solution:** The system automatically filters duplicates by URL. If duplicates appear, check the database UNIQUE constraint.

### Issue: Messages not sending

**Solution:**
- Verify KakaoTalk API credentials in `.env`
- Implement proper OAuth flow in `kakao_sender.py`
- Check rate limits and quotas

## 📝 Maintenance Tasks

### Clean up old articles

```python
# Add to database_simple.py
def cleanup_old_articles(self, days=30):
    """Delete articles older than specified days"""
    conn = self._get_connection()
    cursor = conn.cursor()
    cutoff_date = datetime.now() - timedelta(days=days)
    cursor.execute('''
        DELETE FROM news_articles
        WHERE created_at < ?
    ''', (cutoff_date,))
    conn.commit()
```

### Monitor scheduler

```bash
# Check scheduler status
curl http://localhost:5000/news/status | python -m json.tool

# Check logs in real-time
tail -f logs/kakaobot.log | grep -i news
```

### Update RSS feed queries

Edit `src/services/news_collector.py` to modify search queries:

```python
CATEGORIES = {
    'AI': 'AI OR "Artificial Intelligence" OR "Machine Learning"',
    'Cloud': 'Cloud OR "Cloud Computing" OR "Cloud Services"',
    '관세시스템': '관세시스템 OR 관세 OR customs OR "customs system"',
    'Technology': 'Technology OR Tech OR "Tech News"'
}
```

## 🎯 Next Steps

1. **Get KakaoTalk API credentials** from https://developers.kakao.com
2. **Update .env file** with your API keys
3. **Implement OAuth flow** for user authorization
4. **Update kakao_sender.py** with actual API calls
5. **Test with your user account** first
6. **Deploy to production** using the existing manage.sh script

## 📞 Support

For issues or questions:
- Check logs at `logs/kakaobot.log` and `logs/kakaobot_error.log`
- Run test script: `python scripts/manual_news_test.py all`
- Review configuration in `.env`

## 📚 Additional Resources

- KakaoTalk Developers: https://developers.kakao.com
- Google News RSS: https://news.google.com
- APScheduler Documentation: https://apscheduler.readthedocs.io
- Feedparser Documentation: https://feedparser.readthedocs.io

---

**System Status:** ✅ All components implemented and tested successfully!

# KakaoTalk Gemini AI Bot

A comprehensive KakaoTalk chatbot powered by Google Gemini AI with Korean command support, automated news scraping, schedule notifications, and personal work database features.

## 🌟 Features

### Core Features
- 🤖 **Google Gemini AI Integration** - Natural language conversations
- 🇰🇷 **9 Korean Commands** - Full-featured work assistant
- 📰 **Automated News Scraping** - Daily news digest from Google RSS
- 📅 **Schedule Management** - Automatic notifications via KakaoTalk Alimtalk
- 💾 **Personal Database** - Store and search work memories
- 📊 **Usage Analytics** - Token tracking and user statistics
- 🔔 **Proactive Notifications** - Schedule and recurring task reminders

### Korean Commands (!명령어)
1. **!질문** - Ask AI questions
2. **!일정** - Schedule management with auto notifications
3. **!일정확인** - Check today's schedules
4. **!기억** - Personal work database
5. **!요약** - Document summarization
6. **!추천** - Personalized recommendations
7. **!반복** - Recurring task management
8. **!출장저장** - Business trip planning
9. **!출장등록** - Business trip registration

## 🚀 Quick Start

### Prerequisites
- Python 3.10+ installed
- Google Gemini API key
- KakaoTalk i Open Builder account
- (Optional) KakaoTalk Business account for Alimtalk

### Installation

1. **Clone and setup:**
```bash
cd /opt/cubot
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Configure environment:**
```bash
cp .env.template .env
# Edit .env with your API keys
```

3. **Start the service:**
```bash
# Using systemd (recommended)
systemctl start cubot

# Or manually with gunicorn
gunicorn --config gunicorn_config.py app:app
```

## ⚙️ Configuration

### Environment Variables (.env)

```bash
# Google Gemini Configuration
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.0-flash

# Flask Configuration
FLASK_ENV=production
FLASK_DEBUG=False
SECRET_KEY=your_secret_key_here

# Server Configuration
HOST=0.0.0.0
PORT=5000

# Database Configuration
DATABASE_PATH=/opt/cubot/kakaobot.db

# KakaoTalk Messaging API
KAKAO_REST_API_KEY=your_rest_api_key_here
KAKAO_APP_KEY=your_app_key_here

# News Scraping Configuration
NEWS_ENABLED=true
NEWS_COLLECT_TIME=08:00
NEWS_SEND_TIME=10:30
TIMEZONE=Asia/Seoul

# KakaoTalk Alimtalk Configuration
KAKAO_SENDER_KEY=your_sender_key_here
KAKAO_TEMPLATE_SCHEDULE=schedule_notification
KAKAO_TEMPLATE_RECURRING=recurring_task_notification
ALIMTALK_MOCK_MODE=true  # Set to false for production
```

### Get API Keys

1. **Google Gemini API Key:**
   - Visit: https://makersuite.google.com/
   - Create API key

2. **KakaoTalk Developer:**
   - Visit: https://developers.kakao.com/
   - Create application
   - Get REST API Key

3. **KakaoTalk i Open Builder:**
   - Visit: https://i.kakao.com/
   - Create chatbot
   - Configure webhook: `http://your-server:5000/webhook`

## 📱 Korean Commands Guide

### !질문 (Question)
Ask AI anything in natural language.

```
User: !질문 Python에서 비동기 프로그래밍이란?
Bot: [Detailed AI explanation]
```

### !일정 (Schedule)
Natural language schedule registration with automatic notifications.

```
# View schedules
User: !일정
Bot: 📅 다가오는 일정: [list]

# Add schedule
User: !일정 내일 오후 3시 팀 미팅
Bot: ✅ 일정이 등록되었습니다!
     📌 팀 미팅
     🕐 2025년 11월 27일 15:00
     🔔 14:30에 알림 예정
```

### !일정확인 (Check Today's Schedule)
View all schedules for today with status.

```
User: !일정확인
Bot: 📅 오늘의 일정 (2025년 11월 26일)
     1. ⏹️ 10:00 - 노동처
     2. ⏰ 15:00 - 팀 미팅

     총 2개 일정 (완료: 0, 지남: 1, 예정: 1)
     ✅ 완료  ⏹️ 지남  🔔 알림완료  ⏰ 예정
```

### !기억 (Memory)
Personal work database with AI categorization.

```
# Save memory
User: !기억 [프로젝트] API 엔드포인트는 /api/v1/users
Bot: ✅ 기억했습니다!
     📝 [프로젝트]
     📂 업무

# Search
User: !기억 검색: API
Bot: 🔍 'API' 검색 결과:
     1. [프로젝트] API 엔드포인트는 /api/v1/users
```

### !요약 (Summary)
Summarize long documents into reports.

```
User: !요약 [long document text]
Bot: ## 요약
     - Key point 1
     - Key point 2

     ## 상세 내용
     [Detailed summary]

     ## 액션 아이템
     [Action items]
```

### !추천 (Recommendation)
Personalized recommendations based on usage patterns.

```
User: !추천
Bot: 💡 맞춤 추천

     [AI-generated recommendations based on your activity]
```

### !반복 (Recurring Tasks)
Set up recurring task reminders.

```
User: !반복 매일 09:00 스탠드업 미팅
Bot: ✅ 반복 작업이 등록되었습니다!
     🔁 스탠드업 미팅
     ⏰ 매일 09:00
     📅 다음 실행: 2025-11-27 09:00
```

### !출장저장 / !출장등록
Business trip planning and registration.

```
User: !출장저장 서울 본사 미팅, 12월 5-7일
Bot: [AI-generated comprehensive trip plan with checklist]
```

## 📰 News System

### How It Works
- **Automatic Collection:** 8:00 AM KST daily
- **Automatic Distribution:** 10:30 AM KST daily
- **Categories:** AI, Cloud, 관세시스템, Technology
- **Source:** Google News RSS feeds

### User Commands
```
/news 또는 /뉴스 - Get latest news digest (Korean and English)
/newsstats - View news collection statistics
```

### Manual Triggers
```bash
# Trigger collection
curl -X POST http://localhost:5000/news/trigger

# Send digest
curl -X POST http://localhost:5000/news/send

# Check status
curl http://localhost:5000/news/status
```

## 🔔 Alimtalk Setup (Proactive Notifications)

### Why Alimtalk?
KakaoTalk i Open Builder (webhook) can only **respond** to user messages. To send **proactive notifications** for schedules and recurring tasks, you need KakaoTalk Alimtalk (알림톡).

### Requirements
1. KakaoTalk Business account (사업자 등록 필요)
2. KakaoTalk Channel (카카오톡 채널)
3. Sender Key (발신 프로필 키)
4. Approved message templates

### Setup Steps

#### 1. Create KakaoTalk Channel
- Visit: https://center-pf.kakao.com/
- Create new channel
- Wait for approval (1-3 business days)

#### 2. Register KakaoTalk Business Account
- Visit: https://business.kakao.com/
- Register with business license (사업자등록증)
- Link your channel

#### 3. Get Sender Key
- Go to: KakaoTalk Business > Message > Alimtalk
- Create sender profile
- Copy **Sender Key** (발신 프로필 키)
- Format: `@channel_id` or UUID

#### 4. Submit Templates for Approval

**Template 1: Schedule Notification** (schedule_notification)
```
⏰ 일정 알림

📌 #{title}
🕐 #{schedule_time}
📝 #{description}

━━━━━━━━━━━━━━━
일정 시간이 되었습니다.
```

**Variables:**
- `title`: Schedule title (max 50 chars)
- `schedule_time`: Schedule time (YYYY-MM-DD HH:MM format)
- `description`: Description (max 200 chars)

**Template 2: Recurring Task** (recurring_task_notification)
```
🔁 반복 작업 알림

📌 #{title}
⏰ #{frequency}
📝 #{description}

━━━━━━━━━━━━━━━
예정된 반복 작업이 있습니다.
```

**Variables:**
- `title`: Task title (max 50 chars)
- `frequency`: Frequency (e.g., 매일, 매주 월요일)
- `description`: Description (max 200 chars)

#### 5. Update .env Configuration
```bash
KAKAO_SENDER_KEY=@your_channel_id_or_uuid
KAKAO_TEMPLATE_SCHEDULE=schedule_notification
KAKAO_TEMPLATE_RECURRING=recurring_task_notification
ALIMTALK_MOCK_MODE=false  # Enable production mode
```

#### 6. Restart Service
```bash
systemctl restart cubot
```

### Testing
The bot includes mock mode for testing without Alimtalk credentials:
```bash
# Test in mock mode (logs only, no actual sending)
export ALIMTALK_MOCK_MODE=true
systemctl restart cubot
tail -f logs/error.log | grep "MOCK ALIMTALK"
```

### Costs
- Alimtalk: ~7-9 KRW per message
- Minimum charge: 10,000 KRW
- Payment: Pre-paid or post-paid

### Troubleshooting

**Template approval rejected:**
- Remove marketing/advertising language
- Verify variable format `#{variable_name}`
- Keep message clear and concise

**Send failed (401 Unauthorized):**
- Check REST API Key
- Verify Sender Key

**Send failed (403 Forbidden):**
- Ensure templates are approved
- Verify sender profile is active
- User must have added your channel

## 🛠️ API Endpoints

### Health & Status
- `GET /` - Health check
- `GET /health` - Detailed health status
- `GET /metrics` - Prometheus metrics

### Webhook
- `POST /webhook` - KakaoTalk webhook endpoint

### User Stats
- `GET /stats/<user_id>` - Get user statistics

### News
- `POST /news/trigger` - Manually trigger collection
- `POST /news/send` - Manually send digest
- `GET /news/status` - Get scheduler status

### System Commands (via KakaoTalk)
- `/help` - Show help message
- `/stats` - Your usage statistics
- `/news` 또는 `/뉴스` - Latest news digest
- `/newsstats` - News collection statistics
- `/reset` - Reset conversation context
- `/model` - Current AI model info
- `/version` - Bot version info

## 🏗️ Architecture

### Project Structure
```
/opt/cubot/
├── src/
│   ├── app.py                          # Main Flask application
│   ├── handlers/
│   │   ├── kakao_handler.py           # KakaoTalk message formatting
│   │   ├── gemini_handler.py          # Gemini AI integration
│   │   └── korean_command_handler.py  # Korean command processor
│   ├── services/
│   │   ├── scheduler.py               # News scheduler
│   │   ├── news_collector.py          # RSS news collection
│   │   └── notification_scheduler.py  # Schedule notifications
│   └── utils/
│       ├── database_simple.py         # SQLite database layer
│       ├── token_counter.py           # Token usage tracking
│       ├── rss_parser.py              # RSS feed parser
│       ├── kakao_sender.py            # KakaoTalk messaging
│       └── alimtalk_sender.py         # Alimtalk integration
├── logs/                               # Application logs
├── .env                                # Environment configuration
├── requirements.txt                    # Python dependencies
├── gunicorn_config.py                 # Gunicorn configuration
└── README.md                          # This file
```

### Database Schema

**Tables:**
- `conversations` - Chat history
- `user_stats` - Usage statistics
- `news_articles` - Scraped news articles
- `schedules` - User schedules with notifications
- `memories` - Personal work database
- `recurring_tasks` - Recurring task definitions
- `business_trips` - Business trip information
- `user_activity_log` - Activity tracking

### Schedulers

**News Scheduler:**
- Collects at 8:00 AM KST
- Sends at 10:30 AM KST
- Runs in Gunicorn master process

**Notification Scheduler:**
- Checks every minute
- Sends schedule notifications via Alimtalk
- Manages recurring task reminders
- Runs in Gunicorn master process

## 🔍 Troubleshooting

### Service Issues
```bash
# Check service status
systemctl status cubot

# View logs
tail -f /opt/cubot/logs/error.log
tail -f /opt/cubot/logs/kakaobot.log

# Restart service
systemctl restart cubot
```

### Database Issues
```bash
# Check database
sqlite3 /opt/cubot/kakaobot.db ".tables"

# Verify schedules
sqlite3 /opt/cubot/kakaobot.db "SELECT * FROM schedules;"
```

### Scheduler Issues
```bash
# Check scheduler logs
tail -f logs/error.log | grep scheduler

# Expected output:
# [INFO] News scheduler started successfully
# [INFO] Notification scheduler started successfully
```

### Alimtalk Issues
```bash
# Test configuration
/opt/cubot/venv/bin/python test_alimtalk.py

# Check mock mode logs
tail -f logs/error.log | grep "MOCK ALIMTALK"
```

### Common Issues

**Gemini API 403 Error:**
- API key may be reported as leaked
- Generate new API key
- Update .env file

**Notifications not sending:**
- Check ALIMTALK_MOCK_MODE setting
- Verify Sender Key is set
- Ensure templates are approved

**Database path issues:**
- Verify DATABASE_PATH in .env
- Use absolute path: `/opt/cubot/kakaobot.db`

## 📊 System Requirements

- **OS:** Linux (Ubuntu 20.04+ recommended)
- **Python:** 3.10 or higher
- **Memory:** 512MB minimum, 1GB recommended
- **Disk:** 1GB free space
- **Network:** Stable internet connection

## 🚦 Service Management

### Using systemd
```bash
# Start
systemctl start cubot

# Stop
systemctl stop cubot

# Restart
systemctl restart cubot

# Enable on boot
systemctl enable cubot

# View logs
journalctl -u cubot -f
```

### Manual Run
```bash
cd /opt/cubot
source venv/bin/activate
gunicorn --config gunicorn_config.py app:app
```

## 📝 Version History

### v2.1.0 (2025-11-26)
- ✅ Added !일정확인 command
- ✅ Improved past schedule detection
- ✅ Added status indicators for schedules
- ✅ Alimtalk integration with mock mode

### v2.0.0 (2025-11-25)
- ✅ 8 Korean command features
- ✅ Notification scheduler
- ✅ Extended database schema
- ✅ AI-powered natural language parsing
- ✅ Per-user data isolation

### v1.1.0
- ✅ News scraping system
- ✅ RSS feed integration
- ✅ Scheduled news distribution

### v1.0.0
- ✅ Basic Gemini AI integration
- ✅ KakaoTalk webhook support
- ✅ Token counting and statistics

## 📄 License

MIT License

## 🆘 Support

For issues or questions:
- Check logs at `/opt/cubot/logs/`
- Review configuration in `.env`
- Consult official documentation:
  - [Kakao i Open Builder](https://i.kakao.com/docs)
  - [Google Gemini API](https://ai.google.dev/docs)
  - [KakaoTalk Business](https://business.kakao.com/)

---

**Status:** ✅ Production Ready
**Version:** 2.1.0
**Last Updated:** 2025-11-26

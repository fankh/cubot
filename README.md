# KakaoTalk Gemini Token Counter Bot

A KakaoTalk chatbot powered by Google Gemini AI with token usage tracking.

## Features

- ?쨼 Google Gemini AI integration
- ?뱤 Real-time token counting
- ?뮶 Conversation history storage
- ?뱢 Usage statistics tracking
- ?뵕 KakaoTalk i Open Builder integration
- ?맫 Docker support (optional)

## Quick Start

### 1. Prerequisites

- Python 3.10+ installed
- Google Gemini API key
- KakaoTalk Business Channel

### 2. Installation

Run the setup script:
\\\atch
setup.bat
\\\

### 3. Configuration

Edit \.env\ file with your API keys:
\\\
GEMINI_API_KEY=your_gemini_api_key_here
\\\

Get your Gemini API key from: https://makersuite.google.com/

### 4. Run the Bot

\\\atch
run.bat
\\\

Or manually:
\\\atch
venv\Scripts\activate
python src\app.py
\\\

The server will start on http://localhost:5000

## KakaoTalk Setup

1. Go to [Kakao i Open Builder](https://i.kakao.com/)
2. Create a new chatbot
3. Add a skill with webhook URL: \http://your-server:5000/webhook\
4. Test in KakaoTalk!

## Commands

- \/help\ - Show help message
- \/stats\ - Show your usage statistics
- Any other message - Chat with Gemini AI

## API Endpoints

- \GET /\ - Health check
- \POST /webhook\ - KakaoTalk webhook
- \GET /stats/<user_id>\ - Get user statistics

## Troubleshooting

### Python 3.13 Compatibility
If you're using Python 3.13 and encounter SQLAlchemy errors, the app will automatically use the simplified database module.

### Module Not Found Errors
Make sure virtual environment is activated:
\\\atch
venv\Scripts\activate
\\\

### API Key Issues
- Check your Gemini API key is correct
- Ensure you have API access enabled
- Check API quotas and limits

## Project Structure

\\\
kakao-gpt-token-bot/
?쒋?? src/
??  ?쒋?? app.py                 # Main application
??  ?쒋?? handlers/
??  ??  ?쒋?? kakao_handler.py   # KakaoTalk formatting
??  ??  ?붴?? gemini_handler.py  # Gemini AI integration
??  ?붴?? utils/
??      ?쒋?? token_counter.py   # Token counting
??      ?쒋?? database.py        # SQLAlchemy database
??      ?붴?? database_simple.py # Fallback for Python 3.13
?쒋?? logs/                      # Application logs
?쒋?? .env.template             # Environment template
?쒋?? requirements.txt          # Python dependencies
?쒋?? setup.bat                 # Setup script
?붴?? run.bat                   # Run script
\\\

## Support

For issues or questions:
- [Kakao i Open Builder Docs](https://i.kakao.com/docs)
- [Google Gemini API Docs](https://ai.google.dev/docs)

## License

MIT License

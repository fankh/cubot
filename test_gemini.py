import os
import requests
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

if not GEMINI_API_KEY or GEMINI_API_KEY == 'your_gemini_api_key_here':
    print("ERROR: Please set your actual GEMINI_API_KEY in .env file")
    print("Get your API key from: https://makersuite.google.com/")
    exit(1)

# Test Gemini API
url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={GEMINI_API_KEY}"

payload = {
    "contents": [{
        "parts": [{"text": "Say hello in Korean"}]
    }]
}

response = requests.post(url, json=payload)

if response.status_code == 200:
    result = response.json()
    print("✅ Gemini API is working!")
    print("Response:", result['candidates'][0]['content']['parts'][0]['text'])
else:
    print("❌ Gemini API error:", response.status_code)
    print(response.text)

import os
import requests
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

if not GEMINI_API_KEY or GEMINI_API_KEY == 'your_gemini_api_key_here':
    print("ERROR: Please set your actual GEMINI_API_KEY in .env file")
    exit(1)

# Try different model names
models_to_try = [
    "gemini-1.5-flash",
    "gemini-1.5-flash-latest",
    "gemini-1.5-pro", 
    "gemini-1.5-pro-latest",
    "gemini-1.0-pro",
    "gemini-1.0-pro-latest"
]

working_model = None

for model in models_to_try:
    print(f"Trying model: {model}")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
    
    payload = {
        "contents": [{
            "parts": [{"text": "Say hello"}]
        }]
    }
    
    response = requests.post(url, json=payload)
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Model {model} is working!")
        print("Response:", result['candidates'][0]['content']['parts'][0]['text'])
        working_model = model
        break
    else:
        print(f"❌ Model {model} failed with status {response.status_code}")

if working_model:
    print(f"\n✅ SUCCESS! Use this model: {working_model}")
    print(f"Update your .env file:")
    print(f"GEMINI_MODEL={working_model}")
else:
    print("\n❌ No working model found. Please check your API key.")

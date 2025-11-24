import os
import requests
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

if not GEMINI_API_KEY or GEMINI_API_KEY == 'your_gemini_api_key_here':
    print("ERROR: Please set your actual GEMINI_API_KEY in .env file")
    exit(1)

# List available models
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"

response = requests.get(url)

if response.status_code == 200:
    result = response.json()
    print("Available Gemini Models:")
    print("=" * 50)
    for model in result.get('models', []):
        print(f"Model: {model['name']}")
        print(f"  Display Name: {model.get('displayName', 'N/A')}")
        print(f"  Supported Methods: {model.get('supportedGenerationMethods', [])}")
        print()
else:
    print("Error:", response.status_code)
    print(response.text)

import requests
import json

url = "http://localhost:5000/webhook"

payload = {
    "userRequest": {
        "user": {"id": "test_user"},
        "utterance": "Hello"
    }
}

response = requests.post(url, json=payload)

if response.status_code == 200:
    result = response.json()
    text = result['template']['outputs'][0]['simpleText']['text']
    
    print("Bot response:")
    print(text)
    print("\n" + "="*50)
    
    if "Token" in text or "tokens" in text:
        print("WARNING: Token statistics still visible!")
    else:
        print("SUCCESS: Token statistics removed!")
else:
    print("Error:", response.status_code)

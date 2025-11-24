# -*- coding: utf-8 -*-
import requests
import json

# Test webhook with updated model
url = "http://localhost:5000/webhook"

payload = {
    "userRequest": {
        "user": {
            "id": "test_user",
            "type": "accountId"
        },
        "utterance": "Hello, are you working now?"
    }
}

response = requests.post(url, json=payload)

if response.status_code == 200:
    result = response.json()
    print("SUCCESS: Bot is working with new model!")
    
    # Extract the text from response
    if 'template' in result and 'outputs' in result['template']:
        text = result['template']['outputs'][0]['simpleText']['text']
        print("\nBot response:")
        print(text)
else:
    print("ERROR: Bot error:", response.status_code)
    print(response.text)

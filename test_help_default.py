# -*- coding: utf-8 -*-
import requests
import json

url = "http://localhost:5000/webhook"

print("KakaoTalk Bot Test - Help Manual Default")
print("=" * 50)

# Test 1: Random message (should show help)
print("\nTest 1: Random message")
print("-" * 30)
payload = {
    "userRequest": {
        "user": {"id": "test_user"},
        "utterance": "안녕하세요"
    }
}
response = requests.post(url, json=payload)
if response.status_code == 200:
    result = response.json()
    text = result['template']['outputs'][0]['simpleText']['text']
    print("User: 안녕하세요")
    print("Bot Response:")
    print(text)

# Test 2: !도움말 command
print("\n" + "=" * 50)
print("Test 2: !도움말 command")
print("-" * 30)
payload = {
    "userRequest": {
        "user": {"id": "test_user"},
        "utterance": "!도움말"
    }
}
response = requests.post(url, json=payload)
if response.status_code == 200:
    result = response.json()
    text = result['template']['outputs'][0]['simpleText']['text']
    print("User: !도움말")
    print("Bot Response:")
    print(text)

# Test 3: !통계 command
print("\n" + "=" * 50)
print("Test 3: !통계 command")
print("-" * 30)
payload = {
    "userRequest": {
        "user": {"id": "test_user"},
        "utterance": "!통계"
    }
}
response = requests.post(url, json=payload)
if response.status_code == 200:
    result = response.json()
    text = result['template']['outputs'][0]['simpleText']['text']
    print("User: !통계")
    print("Bot Response:")
    print(text)

# Test 4: !질문 with content
print("\n" + "=" * 50)
print("Test 4: !질문 with actual question")
print("-" * 30)
payload = {
    "userRequest": {
        "user": {"id": "test_user"},
        "utterance": "!질문 1+1은?"
    }
}
response = requests.post(url, json=payload)
if response.status_code == 200:
    result = response.json()
    text = result['template']['outputs'][0]['simpleText']['text']
    print("User: !질문 1+1은?")
    print("Bot Response:")
    print(text[:200] + "..." if len(text) > 200 else text)

# Test 5: Empty !질문
print("\n" + "=" * 50)
print("Test 5: Empty !질문")
print("-" * 30)
payload = {
    "userRequest": {
        "user": {"id": "test_user"},
        "utterance": "!질문"
    }
}
response = requests.post(url, json=payload)
if response.status_code == 200:
    result = response.json()
    text = result['template']['outputs'][0]['simpleText']['text']
    print("User: !질문")
    print("Bot Response:")
    print(text)

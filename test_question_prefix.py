# -*- coding: utf-8 -*-
import requests
import json

url = "http://localhost:5000/webhook"

# Test 1: Message without !질문 prefix
print("Test 1: Message without prefix")
print("-" * 50)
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
    print("Response:", text)
print()

# Test 2: Message with !질문 but no content
print("Test 2: !질문 with no content")
print("-" * 50)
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
    print("Response:", text)
print()

# Test 3: Proper question with !질문
print("Test 3: Proper question with !질문")
print("-" * 50)
payload = {
    "userRequest": {
        "user": {"id": "test_user"},
        "utterance": "!질문 파이썬이 뭐야?"
    }
}
response = requests.post(url, json=payload)
if response.status_code == 200:
    result = response.json()
    text = result['template']['outputs'][0]['simpleText']['text']
    print("Response:", text[:200])  # Show first 200 chars
print()

# Test 4: Another format test
print("Test 4: Question with spaces")
print("-" * 50)
payload = {
    "userRequest": {
        "user": {"id": "test_user"},
        "utterance": "!질문   오늘 날씨는 어때?"
    }
}
response = requests.post(url, json=payload)
if response.status_code == 200:
    result = response.json()
    text = result['template']['outputs'][0]['simpleText']['text']
    print("Response:", text[:200])

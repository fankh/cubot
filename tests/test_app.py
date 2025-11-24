"""
Test cases for Flask application
"""

import pytest
import json
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_health_check(client):
    """Test health check endpoint"""
    response = client.get('/')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'healthy'
    assert 'Gemini' in data['service']

def test_webhook_endpoint_help(client):
    """Test webhook endpoint with help command"""
    test_payload = {
        "userRequest": {
            "user": {
                "id": "test_user_123"
            },
            "utterance": "/help"
        }
    }
    
    response = client.post('/webhook',
                          json=test_payload,
                          content_type='application/json')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'version' in data
    assert 'template' in data
    assert '?꾩?留? in str(data)

def test_webhook_endpoint_stats(client):
    """Test webhook endpoint with stats command"""
    test_payload = {
        "userRequest": {
            "user": {
                "id": "test_user_123"
            },
            "utterance": "/stats"
        }
    }
    
    response = client.post('/webhook',
                          json=test_payload,
                          content_type='application/json')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'version' in data
    assert '?듦퀎' in str(data)

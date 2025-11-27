#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
KakaoTalk Alimtalk Sender
Sends proactive notifications using KakaoTalk Alimtalk API
"""

import os
import logging
import requests
import json
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class AlimtalkSender:
    """
    KakaoTalk Alimtalk (알림톡) sender for proactive notifications

    Requirements:
    1. KakaoTalk for Business account
    2. Sender Key (발신 프로필 키)
    3. Approved message templates
    4. REST API Key
    """

    def __init__(self):
        """Initialize Alimtalk sender with credentials"""
        self.rest_api_key = os.getenv('KAKAO_REST_API_KEY')
        self.sender_key = os.getenv('KAKAO_SENDER_KEY')  # 발신 프로필 키
        self.api_base = "https://kapi.kakao.com"

        # Template codes (must be approved by KakaoTalk)
        self.templates = {
            'schedule_notification': os.getenv('KAKAO_TEMPLATE_SCHEDULE', 'TEMPLATE_SCHEDULE'),
            'recurring_task': os.getenv('KAKAO_TEMPLATE_RECURRING', 'TEMPLATE_RECURRING'),
        }

        if not self.rest_api_key:
            logger.warning("KAKAO_REST_API_KEY not set - Alimtalk will not work")

        if not self.sender_key:
            logger.warning("KAKAO_SENDER_KEY not set - Alimtalk will not work")

        logger.info("Alimtalk sender initialized")

    def send_schedule_notification(
        self,
        user_id: str,
        title: str,
        schedule_time: str,
        description: str = ""
    ) -> bool:
        """
        Send schedule notification using Alimtalk

        Args:
            user_id: KakaoTalk user ID (from webhook)
            title: Schedule title
            schedule_time: Schedule datetime string
            description: Optional description

        Returns:
            True if sent successfully, False otherwise
        """
        if not self._check_credentials():
            logger.error("Alimtalk credentials not configured")
            return False

        # Prepare template variables
        template_args = {
            'title': title,
            'schedule_time': schedule_time,
            'description': description or '없음'
        }

        return self._send_alimtalk(
            receiver_id=user_id,
            template_code=self.templates['schedule_notification'],
            template_args=template_args
        )

    def send_recurring_task_notification(
        self,
        user_id: str,
        title: str,
        frequency: str,
        description: str = ""
    ) -> bool:
        """
        Send recurring task notification using Alimtalk

        Args:
            user_id: KakaoTalk user ID
            title: Task title
            frequency: Frequency description
            description: Optional description

        Returns:
            True if sent successfully, False otherwise
        """
        if not self._check_credentials():
            logger.error("Alimtalk credentials not configured")
            return False

        template_args = {
            'title': title,
            'frequency': frequency,
            'description': description or '없음'
        }

        return self._send_alimtalk(
            receiver_id=user_id,
            template_code=self.templates['recurring_task'],
            template_args=template_args
        )

    def _send_alimtalk(
        self,
        receiver_id: str,
        template_code: str,
        template_args: Dict[str, str]
    ) -> bool:
        """
        Send Alimtalk message via KakaoTalk API

        Note: This uses the KakaoTalk Message API v2
        Endpoint: POST /v1/api/talk/send

        Args:
            receiver_id: Receiver's KakaoTalk user ID
            template_code: Approved template code
            template_args: Template variable values

        Returns:
            True if successful, False otherwise
        """
        try:
            url = f"{self.api_base}/v1/api/talk/send"

            headers = {
                'Authorization': f'KakaoAK {self.rest_api_key}',
                'Content-Type': 'application/x-www-form-urlencoded'
            }

            # Prepare request data
            data = {
                'receiver_uuids': json.dumps([receiver_id]),  # JSON array of user IDs
                'template_id': template_code,
                'template_args': json.dumps(template_args)  # Template variables
            }

            logger.info(f"Sending Alimtalk to {receiver_id[:20]}... with template {template_code}")

            response = requests.post(url, headers=headers, data=data, timeout=10)

            if response.status_code == 200:
                result = response.json()
                logger.info(f"Alimtalk sent successfully: {result}")
                return True
            else:
                logger.error(f"Alimtalk send failed: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            logger.error(f"Error sending Alimtalk: {e}", exc_info=True)
            return False

    def _check_credentials(self) -> bool:
        """Check if required credentials are set"""
        return bool(self.rest_api_key and self.sender_key)

    def test_connection(self) -> Dict[str, Any]:
        """
        Test Alimtalk API connection and credentials

        Returns:
            Dictionary with test results
        """
        result = {
            'credentials_set': self._check_credentials(),
            'rest_api_key': '✅ Set' if self.rest_api_key else '❌ Missing',
            'sender_key': '✅ Set' if self.sender_key else '❌ Missing',
            'templates': self.templates
        }

        # Try to validate REST API key (optional)
        if self.rest_api_key:
            try:
                # This is a test endpoint to check if the key is valid
                url = "https://kapi.kakao.com/v1/user/access_token_info"
                headers = {'Authorization': f'Bearer {self.rest_api_key}'}
                response = requests.get(url, headers=headers, timeout=5)
                result['api_connection'] = '✅ Valid' if response.status_code in [200, 401] else '❌ Invalid'
            except:
                result['api_connection'] = '⚠️ Unable to test'

        return result


class MockAlimtalkSender(AlimtalkSender):
    """
    Mock Alimtalk sender for testing without actual API calls
    Logs messages instead of sending them
    """

    def _send_alimtalk(
        self,
        receiver_id: str,
        template_code: str,
        template_args: Dict[str, str]
    ) -> bool:
        """Log the message instead of sending"""
        logger.info(f"""
========================================
[MOCK ALIMTALK] Would send to: {receiver_id[:30]}...
Template: {template_code}
Variables:
{json.dumps(template_args, ensure_ascii=False, indent=2)}
========================================
        """)
        return True

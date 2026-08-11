"""Tencent Meeting API Client."""
import hashlib
import hmac
import time
import uuid
import random
import requests
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


class TencentMeetingClient:
    BASE_URL = 'https://api.meeting.qq.com/v1'

    @classmethod
    def create_meeting(cls, subject, start_time, end_time):
        """创建腾讯会议"""
        app_id = settings.TENCENT_MEETING_APP_ID or 'test_app_id'
        app_secret = settings.TENCENT_MEETING_APP_SECRET or 'test_secret'
        timestamp = str(int(time.time()))
        nonce = str(uuid.uuid4())
        signature = cls._sign(app_id, app_secret, timestamp, nonce)

        payload = {
            'subject': subject,
            'type': 0,
            'start_time': start_time,
            'end_time': end_time,
            'password': ''.join(random.choices('0123456789', k=6)),
            'settings': {'mute_enable_join': True, 'allow_unmute_self': True}
        }

        # 模拟创建（实际调用腾讯会议API）
        logger.info(f'Creating meeting: {payload}')
        return {
            'meeting_id': f'mtg_{uuid.uuid4().hex[:12]}',
            'password': payload['password'],
            'join_url': f'https://meeting.tencent.com/dm/{uuid.uuid4().hex[:16]}',
        }

    @classmethod
    def _sign(cls, app_id, app_secret, timestamp, nonce):
        raw = f'{timestamp}{nonce}{app_id}'
        return hmac.new(app_secret.encode(), raw.encode(), hashlib.sha256).hexdigest()

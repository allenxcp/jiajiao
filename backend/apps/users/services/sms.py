# -*- coding: utf-8 -*-
"""阿里云短信验证码服务"""
import json
import logging

from alibabacloud_tea_openapi import models as open_api_models
from alibabacloud_dypnsapi20170525.client import Client as Dypnsapi20170525Client
from alibabacloud_dypnsapi20170525 import models as dypnsapi_20170525_models
from alibabacloud_tea_util import models as util_models

from apps.admin_panel.models import get_config

logger = logging.getLogger(__name__)


class SmsService:
    """阿里云 Dypnsapi 短信验证码服务封装"""

    @staticmethod
    def _create_client() -> Dypnsapi20170525Client:
        """根据系统配置创建阿里云客户端"""
        access_key_id = get_config('sms_access_key_id', '')
        access_key_secret = get_config('sms_access_key_secret', '')
        endpoint = get_config('sms_endpoint', 'dypnsapi.aliyuncs.com')

        if not access_key_id or not access_key_secret:
            raise ValueError('短信服务 AccessKey 未配置')

        config = open_api_models.Config(
            access_key_id=access_key_id,
            access_key_secret=access_key_secret,
        )
        config.endpoint = endpoint
        return Dypnsapi20170525Client(config)

    @classmethod
    def send_verify_code(cls, phone: str, code: str, expire_minutes: int = 5) -> dict:
        """
        发送短信验证码

        :param phone: 手机号
        :param code: 验证码
        :param expire_minutes: 过期时间（分钟），用于模板变量
        :return: 阿里云接口响应字典
        """
        sign_name = get_config('sms_sign_name', '')
        template_code = get_config('sms_template_code', '')

        if not sign_name or not template_code:
            raise ValueError('短信签名或模板代码未配置')

        client = cls._create_client()
        template_param = json.dumps({'code': code, 'min': str(expire_minutes)})
        request = dypnsapi_20170525_models.SendSmsVerifyCodeRequest(
            sign_name=sign_name,
            template_code=template_code,
            template_param=template_param,
            phone_number=phone,
        )
        runtime = util_models.RuntimeOptions()
        resp = client.send_sms_verify_code_with_options(request, runtime)
        return resp.to_map() if hasattr(resp, 'to_map') else {'body': str(resp)}

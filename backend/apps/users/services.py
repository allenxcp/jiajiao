"""用户业务逻辑层 — 从 views.py 下沉"""
import json
import logging
import uuid
from django.db import transaction, IntegrityError
from django.core.cache import cache
from apps.users.models import User, TeacherProfile, StudentProfile
from apps.accounts.models import UserCache
from apps.admin_panel.models import get_config
from common.utils.helpers import safe_json_parse

from alibabacloud_tea_openapi import models as open_api_models
from alibabacloud_dypnsapi20170525.client import Client as Dypnsapi20170525Client
from alibabacloud_dypnsapi20170525 import models as dypnsapi_20170525_models
from alibabacloud_tea_util import models as util_models

logger = logging.getLogger(__name__)


# 教师资料字段列表（供GET/PUT复用）
TEACHER_PROFILE_FIELDS = [
    'gender', 'birth_year', 'province', 'city',
    'education', 'major', 'graduate_school', 'graduation_year',
    'teaching_years', 'teach_type', 'price_min', 'price_max', 'introduction',
    'teaching_cases', 'id_type', 'id_number', 'id_card_front', 'id_card_back',
    'use_teacher_title',
]

TEACHER_JSON_FIELDS = [
    'subjects', 'grade_levels', 'available_times',
    'certification_images', 'edu_images', 'exp_images',
]

# 前端字段名 → 模型字段名映射
FIELD_NAME_MAPPING = {
    'school': 'graduate_school',
    'degree': 'education',
    'advantage': 'introduction',
    'grades': 'grade_levels',
}


def get_user_profile_data(user):
    """组装用户完整资料（含教师/学生Profile）— 替代views中80行重复代码"""
    from apps.users.serializers import UserSerializer, StudentProfileSerializer
    data = UserSerializer(user).data

    tp = getattr(user, 'teacher_profile', None)
    if tp:
        for field in TEACHER_PROFILE_FIELDS + TEACHER_JSON_FIELDS:
            data[field] = getattr(tp, field, '') or ''
        data['audit_status'] = tp.audit_status
        data['audit_remark'] = tp.audit_remark

    sp = getattr(user, 'student_profile', None)
    if sp:
        data['student_profile'] = StudentProfileSerializer(sp).data

    return data


@transaction.atomic
def update_user_profile(user, data):
    """更新用户资料（含教师/学生Profile）— 替代views中100行事务代码"""
    # 保存 User 表字段
    for field in ['username', 'avatar', 'phone', 'email']:
        if field in data:
            setattr(user, field, data[field])
    user.save()

    # 如果更新了头像或用户名，清除相关缓存
    if any(k in data for k in ['avatar', 'username']):
        cache_key = f'user_info:{user.id}'
        cache.delete(cache_key)
        UserCache.objects.filter(user_id=str(user.id)).delete()

    if user.role == 'teacher':
        profile, _ = TeacherProfile.objects.get_or_create(user=user)
        _update_teacher_profile(profile, data)
    elif user.role == 'student':
        profile, _ = StudentProfile.objects.get_or_create(user=user)
        _update_student_profile(profile, data)

    return get_user_profile_data(user)


def _update_teacher_profile(profile, data):
    """更新教师资料"""
    # 普通字段
    for field in TEACHER_PROFILE_FIELDS:
        if field in data:
            setattr(profile, field, data[field])

    # JSON字段
    for json_field in TEACHER_JSON_FIELDS:
        if json_field in data:
            setattr(profile, json_field, safe_json_parse(data[json_field]))

    # 前端字段名映射
    for frontend_name, model_name in FIELD_NAME_MAPPING.items():
        if frontend_name in data:
            val = data[frontend_name]
            if model_name in TEACHER_JSON_FIELDS:
                val = safe_json_parse(val)
            setattr(profile, model_name, val)

    # 默认值
    if profile.price_min is None:
        profile.price_min = 0
    if profile.price_max is None:
        profile.price_max = 0

    # 提交认证材料时重置审核状态（仅当认证材料发生变化时）
    new_id_number = data.get('id_number')
    new_front = data.get('id_card_front')
    new_back = data.get('id_card_back')
    if ((new_id_number and new_id_number != (profile.id_number or '')) or
        (new_front and new_front != (profile.id_card_front or '')) or
        (new_back and new_back != (profile.id_card_back or ''))):
        profile.audit_status = 'pending'

    profile.save()


def _update_student_profile(profile, data):
    """更新学生资料"""
    for field in ['province', 'city', 'grade']:
        if field in data:
            setattr(profile, field, data[field])

    if 'school' in data:
        profile.grade = data['school']

    if 'subjects' in data:
        profile.subjects = safe_json_parse(data['subjects'])

    if 'preferred_time' in data:
        profile.preferred_time = safe_json_parse(data['preferred_time'])

    profile.save()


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

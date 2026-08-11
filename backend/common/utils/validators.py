"""常用字段校验器 — 供各 serializer 复用"""
import re
from rest_framework import serializers


def validate_phone(value):
    """手机号格式校验：11位数字，1开头"""
    if not re.match(r'^1[3-9]\d{9}$', value or ''):
        raise serializers.ValidationError('手机号格式不正确')
    return value


def validate_id_card(value):
    """身份证号校验：18位，最后一位可为X"""
    if not re.match(r'^\d{17}[\dXx]$', value or ''):
        raise serializers.ValidationError('身份证号格式不正确')
    return value


def validate_positive_decimal(value):
    """正数校验"""
    if value is not None and float(value) < 0:
        raise serializers.ValidationError('不能为负数')
    return value

"""日志脱敏工具"""
import re
import logging

from apps.chat.security import mask_sensitive_data


def mask_phone(text):
    """脱敏手机号：138****1234"""
    return re.sub(r'(\d{3})\d{4}(\d{4})', r'\1****\2', text or '')


def mask_id_card(text):
    """脱敏身份证号：110***********1234"""
    return re.sub(r'(\d{3})\d{11}(\d{4})', r'\1***********\2', text or '')


def mask_email(text):
    """脱敏邮箱：z***@example.com"""
    if not text or '@' not in text:
        return text or ''
    parts = text.split('@')
    if len(parts[0]) > 1:
        parts[0] = parts[0][0] + '*' * (len(parts[0]) - 1)
    return '@'.join(parts)


def sanitize_for_log(text):
    """日志脱敏：委托给 mask_sensitive_data，统一掩码手机号、身份证号、邮箱、银行卡号"""
    return mask_sensitive_data(text)


class SanitizingFormatter(logging.Formatter):
    """自动脱敏的日志 Formatter

    在格式化日志记录后，对最终输出应用 mask_sensitive_data，
    自动掩码手机号、身份证号、邮箱、银行卡号等敏感信息。
    """

    def format(self, record):
        message = super().format(record)
        return mask_sensitive_data(message)

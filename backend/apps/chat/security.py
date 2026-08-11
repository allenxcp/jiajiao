"""消息内容安全处理"""
import html
import re
import logging

logger = logging.getLogger(__name__)


def mask_sensitive_data(text):
    """日志脱敏：掩码手机号、身份证号、邮箱、银行卡号

    - 手机号：138****1234（保留前3后4）
    - 身份证号：110***********1234（保留前3后4）
    - 邮箱：z***@example.com（保留首字符）
    - 银行卡号：6222********1234（保留前4后4）
    """
    if not text:
        return ''
    text = str(text)

    # 邮箱脱敏（含 @，无歧义，优先处理）
    def _mask_email_match(m):
        local, domain = m.group(1), m.group(2)
        if len(local) > 1:
            local = local[0] + '*' * (len(local) - 1)
        return f'{local}@{domain}'

    text = re.sub(r'([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})', _mask_email_match, text)

    # 身份证号脱敏（18位，保留前3后4）— 先于银行卡处理，避免 18 位被银行卡规则命中
    text = re.sub(r'(?<!\d)(\d{3})\d{11}(\d{4})(?!\d)', r'\1***********\2', text)

    # 手机号脱敏（11位，保留前3后4）
    text = re.sub(r'(?<!\d)(\d{3})\d{4}(\d{4})(?!\d)', r'\1****\2', text)

    # 银行卡号脱敏（16-19位，保留前4后4）
    text = re.sub(r'(?<!\d)(\d{4})\d{8,15}(\d{4})(?!\d)', r'\1********\2', text)

    return text


def sanitize_message_content(content, msg_type='text'):
    """消息内容安全处理

    文本消息进行 HTML 转义防止 XSS，并双重保险移除 script 标签。
    非文本消息（图片/卡片等，内容为 JSON）原样返回。
    """
    if not content:
        return content
    if msg_type == 'text':
        # HTML转义防XSS
        content = html.escape(content)
        # 移除script标签（双重保险，转义后为 &lt;script&gt;...&lt;/script&gt;）
        content = re.sub(
            r'&lt;script.*?&gt;.*?&lt;/script&gt;',
            '',
            content,
            flags=re.IGNORECASE | re.DOTALL,
        )
    return content


def validate_card_url(url):
    """验证卡片消息URL是否为站内路径

    只允许相对路径（站内跳转），禁止外链防止钓鱼。
    """
    if not url:
        return True
    # 只允许相对路径（站内跳转），禁止 // 开头的协议相对 URL
    if url.startswith('/') and not url.startswith('//'):
        return True
    return False


def check_sensitive_words(content, sensitive_words=None):
    """检查敏感词

    :param content: 待检查的文本内容
    :param sensitive_words: 敏感词列表（可选，默认从 admin_panel 加载）
    :return: 命中的敏感词列表
    """
    if not content:
        return []
    if sensitive_words is None:
        try:
            from apps.im_admin.models import SensitiveWord
            sensitive_words = SensitiveWord.objects.filter(
                is_active=True
            ).values_list('word', flat=True)
        except Exception as e:
            # admin_panel 应用尚未安装或无 SensitiveWord 模型，跳过检查
            logger.debug(f'敏感词库不可用，跳过敏感词检查: {e}')
            return []
    found = []
    for word in sensitive_words:
        if word and word in content:
            found.append(word)
    return found

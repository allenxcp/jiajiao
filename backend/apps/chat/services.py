"""聊天业务逻辑服务

从 views.py 和 consumers.py 中提取的核心业务逻辑，
供视图层和 WebSocket 消费者复用。
"""
import json
import logging
import uuid

from django.core.paginator import Paginator
from django.db.models import Sum, F
from django.utils import timezone

from apps.chat.models import ChatRoom, ChatMember, Message, Contact
from apps.ai.service import AIChatService

logger = logging.getLogger(__name__)


def resolve_user_uuid(user_id):
    """将用户ID归一化为UUID字符串

    只支持 UUID 字符串，无法解析时原样返回。
    """
    if user_id is None:
        return None

    uid_str = str(user_id)
    try:
        uuid.UUID(uid_str)
        return uid_str
    except (ValueError, AttributeError):
        pass

    return uid_str


def get_or_create_private_room(user_id, target_user_id):
    """获取或创建私聊会话

    :param user_id: 当前用户ID（UUID字符串或整数业务ID，自动归一化）
    :param target_user_id: 目标用户ID（UUID字符串或整数业务ID，自动归一化）
    :return: (room, created, is_temporary) 元组
    :raises ValueError: 被对方拉黑或对方不允许临时会话时抛出
    """
    # 归一化用户ID为UUID字符串，避免UUID/整数ID混用导致查询失败
    user_id = resolve_user_uuid(user_id)
    target_user_id = resolve_user_uuid(target_user_id)

    # 检查是否被对方拉黑
    blocked = Contact.objects.filter(
        user_id=target_user_id, target_user_id=user_id, relation_type='blocked'
    ).exists()
    if blocked:
        raise ValueError('对方已拒绝接收您的消息')

    # 判断双方是否已是好友
    is_friend = Contact.objects.filter(
        user_id=user_id, target_user_id=target_user_id, relation_type='friend'
    ).exists()

    # 临时会话权限检查：非好友时需校验对方的 allow_temporary 设置
    if not is_friend:
        target_contact = Contact.objects.filter(
            user_id=target_user_id, target_user_id=user_id
        ).first()
        if target_contact and not target_contact.allow_temporary:
            raise ValueError('该用户仅接受好友消息，请先发送好友请求')

    # 确定会话性质：双方已是好友则普通私聊，否则为临时会话
    relation_type = 'friend' if is_friend else 'temporary'
    is_temporary = not is_friend

    # 检查是否已有私聊会话（归一化后查询）
    existing = ChatMember.objects.filter(user_id=user_id).values_list('room_id', flat=True)
    for room_id in existing:
        other = ChatMember.objects.filter(room_id=room_id, user_id=target_user_id).first()
        if other and other.room.type == 'private':
            # 兜底：如果发现历史ChatMember记录中user_id不是UUID格式，自动修复
            return other.room, False, is_temporary

    # 创建新私聊会话
    room = ChatRoom.objects.create(type='private')
    ChatMember.objects.create(room=room, user_id=user_id)
    ChatMember.objects.create(room=room, user_id=target_user_id)

    # 创建/更新 Contact 记录（已是好友则保持 friend，否则 temporary）
    Contact.objects.get_or_create(
        user_id=user_id, target_user_id=target_user_id,
        defaults={'relation_type': relation_type},
    )
    Contact.objects.get_or_create(
        user_id=target_user_id, target_user_id=user_id,
        defaults={'relation_type': relation_type},
    )

    return room, True, is_temporary


def get_or_create_ai_room(user_id):
    """获取或创建AI会话

    :param user_id: 当前用户ID
    :return: (room, created) 元组
    """
    # 检查是否已有 AI 会话
    existing = ChatMember.objects.filter(user_id=user_id).select_related('room')
    for member in existing:
        if member.room.type == 'ai':
            return member.room, False

    room = ChatRoom.objects.create(type='ai', name='小迪助手')
    ChatMember.objects.create(room=room, user_id=user_id)

    # 发送欢迎消息
    Message.objects.create(
        room=room, sender_id='ai_bot', sender_type='ai',
        msg_type='quick_reply',
        content=json.dumps({
            'content': AIChatService.WELCOME_MESSAGE,
            'options': AIChatService.QUICK_ACTIONS,
        }, ensure_ascii=False),
    )

    return room, True


def get_room_messages(room_id, page, page_size, is_muted=False, viewer_id=None):
    """获取分页消息

    :param room_id: 会话ID
    :param page: 页码
    :param page_size: 每页条数
    :param is_muted: 当前用户是否开启免打扰
    :param viewer_id: 查看消息的用户ID
    :return: (page_obj, paginator) 元组
    """
    messages = Message.objects.filter(room_id=room_id)
    if is_muted and viewer_id:
        messages = messages.filter(sender_id=viewer_id)
    messages = messages.order_by('-created_at')
    paginator = Paginator(messages, page_size)
    page_obj = paginator.get_page(page)
    return page_obj, paginator


def mark_room_read(room_id, user_id):
    """标记会话已读：重置unread_count，标记对方发给我的消息为已读。
    返回 (total_unread, sender_ids)：
      - total_unread: 用户总未读数
      - sender_ids: 被标记为已读的消息的发送者ID列表（去重），用于定向推送read_event
    """
    ChatMember.objects.filter(room_id=room_id, user_id=user_id).update(
        unread_count=0,
        last_read_at=timezone.now(),
    )

    # 找出"对方发给我的未读消息"，标记为已读
    msgs_to_update = Message.objects.filter(
        room_id=room_id, is_read=False
    ).exclude(
        sender_id=user_id
    )
    sender_ids = list(set(
        msgs_to_update.exclude(sender_id__isnull=True).values_list('sender_id', flat=True)
    ))
    msgs_to_update.update(is_read=True, status='read')

    total = ChatMember.objects.filter(user_id=user_id).aggregate(
        total=Sum('unread_count')
    )['total'] or 0

    return total, sender_ids

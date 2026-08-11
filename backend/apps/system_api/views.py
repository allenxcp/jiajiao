"""对外服务 API（供主系统调用）"""
import json
import logging

from django.utils import timezone
from django.db.models import F, Sum
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.chat.models import ChatRoom, ChatMember, Message
from apps.accounts.models import UserCache
from apps.accounts.services import UserCacheService
from apps.chat.security import mask_sensitive_data
from .authentication import ServiceKeyAuthentication

logger = logging.getLogger(__name__)

try:
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync
    channel_layer = get_channel_layer()
except Exception:
    channel_layer = None


def api_response(data=None, message='success', code=0, status=200):
    """统一成功响应"""
    resp = {'code': code, 'message': message}
    if data is not None:
        resp['data'] = data
    return Response(resp, status=status)


def api_error(message='error', code=400, status=400):
    """统一错误响应"""
    return Response({'code': code, 'message': message, 'data': None}, status=status)


def _push_to_user(user_id, message_data):
    """通过 Channel Layer 推送消息到用户 WebSocket

    推送 chat_message 后额外推送 unread_count 事件，保证客户端未读数同步。
    """
    if channel_layer:
        try:
            async_to_sync(channel_layer.group_send)(
                f'user_{user_id}',
                {'type': 'chat_message', 'message': message_data},
            )
            # 推送未读数更新
            total_unread = ChatMember.objects.filter(user_id=user_id).aggregate(
                total=Sum('unread_count')
            )['total'] or 0
            async_to_sync(channel_layer.group_send)(
                f'user_{user_id}',
                {
                    'type': 'unread_count',
                    'data': {'total': total_unread},
                },
            )
        except Exception as e:
            logger.warning(f'WebSocket 推送失败 user_id={mask_sensitive_data(str(user_id))}: {e}')


def _format_message_for_push(message):
    """格式化消息用于 WebSocket 推送"""
    sender_name = ''
    sender_avatar = ''

    if message.sender_type == 'ai':
        sender_name = '小迪助手'
        sender_avatar = '/static/ai-avatar.png'
    elif message.sender_type == 'system':
        sender_name = '系统通知'
        sender_avatar = '/static/system-avatar.png'
    elif message.sender_id:
        user_info = UserCacheService.get_user_info(message.sender_id)
        if user_info:
            sender_name = user_info.get('username') or user_info.get('name', '')
            sender_avatar = user_info.get('avatar', '')

    return {
        'id': str(message.id),
        'room_id': str(message.room_id),
        'sender_id': message.sender_id,
        'sender_name': sender_name,
        'sender_avatar': sender_avatar,
        'sender_type': message.sender_type,
        'msg_type': message.msg_type,
        'content': message.content,
        'is_deleted': message.is_deleted,
        'seq': message.seq,
        'client_msg_id': message.client_msg_id,
        'created_at': message.created_at.isoformat() if message.created_at else None,
    }


class SystemSendMessageView(APIView):
    """主系统发送系统消息"""
    authentication_classes = [ServiceKeyAuthentication]
    permission_classes = [AllowAny]

    def post(self, request):
        target_user_id = request.data.get('target_user_id')
        title = request.data.get('title', '')
        content = request.data.get('content', '')
        msg_type = request.data.get('msg_type', 'system')
        card_data = request.data.get('card_data')

        if not target_user_id:
            return api_error('target_user_id 不能为空')
        if not content:
            return api_error('content 不能为空')

        target_user_id = str(target_user_id)

        logger.info(
            f'发送系统消息 target_user_id={mask_sensitive_data(target_user_id)} '
            f'title={mask_sensitive_data(title)}'
        )

        # 查找或创建与该用户的系统会话
        room, created = ChatRoom.objects.get_or_create(
            type='system', related_id=target_user_id,
            defaults={'name': title or '系统通知'},
        )

        # 确保用户是会话成员
        ChatMember.objects.get_or_create(room=room, user_id=target_user_id)

        # 创建消息
        msg_content = content
        if msg_type == 'card' and card_data:
            msg_content = json.dumps(card_data, ensure_ascii=False)

        message = Message.objects.create(
            room=room,
            sender_id='system',
            sender_type='system',
            msg_type=msg_type,
            content=msg_content,
        )

        # 更新 room.last_message_at
        room.last_message_at = timezone.now()
        room.save(update_fields=['last_message_at'])

        # 增加用户 unread_count
        ChatMember.objects.filter(room=room, user_id=target_user_id).update(
            unread_count=F('unread_count') + 1
        )

        # 通过 Channel Layer 实时推送
        message_data = _format_message_for_push(message)
        _push_to_user(target_user_id, message_data)

        return api_response({
            'message_id': str(message.id),
            'room_id': str(room.id),
            'pushed': channel_layer is not None,
        }, message='发送成功')


class SystemCreateRoomView(APIView):
    """主系统创建业务群组"""
    authentication_classes = [ServiceKeyAuthentication]
    permission_classes = [AllowAny]

    def post(self, request):
        name = request.data.get('name', '')
        related_type = request.data.get('related_type', '')
        related_id = request.data.get('related_id', '')
        member_ids = request.data.get('member_ids', [])

        if not name:
            return api_error('群组名称不能为空')
        if not member_ids:
            return api_error('成员列表不能为空')

        # 创建群组
        room = ChatRoom.objects.create(
            type='group',
            name=name,
            related_type=related_type,
            related_id=str(related_id) if related_id else None,
        )

        # 批量创建成员
        member_ids = [str(uid) for uid in member_ids]
        members = [ChatMember(room=room, user_id=uid) for uid in member_ids]
        ChatMember.objects.bulk_create(members)

        # 发送系统消息
        system_msg = Message.objects.create(
            room=room,
            sender_id='system',
            sender_type='system',
            msg_type='system',
            content=f'群组"{name}"已创建',
        )

        room.last_message_at = timezone.now()
        room.save(update_fields=['last_message_at'])

        # 为每个成员推送新会话通知
        message_data = _format_message_for_push(system_msg)
        for uid in member_ids:
            _push_to_user(uid, message_data)

        return api_response({
            'room_id': str(room.id),
            'member_count': len(member_ids),
        }, message='创建成功')


class SystemBroadcastView(APIView):
    """主系统触发群发消息"""
    authentication_classes = [ServiceKeyAuthentication]
    permission_classes = [AllowAny]

    def post(self, request):
        target_user_ids = request.data.get('target_user_ids', [])
        title = request.data.get('title', '')
        content = request.data.get('content', '')

        if not target_user_ids:
            return api_error('目标用户列表不能为空')
        if not content:
            return api_error('消息内容不能为空')

        target_user_ids = [str(uid) for uid in target_user_ids]

        logger.info(
            f'群发消息 target_user_ids={mask_sensitive_data(str(target_user_ids))} '
            f'title={mask_sensitive_data(title)}'
        )

        # 复用每个用户已有的系统会话（type='system', related_id=user_id），
        # 不存在则创建，避免每次群发都新建会话。
        sent_count = 0
        for uid in target_user_ids:
            room, _ = ChatRoom.objects.get_or_create(
                type='system', related_id=uid,
                defaults={'name': title or '系统通知'},
            )
            # 确保用户是会话成员
            ChatMember.objects.get_or_create(room=room, user_id=uid)

            # 在该会话中写入消息
            message = Message.objects.create(
                room=room,
                sender_id='system',
                sender_type='system',
                msg_type='system',
                content=content,
            )

            room.last_message_at = timezone.now()
            room.save(update_fields=['last_message_at'])

            # 增加该用户 unread_count
            ChatMember.objects.filter(room=room, user_id=uid).update(
                unread_count=F('unread_count') + 1
            )

            # 推送（_push_to_user 会同时推送 unread_count 事件）
            message_data = _format_message_for_push(message)
            _push_to_user(uid, message_data)
            sent_count += 1

        return api_response({
            'sent_count': sent_count,
            'failed_count': 0,
        }, message='群发成功')


class SystemAddMembersView(APIView):
    """主系统向群组添加成员"""
    authentication_classes = [ServiceKeyAuthentication]
    permission_classes = [AllowAny]

    def post(self, request):
        room_id = request.data.get('room_id')
        member_ids = request.data.get('member_ids', [])

        if not room_id:
            return api_error('room_id 不能为空')
        if not member_ids:
            return api_error('member_ids 不能为空')

        try:
            room = ChatRoom.objects.get(id=room_id)
        except ChatRoom.DoesNotExist:
            return api_error('会话不存在', code=4004, status=404)

        member_ids = [str(uid) for uid in member_ids]
        added = 0
        for uid in member_ids:
            _, created = ChatMember.objects.get_or_create(room=room, user_id=uid)
            if created:
                added += 1

        # 发送系统消息
        if added > 0:
            Message.objects.create(
                room=room,
                sender_id='system',
                sender_type='system',
                msg_type='system',
                content=f'{added} 位新成员加入群组',
            )

        return api_response({
            'room_id': str(room.id),
            'added_count': added,
        }, message='添加成功')


class SystemUserStatusView(APIView):
    """查询用户在线状态"""
    authentication_classes = [ServiceKeyAuthentication]
    permission_classes = [AllowAny]

    def post(self, request):
        user_ids = request.data.get('user_ids', [])
        result = {}

        for uid in user_ids:
            uid = str(uid)
            try:
                user_cache = UserCache.objects.get(user_id=uid)
                result[uid] = {
                    'online': user_cache.is_online,
                    'last_seen': user_cache.last_seen_at.isoformat() if user_cache.last_seen_at else None,
                }
            except UserCache.DoesNotExist:
                result[uid] = {
                    'online': False,
                    'last_seen': None,
                }

        return api_response(result)


class SystemNotifyView(APIView):
    """主系统批量发送系统通知（每位用户独立系统会话）"""
    authentication_classes = [ServiceKeyAuthentication]
    permission_classes = [AllowAny]

    def post(self, request):
        target_user_ids = request.data.get('target_user_ids', [])
        title = request.data.get('title', '')
        content = request.data.get('content', '')
        msg_type = request.data.get('msg_type', 'system')
        card_data = request.data.get('card_data')

        if not target_user_ids:
            return api_error('target_user_ids 不能为空')
        if not content:
            return api_error('content 不能为空')

        target_user_ids = [str(uid) for uid in target_user_ids]
        msg_content = content
        if msg_type == 'card' and card_data:
            msg_content = json.dumps(card_data, ensure_ascii=False)

        logger.info(
            f'批量通知 target_user_ids={mask_sensitive_data(str(target_user_ids))} '
            f'msg_type={msg_type}'
        )

        sent_count = 0
        for uid in target_user_ids:
            # 查找或创建与该用户的系统会话
            room, _ = ChatRoom.objects.get_or_create(
                type='system', related_id=uid,
                defaults={'name': title or '系统通知'},
            )

            # 确保用户是会话成员
            ChatMember.objects.get_or_create(room=room, user_id=uid)

            # 创建消息
            message = Message.objects.create(
                room=room,
                sender_id='system',
                sender_type='system',
                msg_type=msg_type,
                content=msg_content,
            )

            # 更新 room.last_message_at
            room.last_message_at = timezone.now()
            room.save(update_fields=['last_message_at'])

            # 增加用户 unread_count
            ChatMember.objects.filter(room=room, user_id=uid).update(
                unread_count=F('unread_count') + 1
            )

            # 通过 Channel Layer 实时推送
            message_data = _format_message_for_push(message)
            _push_to_user(uid, message_data)

            sent_count += 1

        return api_response({
            'sent_count': sent_count,
            'failed_count': 0,
        }, message='发送成功')

"""聊天 REST API 视图（最小化版）

仅保留 IM 核心功能：
- 会话列表 / 创建会话 / 删除会话
- 消息列表
- 标记已读
- 总未读数
- 文件上传

认证方式：通过 X-User-Id header 或 _user_id query 参数上报用户 ID，
不再使用 JWT token。
"""
import os
import uuid
import json
import logging
import mimetypes
from urllib.parse import urlparse

from django.conf import settings
from django.utils import timezone
from django.core.files.storage import default_storage
from django.db.models import F, Sum, Max
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from apps.chat.models import ChatRoom, ChatMember, Message
from apps.chat.services import (
    get_or_create_private_room, get_or_create_ai_room,
    get_room_messages, mark_room_read,
)
from apps.chat.serializers import (
    MessageSerializer, ChatRoomSerializer,
)
from apps.accounts.authentication import UserIdAuthentication
from apps.accounts.services import UserCacheService

logger = logging.getLogger(__name__)

try:
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync
    channel_layer = get_channel_layer()
except Exception:
    channel_layer = None


def api_response(data=None, message='success', code=0, status=200):
    resp = {'code': code, 'message': message}
    if data is not None:
        resp['data'] = data
    return Response(resp, status=status)


def api_error(message='error', code=400, status=400):
    return Response({'code': code, 'message': message, 'data': None}, status=status)


class RoomListView(APIView):
    """会话列表 / 创建会话"""
    authentication_classes = [UserIdAuthentication]
    permission_classes = [AllowAny]

    def get(self, request):
        """获取当前用户的会话列表"""
        user_id = request.user.id
        members = ChatMember.objects.filter(user_id=user_id).select_related('room')
        room_ids = [m.room_id for m in members]
        rooms = ChatRoom.objects.filter(id__in=room_ids, is_active=True)
        rooms = rooms.order_by('-last_message_at')
        serializer = ChatRoomSerializer(rooms, many=True, context={'request': request})
        return api_response({'results': serializer.data, 'total': len(serializer.data)})

    def post(self, request):
        """创建会话 (private/ai)"""
        room_type = request.data.get('type')
        user_id = request.user.id

        if room_type == 'private':
            target_user_id = request.data.get('target_user_id')
            if not target_user_id:
                return api_error('请指定目标用户')
            if target_user_id == user_id:
                return api_error('不能与自己创建会话')
            try:
                room, created, is_temporary = get_or_create_private_room(user_id, target_user_id)
            except ValueError as e:
                return api_error(str(e))
            serializer = ChatRoomSerializer(room, context={'request': request})
            data = dict(serializer.data)
            data['is_temporary'] = is_temporary
            return api_response(data, message='创建成功' if created else '会话已存在')

        elif room_type == 'ai':
            room, created = get_or_create_ai_room(user_id)
            serializer = ChatRoomSerializer(room, context={'request': request})
            return api_response(serializer.data, message='创建成功' if created else '会话已存在')

        return api_error('不支持的会话类型')


class RoomDetailView(APIView):
    """会话详情 / 删除会话"""
    authentication_classes = [UserIdAuthentication]
    permission_classes = [AllowAny]

    def get(self, request, room_id):
        user_id = request.user.id
        member = ChatMember.objects.filter(room_id=room_id, user_id=user_id).first()
        if not member:
            return api_error('会话不存在或无权访问', code=4004, status=404)
        try:
            room = ChatRoom.objects.get(id=room_id)
        except ChatRoom.DoesNotExist:
            return api_error('会话不存在', code=4004, status=404)
        serializer = ChatRoomSerializer(room, context={'request': request})
        return api_response(serializer.data)

    def delete(self, request, room_id):
        user_id = request.user.id
        member = ChatMember.objects.filter(room_id=room_id, user_id=user_id).first()
        if not member:
            return api_error('会话不存在或无权访问', code=4004, status=404)
        
        room = ChatRoom.objects.filter(id=room_id).first()
        if room:
            other_member = room.members.exclude(user_id=user_id).first()
            if other_member:
                member.delete()
                Message.objects.filter(room_id=room_id).delete()
            else:
                Message.objects.filter(room_id=room_id).delete()
                ChatMember.objects.filter(room_id=room_id).delete()
                ChatRoom.objects.filter(id=room_id).delete()
        
        return api_response({'room_id': str(room_id)}, message='会话及聊天记录已删除')


class MessageListView(APIView):
    """会话消息列表（分页）"""
    authentication_classes = [UserIdAuthentication]
    permission_classes = [AllowAny]

    def get(self, request, room_id):
        user_id = request.user.id
        member = ChatMember.objects.filter(room_id=room_id, user_id=user_id).first()
        if not member:
            return api_error('会话不存在或无权访问', code=4004, status=404)

        is_muted = member.is_muted
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        page_obj, paginator = get_room_messages(room_id, page, page_size, is_muted=is_muted, viewer_id=user_id)

        serializer = MessageSerializer(page_obj, many=True)
        return api_response({
            'results': serializer.data,
            'total': paginator.count,
            'page': page,
            'page_size': page_size,
            'has_next': page_obj.has_next(),
        })


class RoomReadView(APIView):
    """标记会话已读"""
    authentication_classes = [UserIdAuthentication]
    permission_classes = [AllowAny]

    def put(self, request, room_id):
        user_id = str(request.user.id)
        member = ChatMember.objects.filter(room_id=room_id, user_id=user_id).first()
        if not member:
            return api_error('会话不存在或无权访问', code=4004, status=404)

        try:
            room = ChatRoom.objects.get(id=room_id)
        except ChatRoom.DoesNotExist:
            return api_error('会话不存在', code=4004, status=404)

        total, sender_ids = mark_room_read(room_id, user_id)

        if channel_layer:
            try:
                for sender_id in sender_ids:
                    if str(sender_id) != str(user_id):
                        async_to_sync(channel_layer.group_send)(
                            f'user_{sender_id}',
                            {
                                'type': 'read_event',
                                'data': {'room_id': str(room_id), 'user_id': str(user_id)},
                            },
                        )
                async_to_sync(channel_layer.group_send)(
                    f'user_{user_id}',
                    {'type': 'unread_count', 'data': {'total': total}},
                )
            except Exception as e:
                logger.warning(f'REST API read 推送失败: {e}')

        return api_response({'unread_count': total}, message='已标记已读')


class UnreadCountView(APIView):
    """获取总未读数"""
    authentication_classes = [UserIdAuthentication]
    permission_classes = [AllowAny]

    def get(self, request):
        user_id = request.user.id
        total = ChatMember.objects.filter(user_id=user_id).aggregate(
            total=Sum('unread_count')
        )['total'] or 0
        return api_response({'total': total})


class FileUploadView(APIView):
    """文件上传"""
    authentication_classes = [UserIdAuthentication]
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    MAX_SIZE = {
        'image': 5 * 1024 * 1024,
        'video': 50 * 1024 * 1024,
        'file': 20 * 1024 * 1024,
        'audio': 5 * 1024 * 1024,
    }
    ALLOWED_EXTS = {
        'image': ['jpg', 'jpeg', 'png', 'gif', 'webp'],
        'video': ['mp4', 'mov', 'avi'],
        'file': ['pdf', 'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx', 'zip', 'rar', 'txt'],
        'audio': ['amr', 'mp3', 'aac', 'm4a'],
    }

    def post(self, request):
        file_obj = request.FILES.get('file')
        file_type = request.data.get('type', 'file')

        if not file_obj:
            return api_error('请上传文件')
        if file_type not in self.MAX_SIZE:
            file_type = 'file'
        if file_obj.size > self.MAX_SIZE[file_type]:
            return api_error(f'文件大小超过限制（{self.MAX_SIZE[file_type] // 1024 // 1024}MB）')

        ext = file_obj.name.rsplit('.', 1)[-1].lower() if '.' in file_obj.name else ''
        if ext and ext not in self.ALLOWED_EXTS.get(file_type, []):
            return api_error(f'不支持的文件格式: {ext}')

        today = timezone.now().strftime('%Y/%m')
        filename = f'{uuid.uuid4().hex}.{ext}' if ext else uuid.uuid4().hex
        relative_path = f'chat/{today}/{filename}'
        saved_path = default_storage.save(relative_path, file_obj)
        url = f'{settings.MEDIA_URL}{saved_path}'

        return api_response({
            'url': url,
            'type': file_type,
            'name': file_obj.name,
            'size': file_obj.size,
            'ext': ext,
        }, message='上传成功')

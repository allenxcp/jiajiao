"""管理后台 API 视图"""
import os
import json
import secrets
import logging
from datetime import timedelta

from django.utils import timezone
from django.core.paginator import Paginator
from django.core.files.storage import default_storage
from django.db.models import Count, Max, Q

from rest_framework.views import APIView
from rest_framework.response import Response

from common.utils.permissions import IsAdmin
from apps.accounts.models import UserCache
from apps.accounts.services import UserCacheService
from apps.chat.models import ChatRoom, ChatMember, Message
from apps.im_admin.models import (
    MessageReport, UserPunishment, SystemConfig, AdminLog, SensitiveWord,
)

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


def _paginate(qs, page, page_size):
    """分页工具，返回 (page_obj, paginator)"""
    paginator = Paginator(qs, page_size)
    page_obj = paginator.get_page(page)
    return page_obj, paginator


def _push_to_user(user_id, message_data):
    """通过 Channel Layer 推送消息到用户 WebSocket"""
    if channel_layer:
        try:
            async_to_sync(channel_layer.group_send)(
                f'user_{user_id}',
                {'type': 'chat_message', 'message': message_data},
            )
            from django.db.models import Sum
            total_unread = ChatMember.objects.filter(user_id=user_id).aggregate(
                total=Sum('unread_count')
            )['total'] or 0
            async_to_sync(channel_layer.group_send)(
                f'user_{user_id}',
                {'type': 'unread_count', 'data': {'total': total_unread}},
            )
        except Exception as e:
            logger.warning(f'WebSocket 推送失败: {e}')


def _format_system_message_for_push(message):
    """格式化系统消息用于 WebSocket 推送"""
    return {
        'id': str(message.id),
        'room_id': str(message.room_id),
        'sender_id': message.sender_id,
        'sender_name': '系统通知',
        'sender_avatar': '/static/system-avatar.png',
        'sender_type': message.sender_type,
        'msg_type': message.msg_type,
        'content': message.content,
        'is_deleted': message.is_deleted,
        'seq': message.seq,
        'client_msg_id': message.client_msg_id,
        'created_at': message.created_at.isoformat() if message.created_at else None,
    }


class AdminPermission:
    """管理员权限 mixin

    校验当前用户 role=admin（直接从 request.user 获取）。
    所有管理后台视图需继承此 mixin 并置于继承列表首位。
    """

    throttle_classes = []  # 管理后台不限流

    def _check_admin(self, request):
        """校验管理员权限，返回 (is_admin, error_response)"""
        if getattr(request.user, 'role', None) != 'admin':
            return False, api_error('权限不足，需要管理员权限', code=4003, status=403)
        return True, None

    def _get_admin_id(self, request):
        """获取管理员ID"""
        return request.user.id

    def _log_action(self, admin_id, action, target_type=None, target_id=None, detail=None):
        """记录管理员操作日志"""
        try:
            AdminLog.objects.create(
                admin_id=str(admin_id),
                action=action,
                target_type=target_type,
                target_id=str(target_id) if target_id is not None else None,
                detail=detail,
            )
        except Exception as e:
            logger.warning(f'记录操作日志失败: {e}')


# ============ 仪表盘 ============

class DashboardView(AdminPermission, APIView):
    """管理后台仪表盘"""
    permission_classes = [IsAdmin]

    def get(self, request):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        # 在线用户数
        online_count = UserCache.objects.filter(is_online=True).count()

        # 今日消息量
        today_message_count = Message.objects.filter(created_at__gte=today_start).count()

        # 活跃会话数
        active_room_count = ChatRoom.objects.filter(is_active=True).count()

        # AI 接待量（今日 AI 发送的消息数）
        ai_serve_count = Message.objects.filter(
            sender_type='ai', created_at__gte=today_start
        ).count()

        # 举报待处理数
        pending_report_count = MessageReport.objects.filter(status='pending').count()

        # 系统健康检查
        system_health = self._check_system_health()

        # 服务密钥到期天数
        service_key_info = self._get_service_key_info()

        return api_response({
            'online_count': online_count,
            'today_message_count': today_message_count,
            'active_room_count': active_room_count,
            'ai_serve_count': ai_serve_count,
            'pending_report_count': pending_report_count,
            'system_health': system_health,
            'service_key_days_until_rotation': service_key_info['days_until_rotation'],
            'service_key_next_rotation_date': service_key_info['next_rotation_date'],
        })

    def _get_service_key_info(self):
        """获取服务密钥轮换信息"""
        try:
            rotation_cfg = SystemConfig.objects.filter(
                config_key='next_rotation_date'
            ).first()
            if rotation_cfg and rotation_cfg.config_value:
                from datetime import datetime
                next_date = datetime.fromisoformat(rotation_cfg.config_value)
                now = timezone.now()
                if next_date.tzinfo is None:
                    from django.utils.timezone import make_aware
                    next_date = make_aware(next_date)
                delta = next_date - now
                return {
                    'days_until_rotation': max(delta.days, 0),
                    'next_rotation_date': rotation_cfg.config_value,
                }
        except Exception as e:
            logger.warning(f'获取密钥轮换信息失败: {e}')
        return {
            'days_until_rotation': None,
            'next_rotation_date': None,
        }

    def _check_system_health(self):
        """检查系统健康状态"""
        checks = {'database': 'ok', 'redis': 'ok'}
        try:
            from django.db import connection
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
                cursor.fetchone()
        except Exception:
            checks['database'] = 'error'

        try:
            import redis
            redis_url = getattr(settings, 'REDIS_URL', 'redis://127.0.0.1:6379/3')
            redis.from_url(redis_url).ping()
        except Exception:
            checks['redis'] = 'error'

        status = 'healthy' if all(v == 'ok' for v in checks.values()) else 'unhealthy'
        return {'status': status, 'checks': checks}


# ============ 用户管理 ============

class AdminUserListView(AdminPermission, APIView):
    """用户列表（分页）"""
    permission_classes = [IsAdmin]

    def get(self, request):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        keyword = request.query_params.get('keyword', '')
        role = request.query_params.get('role', '')
        is_online = request.query_params.get('is_online', '')

        qs = UserCache.objects.all()
        if keyword:
            qs = qs.filter(username__contains=keyword) | qs.filter(phone__contains=keyword)
        if role:
            qs = qs.filter(role=role)
        if is_online == 'true':
            qs = qs.filter(is_online=True)
        elif is_online == 'false':
            qs = qs.filter(is_online=False)

        qs = qs.order_by('-updated_at')
        page_obj, paginator = _paginate(qs, page, page_size)

        results = []
        for user in page_obj:
            # 附加处罚状态
            active_mute = UserPunishment.objects.filter(
                user_id=user.user_id, punishment_type='mute', is_active=True
            ).first()
            active_ban = UserPunishment.objects.filter(
                user_id=user.user_id, punishment_type='ban', is_active=True
            ).first()
            results.append({
                'user_id': user.user_id,
                'username': user.username,
                'phone': user.phone,
                'role': user.role,
                'avatar': user.avatar,
                'is_online': user.is_online,
                'last_seen_at': user.last_seen_at.isoformat() if user.last_seen_at else None,
                'is_muted': bool(active_mute),
                'is_banned': bool(active_ban),
                'mute_expires_at': active_mute.expires_at.isoformat() if active_mute and active_mute.expires_at else None,
                'ban_expires_at': active_ban.expires_at.isoformat() if active_ban and active_ban.expires_at else None,
            })

        return api_response({
            'results': results,
            'total': paginator.count,
            'page': page,
            'page_size': page_size,
            'has_next': page_obj.has_next(),
        })


# ============ 服务密钥轮换 ============

# 默认密钥轮换周期（天）
SERVICE_KEY_ROTATION_DAYS = 30


class ServiceKeyRotationView(AdminPermission, APIView):
    """服务密钥轮换

    POST /api/im/admin/rotate-key/
    生成新的随机服务密钥，更新 SystemConfig，并记录 AdminLog。
    """
    permission_classes = [IsAdmin]

    def post(self, request):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)

        # 生成新的随机密钥
        new_key = secrets.token_urlsafe(32)

        # 计算下次轮换日期
        next_rotation = timezone.now() + timedelta(days=SERVICE_KEY_ROTATION_DAYS)
        next_rotation_str = next_rotation.date().isoformat()

        # 更新 SystemConfig 中的 service_key 和 next_rotation_date
        SystemConfig.objects.update_or_create(
            config_key='service_key',
            defaults={
                'config_value': new_key,
                'description': '当前服务密钥（轮换）',
            },
        )
        SystemConfig.objects.update_or_create(
            config_key='next_rotation_date',
            defaults={
                'config_value': next_rotation_str,
                'description': f'下次密钥轮换日期（周期 {SERVICE_KEY_ROTATION_DAYS} 天）',
            },
        )

        # 记录管理员操作日志
        self._log_action(
            admin_id, 'rotate_key',
            target_type='config', target_id='service_key',
            detail=f'服务密钥已轮换，下次轮换日期: {next_rotation_str}',
        )

        return api_response({
            'service_key': new_key,
            'next_rotation_date': next_rotation_str,
            'rotation_days': SERVICE_KEY_ROTATION_DAYS,
            'message': '密钥已轮换，请及时更新主系统配置中的 SERVICE_KEY',
        }, message='密钥轮换成功')


class AdminUserMuteView(AdminPermission, APIView):
    """禁言用户"""
    permission_classes = [IsAdmin]

    def post(self, request, user_id):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        duration = int(request.data.get('duration', 3600))  # 默认1小时
        reason = request.data.get('reason', '')

        # 计算过期时间
        expires_at = None
        if duration > 0:
            expires_at = timezone.now() + timedelta(seconds=duration)

        # 将已有禁言记录置为失效
        UserPunishment.objects.filter(
            user_id=user_id, punishment_type='mute', is_active=True
        ).update(is_active=False)

        # 创建新禁言记录
        punishment = UserPunishment.objects.create(
            user_id=user_id,
            punishment_type='mute',
            duration=duration,
            reason=reason,
            is_active=True,
            expires_at=expires_at,
            created_by=str(admin_id),
        )

        self._log_action(
            admin_id, 'mute_user',
            target_type='user', target_id=user_id,
            detail=f'禁言时长: {duration}秒, 原因: {reason}',
        )

        return api_response({
            'punishment_id': str(punishment.id),
            'user_id': user_id,
            'duration': duration,
            'expires_at': expires_at.isoformat() if expires_at else None,
        }, message='禁言成功')


class AdminUserUnmuteView(AdminPermission, APIView):
    """解除禁言"""
    permission_classes = [IsAdmin]

    def delete(self, request, user_id):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        updated = UserPunishment.objects.filter(
            user_id=user_id, punishment_type='mute', is_active=True
        ).update(is_active=False)

        self._log_action(
            admin_id, 'unmute_user',
            target_type='user', target_id=user_id,
        )

        return api_response({
            'user_id': user_id,
            'updated': updated,
        }, message='解禁成功')


class AdminUserBanView(AdminPermission, APIView):
    """封禁用户"""
    permission_classes = [IsAdmin]

    def post(self, request, user_id):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        duration = int(request.data.get('duration', 0))  # 默认永久
        reason = request.data.get('reason', '')

        expires_at = None
        if duration > 0:
            expires_at = timezone.now() + timedelta(seconds=duration)

        # 将已有封禁记录置为失效
        UserPunishment.objects.filter(
            user_id=user_id, punishment_type='ban', is_active=True
        ).update(is_active=False)

        punishment = UserPunishment.objects.create(
            user_id=user_id,
            punishment_type='ban',
            duration=duration,
            reason=reason,
            is_active=True,
            expires_at=expires_at,
            created_by=str(admin_id),
        )

        self._log_action(
            admin_id, 'ban_user',
            target_type='user', target_id=user_id,
            detail=f'封禁时长: {duration}秒, 原因: {reason}',
        )

        return api_response({
            'punishment_id': str(punishment.id),
            'user_id': user_id,
            'duration': duration,
            'expires_at': expires_at.isoformat() if expires_at else None,
        }, message='封禁成功')


class AdminUserUnbanView(AdminPermission, APIView):
    """解封用户"""
    permission_classes = [IsAdmin]

    def delete(self, request, user_id):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        updated = UserPunishment.objects.filter(
            user_id=user_id, punishment_type='ban', is_active=True
        ).update(is_active=False)

        self._log_action(
            admin_id, 'unban_user',
            target_type='user', target_id=user_id,
        )

        return api_response({
            'user_id': user_id,
            'updated': updated,
        }, message='解封成功')


# ============ 会话管理 ============

class AdminRoomListView(AdminPermission, APIView):
    """会话列表（分页筛选）"""
    permission_classes = [IsAdmin]

    def get(self, request):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        room_type = request.query_params.get('type', '')
        is_active = request.query_params.get('is_active', '')
        keyword = request.query_params.get('keyword', '')

        qs = ChatRoom.objects.all()
        if room_type:
            qs = qs.filter(type=room_type)
        if is_active == 'true':
            qs = qs.filter(is_active=True)
        elif is_active == 'false':
            qs = qs.filter(is_active=False)
        if keyword:
            qs = qs.filter(name__contains=keyword)

        qs = qs.order_by('-last_message_at')
        page_obj, paginator = _paginate(qs, page, page_size)

        results = []
        for room in page_obj:
            member_count = room.members.count()
            last_msg = room.messages.first()
            results.append({
                'id': str(room.id),
                'type': room.type,
                'name': room.name,
                'avatar': room.avatar,
                'related_type': room.related_type,
                'related_id': room.related_id,
                'is_active': room.is_active,
                'member_count': member_count,
                'last_message_at': room.last_message_at.isoformat() if room.last_message_at else None,
                'last_message_content': last_msg.content if last_msg and not last_msg.is_deleted else None,
                'created_at': room.created_at.isoformat() if room.created_at else None,
            })

        return api_response({
            'results': results,
            'total': paginator.count,
            'page': page,
            'page_size': page_size,
            'has_next': page_obj.has_next(),
        })


class AdminRoomDetailView(AdminPermission, APIView):
    """会话详情"""
    permission_classes = [IsAdmin]

    def get(self, request, room_id):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        try:
            room = ChatRoom.objects.get(id=room_id)
        except ChatRoom.DoesNotExist:
            return api_error('会话不存在', code=4004, status=404)

        members = room.members.all()
        member_list = []
        for m in members:
            member_list.append({
                'id': str(m.id),
                'user_id': m.user_id,
                'role': m.role,
                'username': UserCacheService.get_display_name(m.user_id),
                'avatar': UserCacheService.get_avatar(m.user_id),
                'unread_count': m.unread_count,
                'is_muted': m.is_muted,
                'last_read_at': m.last_read_at.isoformat() if m.last_read_at else None,
                'joined_at': m.joined_at.isoformat() if m.joined_at else None,
            })

        last_msg = room.messages.first()

        # 最近 20 条消息（按时间倒序）
        recent_messages = []
        for msg in room.messages.all()[:20]:
            recent_messages.append({
                'id': str(msg.id),
                'sender_id': msg.sender_id,
                'sender_type': msg.sender_type,
                'msg_type': msg.msg_type,
                'content': msg.content if not msg.is_deleted else None,
                'is_deleted': msg.is_deleted,
                'seq': msg.seq,
                'created_at': msg.created_at.isoformat() if msg.created_at else None,
            })

        return api_response({
            'id': str(room.id),
            'type': room.type,
            'name': room.name,
            'avatar': room.avatar,
            'related_type': room.related_type,
            'related_id': room.related_id,
            'is_active': room.is_active,
            'assigned_admin_id': room.assigned_admin_id,
            'last_message_at': room.last_message_at.isoformat() if room.last_message_at else None,
            'last_message': {
                'content': last_msg.content if last_msg and not last_msg.is_deleted else None,
                'msg_type': last_msg.msg_type if last_msg else None,
                'sender_id': last_msg.sender_id if last_msg else None,
                'sender_type': last_msg.sender_type if last_msg else None,
                'created_at': last_msg.created_at.isoformat() if last_msg and last_msg.created_at else None,
            } if last_msg else None,
            'recent_messages': recent_messages,
            'members': member_list,
            'member_count': len(member_list),
            'created_at': room.created_at.isoformat() if room.created_at else None,
            'updated_at': room.updated_at.isoformat() if room.updated_at else None,
        })


class AdminRoomCloseView(AdminPermission, APIView):
    """关闭会话（is_active=False）"""
    permission_classes = [IsAdmin]

    def post(self, request, room_id):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        try:
            room = ChatRoom.objects.get(id=room_id)
        except ChatRoom.DoesNotExist:
            return api_error('会话不存在', code=4004, status=404)

        room.is_active = False
        room.save(update_fields=['is_active'])

        self._log_action(
            admin_id, 'close_room',
            target_type='room', target_id=room_id,
        )

        return api_response({'room_id': str(room_id)}, message='会话已关闭')


class AdminRoomDissolveView(AdminPermission, APIView):
    """强制解散会话"""
    permission_classes = [IsAdmin]

    def delete(self, request, room_id):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        try:
            room = ChatRoom.objects.get(id=room_id)
        except ChatRoom.DoesNotExist:
            return api_error('会话不存在', code=4004, status=404)

        room_name = room.name or str(room.id)
        room.delete()

        self._log_action(
            admin_id, 'dissolve_room',
            target_type='room', target_id=room_id,
            detail=f'解散会话: {room_name}',
        )

        return api_response({'room_id': str(room_id)}, message='会话已解散')


# ============ 消息管理 ============

class AdminMessageListView(AdminPermission, APIView):
    """消息搜索（按关键词/用户/时间）"""
    permission_classes = [IsAdmin]

    def get(self, request):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        # 如果是 room_id 参数，则返回该房间的所有消息（会话详情）
        room_id = request.query_params.get('room_id', '')
        if room_id:
            return self._room_messages(request, room_id)

        # 否则按会话汇总展示
        return self._room_summary(request)

    def _room_summary(self, request):
        """按会话汇总两人对话"""
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        keyword = request.query_params.get('keyword', '')
        user_id = request.query_params.get('user_id', '')
        start_date = request.query_params.get('start_date', '')
        end_date = request.query_params.get('end_date', '')

        # 只展示私聊会话
        qs = ChatRoom.objects.filter(type='private')

        if keyword:
            qs = qs.filter(
                Q(messages__content__contains=keyword)
            ).distinct()

        if user_id:
            qs = qs.filter(
                Q(members__user_id=user_id)
            ).distinct()

        if start_date:
            qs = qs.filter(last_message_at__gte=start_date)
        if end_date:
            qs = qs.filter(last_message_at__lte=end_date)

        qs = qs.annotate(
            msg_count=Count('messages'),
            last_msg_time=Max('messages__created_at')
        ).order_by('-last_msg_time')

        page_obj, paginator = _paginate(qs, page, page_size)

        results = []
        for room in page_obj:
            members = list(room.members.all())
            member_ids = [str(m.user_id) for m in members]
            cache_map = {}
            if member_ids:
                for cache in UserCache.objects.filter(user_id__in=member_ids):
                    cache_map[cache.user_id] = cache

            member_infos = []
            for m in members:
                cache = cache_map.get(str(m.user_id))
                member_infos.append({
                    'user_id': m.user_id,
                    'username': UserCacheService.get_display_name(m.user_id),
                    'avatar': UserCacheService.get_avatar(m.user_id),
                    'role': cache.role if cache else '',
                })

            last_msg = room.messages.first()
            results.append({
                'id': str(room.id),
                'members': member_infos,
                'member_count': len(member_infos),
                'msg_count': room.msg_count,
                'last_message': {
                    'content': last_msg.content if last_msg and not last_msg.is_deleted else None,
                    'msg_type': last_msg.msg_type if last_msg else None,
                    'sender_id': last_msg.sender_id if last_msg else None,
                    'sender_type': last_msg.sender_type if last_msg else None,
                    'created_at': last_msg.created_at.isoformat() if last_msg and last_msg.created_at else None,
                } if last_msg else None,
                'last_message_at': room.last_message_at.isoformat() if room.last_message_at else None,
                'is_active': room.is_active,
                'created_at': room.created_at.isoformat() if room.created_at else None,
            })

        return api_response({
            'results': results,
            'total': paginator.count,
            'page': page,
            'page_size': page_size,
            'has_next': page_obj.has_next(),
        })

    def _room_messages(self, request, room_id):
        """某个会话的完整消息记录"""
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        keyword = request.query_params.get('keyword', '')

        try:
            room = ChatRoom.objects.get(id=room_id)
        except ChatRoom.DoesNotExist:
            return api_error('会话不存在', code=4004, status=404)

        qs = room.messages.all()
        if keyword:
            qs = qs.filter(content__contains=keyword)

        qs = qs.order_by('-created_at')
        page_obj, paginator = _paginate(qs, page, page_size)

        # 预加载会话成员，用于确定接收者（私聊：非发送者即为接收者）
        room_members = list(room.members.all())

        # 批量加载成员角色
        member_user_ids = [str(m.user_id) for m in room_members]
        role_map = {}
        if member_user_ids:
            for cache in UserCache.objects.filter(user_id__in=member_user_ids):
                role_map[cache.user_id] = cache.role

        results = []
        for msg in page_obj:
            # 接收者：私聊会话中，非发送者的成员
            receiver = None
            for m in room_members:
                if m.user_id != msg.sender_id:
                    receiver = m
                    break

            sender_role = role_map.get(str(msg.sender_id), '')
            receiver_role = role_map.get(str(receiver.user_id), '') if receiver else ''

            results.append({
                'id': str(msg.id),
                'room_id': str(msg.room_id),
                'sender_id': msg.sender_id,
                'sender_type': msg.sender_type,
                'sender_name': self._get_sender_name(msg),
                'sender_role': sender_role,
                'receiver_id': receiver.user_id if receiver else None,
                'receiver_name': UserCacheService.get_display_name(receiver.user_id) if receiver else None,
                'receiver_role': receiver_role,
                'msg_type': msg.msg_type,
                'content': msg.content,
                'is_deleted': msg.is_deleted,
                'seq': msg.seq,
                'created_at': msg.created_at.isoformat() if msg.created_at else None,
            })

        return api_response({
            'results': results,
            'total': paginator.count,
            'page': page,
            'page_size': page_size,
            'has_next': page_obj.has_next(),
        })

    def _get_sender_name(self, msg):
        if msg.sender_type == 'ai':
            return '小迪助手'
        if msg.sender_type == 'system':
            return '系统通知'
        if msg.sender_id:
            return UserCacheService.get_display_name(msg.sender_id)
        return ''


class AdminMessageDeleteView(AdminPermission, APIView):
    """删除消息"""
    permission_classes = [IsAdmin]

    def delete(self, request, message_id):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        try:
            msg = Message.objects.get(id=message_id)
        except Message.DoesNotExist:
            return api_error('消息不存在', code=4004, status=404)

        msg.is_deleted = True
        msg.save(update_fields=['is_deleted'])

        self._log_action(
            admin_id, 'delete_message',
            target_type='message', target_id=message_id,
            detail=f'消息内容: {msg.content[:100]}' if msg.content else '',
        )

        return api_response({'message_id': str(message_id)}, message='消息已删除')


class AdminReportListView(AdminPermission, APIView):
    """举报列表"""
    permission_classes = [IsAdmin]

    def get(self, request):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        status = request.query_params.get('status', '')

        qs = MessageReport.objects.all()
        if status:
            qs = qs.filter(status=status)

        qs = qs.order_by('-created_at')
        page_obj, paginator = _paginate(qs, page, page_size)

        results = []
        for report in page_obj:
            results.append({
                'id': str(report.id),
                'message_id': report.message_id,
                'room_id': report.room_id,
                'reporter_id': report.reporter_id,
                'reporter_name': UserCacheService.get_display_name(report.reporter_id),
                'reported_user_id': report.reported_user_id,
                'reported_user_name': UserCacheService.get_display_name(report.reported_user_id) if report.reported_user_id else '',
                'reason': report.reason,
                'reason_label': report.get_reason_display(),
                'description': report.description,
                'status': report.status,
                'status_label': report.get_status_display(),
                'handled_by': report.handled_by,
                'handled_at': report.handled_at.isoformat() if report.handled_at else None,
                'created_at': report.created_at.isoformat() if report.created_at else None,
            })

        return api_response({
            'results': results,
            'total': paginator.count,
            'page': page,
            'page_size': page_size,
            'has_next': page_obj.has_next(),
        })


class AdminReportDetailView(AdminPermission, APIView):
    """处理举报"""
    permission_classes = [IsAdmin]

    def get(self, request, report_id):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        try:
            report = MessageReport.objects.get(id=report_id)
        except MessageReport.DoesNotExist:
            return api_error('举报记录不存在', code=4004, status=404)

        return api_response({
            'id': str(report.id),
            'message_id': report.message_id,
            'room_id': report.room_id,
            'reporter_id': report.reporter_id,
            'reported_user_id': report.reported_user_id,
            'reason': report.reason,
            'description': report.description,
            'status': report.status,
            'handled_by': report.handled_by,
            'handled_at': report.handled_at.isoformat() if report.handled_at else None,
            'created_at': report.created_at.isoformat() if report.created_at else None,
        })

    def put(self, request, report_id):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        status = request.data.get('status', '')
        if status not in ['pending', 'ignored', 'warned', 'muted', 'banned', 'deleted']:
            return api_error('无效的处理状态', code=400)

        try:
            report = MessageReport.objects.get(id=report_id)
        except MessageReport.DoesNotExist:
            return api_error('举报记录不存在', code=4004, status=404)

        report.status = status
        report.handled_by = str(admin_id)
        report.handled_at = timezone.now()
        report.save()

        self._log_action(
            admin_id, 'handle_report',
            target_type='report', target_id=report_id,
            detail=f'处理结果: {status}',
        )

        return api_response({'report_id': str(report_id)}, message='举报处理成功')


class AdminFileListView(AdminPermission, APIView):
    """IM 文件列表"""
    permission_classes = [IsAdmin]

    def get(self, request):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        file_type = request.query_params.get('type', '')
        keyword = request.query_params.get('keyword', '')

        qs = Message.objects.filter(msg_type__in=['image', 'file', 'video', 'audio'])
        if file_type:
            qs = qs.filter(msg_type=file_type)
        if keyword:
            qs = qs.filter(content__contains=keyword)

        qs = qs.order_by('-created_at')
        page_obj, paginator = _paginate(qs, page, page_size)

        results = []
        for msg in page_obj:
            url = msg.content or ''
            # 从 URL 中提取文件名
            name = url.split('/')[-1].split('?')[0] if url else ''
            results.append({
                'file_id': str(msg.id),
                'id': str(msg.id),
                'name': name,
                'type': msg.msg_type,
                'url': url,
                'size': None,
                'modified_at': msg.created_at.isoformat() if msg.created_at else None,
                'room_id': str(msg.room_id) if msg.room_id else '',
                'sender_name': self._get_sender_name(msg),
            })

        return api_response({
            'results': results,
            'total': paginator.count,
            'page': page,
            'page_size': page_size,
            'has_next': page_obj.has_next(),
        })

    def _get_sender_name(self, msg):
        if msg.sender_type == 'ai':
            return '小迪助手'
        if msg.sender_type == 'system':
            return '系统通知'
        if msg.sender_id:
            return UserCacheService.get_display_name(msg.sender_id)
        return ''


class AdminFileDeleteView(AdminPermission, APIView):
    """删除 IM 文件/消息"""
    permission_classes = [IsAdmin]

    def delete(self, request, file_id):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        try:
            msg = Message.objects.get(id=file_id)
        except Message.DoesNotExist:
            return api_error('文件不存在', code=4004, status=404)

        msg.is_deleted = True
        msg.save(update_fields=['is_deleted'])

        self._log_action(
            admin_id, 'delete_file',
            target_type='message', target_id=file_id,
            detail=f'文件类型: {msg.msg_type}',
        )

        return api_response({'file_id': str(file_id)}, message='文件已删除')


class AdminConfigView(AdminPermission, APIView):
    """IM 系统配置"""
    permission_classes = [IsAdmin]

    def get(self, request):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        configs = SystemConfig.objects.all()
        data = {c.config_key: {'value': c.config_value, 'description': c.description, 'updated_at': c.updated_at.isoformat()} for c in configs}
        return api_response(data)

    def put(self, request):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        configs = request.data.get('configs', {})
        if not configs:
            return api_error('请提供配置项', code=400)

        for key, value in configs.items():
            SystemConfig.objects.update_or_create(
                config_key=key,
                defaults={'config_value': value, 'description': request.data.get('description', '')},
            )

        self._log_action(
            admin_id, 'update_config',
            target_type='config', target_id='',
            detail=f'更新配置: {list(configs.keys())}',
        )

        return api_response(message='配置更新成功')


class AdminSensitiveWordView(AdminPermission, APIView):
    """敏感词列表/新增"""
    permission_classes = [IsAdmin]

    def get(self, request):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        keyword = request.query_params.get('keyword', '')

        qs = SensitiveWord.objects.all()
        if keyword:
            qs = qs.filter(word__contains=keyword)

        qs = qs.order_by('-created_at')
        page_obj, paginator = _paginate(qs, page, page_size)

        results = []
        for item in page_obj:
            results.append({
                'id': str(item.id),
                'word': item.word,
                'category': item.category,
                'is_active': item.is_active,
                'created_at': item.created_at.isoformat() if item.created_at else None,
            })

        return api_response({
            'results': results,
            'total': paginator.count,
            'page': page,
            'page_size': page_size,
            'has_next': page_obj.has_next(),
        })

    def post(self, request):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        word = request.data.get('word', '').strip()
        category = request.data.get('category', 'general')

        if not word:
            return api_error('敏感词不能为空', code=400)

        sw, created = SensitiveWord.objects.get_or_create(
            word=word,
            defaults={'category': category, 'is_active': True}
        )
        if not created:
            return api_error('敏感词已存在', code=400)

        self._log_action(
            admin_id, 'add_sensitive_word',
            target_type='sensitive_word', target_id=str(sw.id),
            detail=f'敏感词: {word}',
        )

        return api_response({'id': str(sw.id)}, message='敏感词添加成功')


class AdminSensitiveWordDetailView(AdminPermission, APIView):
    """敏感词详情/修改/删除"""
    permission_classes = [IsAdmin]

    def put(self, request, pk):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        try:
            sw = SensitiveWord.objects.get(id=pk)
        except SensitiveWord.DoesNotExist:
            return api_error('敏感词不存在', code=4004, status=404)

        word = request.data.get('word', '').strip()
        category = request.data.get('category', sw.category)
        is_active = request.data.get('is_active')

        if word:
            sw.word = word
        sw.category = category
        if is_active is not None:
            sw.is_active = bool(is_active)
        sw.save()

        self._log_action(
            admin_id, 'update_sensitive_word',
            target_type='sensitive_word', target_id=pk,
            detail=f'敏感词: {sw.word}',
        )

        return api_response({'id': str(sw.id)}, message='敏感词更新成功')

    def delete(self, request, pk):
        is_admin, err = self._check_admin(request)
        if not is_admin:
            return err

        admin_id = self._get_admin_id(request)
        try:
            sw = SensitiveWord.objects.get(id=pk)
        except SensitiveWord.DoesNotExist:
            return api_error('敏感词不存在', code=4004, status=404)

        word = sw.word
        sw.delete()

        self._log_action(
            admin_id, 'delete_sensitive_word',
            target_type='sensitive_word', target_id=pk,
            detail=f'敏感词: {word}',
        )

        return api_response(message='敏感词已删除')

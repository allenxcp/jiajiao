"""WebSocket Consumer - 聊天实时通信

匿名 WebSocket 方案：
- connect 时不认证，直接 accept
- 客户端通过 identify 消息上报 user_id（用于在线状态和多设备管理）
- 消息体中必须包含 sender_id / receiver_id / room_id
- 在线状态通过 Django cache 维护 channel 集合，兼容 LocMemCache
"""
import hashlib
import json
import asyncio
import logging
from datetime import datetime

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.core.cache import cache
from django.db.models import F, Sum, Max
from django.utils import timezone

from apps.chat.models import ChatRoom, ChatMember, Message
from apps.accounts.models import UserCache
from apps.accounts.services import UserCacheService
from apps.system_api.client import MainSystemClient
from apps.ai.service import AIChatService
from apps.chat.security import sanitize_message_content, check_sensitive_words, mask_sensitive_data

logger = logging.getLogger(__name__)


class ChatConsumer(AsyncWebsocketConsumer):
    """聊天 WebSocket Consumer

    处理实时消息收发、在线状态、AI 回复、转接人工等。
    认证方式：匿名连接，客户端发送 {type:'identify', data:{user_id}} 上报身份。
    """

    # 客户端可发送的消息类型白名单
    VALID_MSG_TYPES = ['text', 'image', 'video', 'file', 'audio', 'card']

    # ========== 连接生命周期 ==========

    # 心跳超时时间（秒）：超过此时间未收到 ping 视为下线
    HEARTBEAT_INTERVAL = 30
    HEARTBEAT_TIMEOUT = 90

    async def connect(self):
        try:
            self.user_id = None
            self.identified = False
            self.rooms = set()
            self.last_ping_at = timezone.now()
            self.heartbeat_task = None
            await self.accept()
            logger.info(f'[WS] client connected: {self.channel_name}')
        except Exception as e:
            logger.error(f'[WS] connect error: {e}', exc_info=True)
            try:
                await self.close(code=4000)
            except Exception:
                pass

    async def disconnect(self, close_code):
        try:
            self._stop_heartbeat_check()
            if self.user_id:
                became_offline = await self.remove_user_channel()
                if became_offline:
                    await self.broadcast_presence('offline')
                await self._leave_all_rooms()
        except Exception as e:
            logger.error(f'[WS] disconnect error: {e}', exc_info=True)

    async def receive(self, text_data):
        try:
            try:
                data = json.loads(text_data)
            except json.JSONDecodeError:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'data': {'message': '无效的 JSON 格式'},
                }))
                return

            msg_type = data.get('type')
            payload = data.get('data') or {}

            logger.info(f'[WS] recv type={msg_type}')

            # 允许匿名连接时处理的消息
            if msg_type == 'identify':
                await self.handle_identify(payload)
                return

            if msg_type == 'ping':
                await self.handle_ping(payload)
                return

            # 其他消息需要已 identify
            if not self.identified:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'data': {'message': '请先发送 identify 消息', 'code': 'IDENTIFY_REQUIRED'},
                }))
                return

            handlers = {
                'join_room': self.handle_join_room,
                'leave_room': self.handle_leave_room,
                'message': self.handle_message,
                'typing': self.handle_typing,
                'read': self.handle_read,
                'recall': self.handle_recall,
                'forward': self.handle_forward,
                'report': self.handle_report,
                'pin': self.handle_pin,
                'mute': self.handle_mute,
                'quick_reply': self.handle_quick_reply,
                'sync': self.handle_sync,
                'online': self.handle_online,
                'offline': self.handle_offline,
            }

            handler = handlers.get(msg_type)
            if not handler:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'data': {'message': f'不支持的消息类型: {msg_type}'},
                }))
                return

            await handler(payload)
        except Exception as e:
            logger.error(f'[WS] receive error: {e}', exc_info=True)
            try:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'data': {'message': f'服务器错误: {str(e)}'},
                }))
            except Exception:
                pass

    # ========== 身份与在线状态 ==========

    async def handle_identify(self, data):
        """客户端上报 user_id，建立身份绑定"""
        user_id = data.get('user_id')
        if not user_id:
            await self._error('user_id 不能为空')
            return

        self.user_id = str(user_id)
        self.identified = True

        # 加入用户 channel 集合，并踢掉旧设备
        old_channels = await self.add_user_channel()
        await self._join_channel_specific_group()
        await self._join_user_group()
        await self._kick_old_channels(old_channels)
        await self._join_all_rooms()
        await self.set_online()
        await self.broadcast_presence('online')

        # 把相关 room 里其他在线成员的状态推送给当前用户
        try:
            await self._notify_current_user_online_members()
        except Exception as e:
            logger.error(f'[WS] notify online members error: {e}')

        # 推送未读数
        try:
            unread_count = await self.get_total_unread()
            await self.send(text_data=json.dumps({
                'type': 'unread_count',
                'data': {'total': unread_count},
            }))
        except Exception as e:
            logger.error(f'[WS] send unread error: {e}')

        # 发送心跳配置
        try:
            await self.send(text_data=json.dumps({
                'type': 'heartbeat_config',
                'data': {'interval': self.HEARTBEAT_INTERVAL, 'timeout': self.HEARTBEAT_TIMEOUT},
            }))
        except Exception as e:
            logger.error(f'[WS] send heartbeat config error: {e}')

        await self.send(text_data=json.dumps({
            'type': 'identified',
            'data': {'user_id': self.user_id},
        }))
        logger.info(f'[WS] user={self.user_id} identified')

        # 启动后端心跳检测
        self._start_heartbeat_check()

    async def handle_online(self, data=None):
        if not self.user_id:
            return
        await self.refresh_user_channel_ttl()
        await self.set_online()
        await self.broadcast_presence('online')

    async def handle_offline(self, data=None):
        if not self.user_id:
            return
        became_offline = await self.remove_user_channel()
        if became_offline:
            await self.broadcast_presence('offline')

    async def handle_ping(self, data=None):
        self.last_ping_at = timezone.now()
        if self.user_id:
            await self.refresh_user_channel_ttl()
        await self.send(text_data=json.dumps({
            'type': 'pong',
            'data': {'timestamp': timezone.now().isoformat()},
        }))

    @database_sync_to_async
    def add_user_channel(self):
        """将当前 channel 加入用户 channel 集合，返回需要被踢掉的其他 channel 列表"""
        key = f'ws_channels:{self.user_id}'
        channels = cache.get(key, []) or []
        old_channels = list(channels)
        if self.channel_name not in channels:
            channels.append(self.channel_name)
        cache.set(key, channels, timeout=86400 * 7)
        return [ch for ch in old_channels if ch != self.channel_name]

    @database_sync_to_async
    def remove_user_channel(self):
        """从用户 channel 集合中移除当前 channel；若集合为空则设置离线"""
        key = f'ws_channels:{self.user_id}'
        channels = cache.get(key, []) or []
        if self.channel_name in channels:
            channels.remove(self.channel_name)
        if channels:
            cache.set(key, channels, timeout=86400 * 7)
            return False
        cache.delete(key)
        UserCacheService.update_online_status(self.user_id, False)
        return True

    @database_sync_to_async
    def refresh_user_channel_ttl(self):
        """刷新 channel 集合 TTL"""
        key = f'ws_channels:{self.user_id}'
        channels = cache.get(key, []) or []
        if self.channel_name in channels:
            cache.set(key, channels, timeout=86400 * 7)

    @database_sync_to_async
    def set_online(self):
        """设置在线状态"""
        UserCacheService.update_online_status(self.user_id, True)

    @database_sync_to_async
    def check_user_online(self, user_id):
        """检查指定用户是否在线"""
        key = f'ws_channels:{user_id}'
        channels = cache.get(key, []) or []
        return len(channels) > 0

    def _channel_group_name(self, channel_name=None):
        """生成合法的 channel-specific group 名"""
        ch = channel_name or self.channel_name
        return f'ch_{hashlib.sha256(ch.encode()).hexdigest()[:32]}'

    def _start_heartbeat_check(self):
        """启动后端心跳超时检测任务"""
        if self.heartbeat_task:
            return

        async def check():
            while True:
                await asyncio.sleep(self.HEARTBEAT_INTERVAL)
                try:
                    elapsed = (timezone.now() - self.last_ping_at).total_seconds()
                    if elapsed > self.HEARTBEAT_TIMEOUT:
                        logger.info(f'[WS] user={self.user_id} heartbeat timeout, closing')
                        await self.close(code=4003)
                        break
                except Exception as e:
                    logger.error(f'[WS] heartbeat check error: {e}')
                    break

        self.heartbeat_task = asyncio.create_task(check())

    def _stop_heartbeat_check(self):
        """停止后端心跳检测任务"""
        if self.heartbeat_task:
            try:
                self.heartbeat_task.cancel()
            except Exception:
                pass
            self.heartbeat_task = None

    async def _join_user_group(self):
        await self.channel_layer.group_add(f'user_{self.user_id}', self.channel_name)

    async def _leave_user_group(self):
        await self.channel_layer.group_discard(f'user_{self.user_id}', self.channel_name)

    async def _kick_old_channels(self, old_channels):
        """向旧 channel 的专属 group 发送踢下线消息"""
        for ch in old_channels:
            try:
                await self.channel_layer.group_send(
                    self._channel_group_name(ch),
                    {
                        'type': 'force_disconnect',
                        'message': '账号在其他设备登录',
                    },
                )
            except Exception as e:
                logger.warning(f'[WS] 踢掉旧 channel 失败: {ch}, error={e}')

    async def _join_channel_specific_group(self):
        await self.channel_layer.group_add(self._channel_group_name(), self.channel_name)

    async def _leave_channel_specific_group(self):
        await self.channel_layer.group_discard(self._channel_group_name(), self.channel_name)

    async def _join_all_rooms(self):
        try:
            room_ids = await self.get_user_room_ids()
            logger.info(f'[WS] user={self.user_id} join rooms={room_ids}')
            for room_id in room_ids:
                self.rooms.add(str(room_id))
                await self.channel_layer.group_add(f'room_{room_id}', self.channel_name)
        except Exception as e:
            logger.error(f'[WS] join rooms error: {e}')

    async def _leave_all_rooms(self):
        try:
            for room_id in list(self.rooms):
                await self.channel_layer.group_discard(f'room_{room_id}', self.channel_name)
            self.rooms.clear()
            await self._leave_user_group()
            await self._leave_channel_specific_group()
        except Exception as e:
            logger.error(f'[WS] leave rooms error: {e}')

    async def _notify_current_user_online_members(self):
        """identify 后，把相关 room 里其他在线成员的状态推送给当前用户"""
        room_ids = await self.get_user_room_ids()
        logger.info(f'[WS] _notify_current_user_online_members user={self.user_id} rooms={room_ids}')
        for room_id in room_ids:
            other_ids = await self.get_other_member_ids(room_id)
            logger.info(f'[WS] room={room_id} other_ids={other_ids}')
            for other_id in other_ids:
                is_online = await self.check_user_online(other_id)
                logger.info(f'[WS] check user={other_id} online={is_online}')
                if is_online:
                    await self.send(text_data=json.dumps({
                        'type': 'presence',
                        'data': {
                            'user_id': str(other_id),
                            'room_id': str(room_id),
                            'online': True,
                        },
                    }))

    async def broadcast_presence(self, status):
        """广播在线状态给所有相关会话的成员"""
        try:
            room_ids = await self.get_user_room_ids()
            logger.info(f'[WS] broadcast_presence user={self.user_id} status={status} rooms={room_ids}')
            for room_id in room_ids:
                await self.channel_layer.group_send(
                    f'room_{room_id}',
                    {
                        'type': 'presence_event',
                        'user_id': str(self.user_id),
                        'room_id': str(room_id),
                        'status': status,
                    },
                )
        except Exception as e:
            logger.error(f'[WS] broadcast_presence error: {e}')

    # ========== 房间操作 ==========

    async def handle_join_room(self, data):
        """动态加入 room 组"""
        room_id = data.get('room_id')
        if not room_id:
            return

        is_member = await self.is_room_member(room_id)
        if not is_member:
            await self._error('您不是该会话成员')
            return

        self.rooms.add(str(room_id))
        await self.channel_layer.group_add(f'room_{room_id}', self.channel_name)
        logger.info(f'[WS] user={self.user_id} joined room={room_id}')

        # 推送该房间其他成员的在线状态
        other_ids = await self.get_other_member_ids(room_id)
        for other_id in other_ids:
            is_online = await self.check_user_online(other_id)
            if is_online:
                await self.send(text_data=json.dumps({
                    'type': 'presence',
                    'data': {
                        'user_id': other_id,
                        'room_id': str(room_id),
                        'online': True,
                    },
                }))

        await self.send(text_data=json.dumps({
            'type': 'joined_room',
            'data': {'room_id': str(room_id)},
        }))

    async def handle_leave_room(self, data):
        """离开 room 组"""
        room_id = data.get('room_id')
        if not room_id:
            return
        room_id = str(room_id)
        if room_id in self.rooms:
            self.rooms.remove(room_id)
        await self.channel_layer.group_discard(f'room_{room_id}', self.channel_name)

    # ========== 消息处理 ==========

    async def handle_message(self, data):
        try:
            room_id = data.get('room_id')
            sender_id = data.get('sender_id')
            receiver_id = data.get('receiver_id')
            sender_type = data.get('sender_type', 'user')
            msg_type = data.get('msg_type', 'text')
            content = data.get('content', '')
            client_msg_id = data.get('client_msg_id', '')
            reply_to = data.get('reply_to')

            logger.info(f'[WS] handle_message: room_id={room_id}, sender_id={sender_id}, msg_type={msg_type}, client_msg_id={client_msg_id}')

            if msg_type not in self.VALID_MSG_TYPES:
                return await self._error(f'不支持的消息类型: {msg_type}')

            if not room_id or not content:
                return await self._error('消息参数缺失: room_id 和 content 是必填项')

            if not sender_id:
                return await self._error('消息参数缺失: sender_id 是必填项')

            # 校验 sender_type
            if sender_type not in ('user', 'ai', 'system'):
                return await self._error(f'非法 sender_type: {sender_type}')

            if not await self.check_rate_limit(sender_id):
                return

            is_member = await self.is_room_member(room_id)
            if not is_member:
                logger.warning(f'sender_id={sender_id} 非会话 room_id={room_id} 成员')
                return await self._error('您不是该会话成员，无权发送消息')

            if msg_type == 'text':
                content = sanitize_message_content(content, msg_type='text')
                found_words = await database_sync_to_async(check_sensitive_words)(content)
                if found_words:
                    await self.send(text_data=json.dumps({
                        'type': 'error',
                        'data': {'message': '消息包含敏感词，请修改后重发', 'code': 'SENSITIVE_WORD'},
                    }))
                    return

            message = await self.save_message(
                room_id=room_id,
                content=content,
                msg_type=msg_type,
                client_msg_id=client_msg_id,
                reply_to=reply_to,
                sender_id=str(sender_id),
                receiver_id=receiver_id,
                sender_type=sender_type,
                is_read=False,
                is_deleted=False,
                status='sent',
            )
            if not message:
                return await self._error('消息保存失败')

            logger.info(f'[WS] 消息发送成功: msg_id={message.id}, sender_id={sender_id}, room_id={room_id}')

            message_data = await self.format_message(message)
            room = await self.get_room(room_id)
            actual_receiver_id = message.receiver_id

            if room and room.type == 'private':
                room_display_name = await self.get_room_display_name(room_id, str(sender_id))
                room_avatar = await self.get_room_avatar(room_id, str(sender_id))
                
                message_with_room = dict(message_data)
                message_with_room['room_display_name'] = room_display_name
                message_with_room['room_avatar'] = room_avatar
                
                await self.channel_layer.group_send(
                    f'user_{sender_id}',
                    {'type': 'chat_message', 'message': message_with_room},
                )
                if actual_receiver_id and str(actual_receiver_id) != str(sender_id):
                    receiver_is_member = await self.check_room_member(str(actual_receiver_id), room_id)
                    if not receiver_is_member:
                        await database_sync_to_async(ChatMember.objects.get_or_create)(
                            room_id=room_id, user_id=str(actual_receiver_id)
                        )
                    
                    receiver_room_name = await self.get_room_display_name(room_id, str(actual_receiver_id))
                    receiver_room_avatar = await self.get_room_avatar(room_id, str(actual_receiver_id))
                    receiver_message = dict(message_data)
                    receiver_message['room_display_name'] = receiver_room_name
                    receiver_message['room_avatar'] = receiver_room_avatar
                    
                    is_receiver_muted = await self.is_user_muted(actual_receiver_id, room_id)
                    if is_receiver_muted:
                        await self.send(text_data=json.dumps({
                            'type': 'mute_notification',
                            'data': {
                                'room_id': str(room_id),
                                'user_id': str(actual_receiver_id),
                                'message': '该用户已开启免打扰',
                                'client_msg_id': client_msg_id,
                            },
                        }))
                    else:
                        await self.channel_layer.group_send(
                            f'user_{actual_receiver_id}',
                            {'type': 'chat_message', 'message': receiver_message},
                        )
                        unread = await self.get_user_unread(actual_receiver_id)
                        await self.channel_layer.group_send(
                            f'user_{actual_receiver_id}',
                            {'type': 'unread_count', 'data': {'total': unread}},
                        )
            elif room and room.type == 'ai':
                await self.channel_layer.group_send(
                    f'user_{sender_id}',
                    {'type': 'chat_message', 'message': message_data},
                )
                await self.handle_ai_response(room_id, content, message_data, sender_id)
                return
            else:
                await self.channel_layer.group_send(
                    f'room_{room_id}',
                    {'type': 'chat_message', 'message': message_data},
                )
                member_ids = await self.get_other_member_ids(room_id)
                for member_id in member_ids:
                    unread = await self.get_user_unread(member_id)
                    await self.channel_layer.group_send(
                        f'user_{member_id}',
                        {'type': 'unread_count', 'data': {'total': unread}},
                    )

        except Exception as e:
            logger.error(f'[WS] handle_message error: {e}', exc_info=True)
            await self._error(f'服务器错误: {str(e)}')

    async def handle_typing(self, data):
        room_id = data.get('room_id')
        is_typing = data.get('is_typing', True)

        if not room_id:
            return

        is_member = await self.is_room_member(room_id)
        if not is_member:
            return

        user_info = await database_sync_to_async(UserCacheService.get_user_info)(self.user_id)
        username = user_info.get('username', '用户') if user_info else '用户'

        typing_data = {
            'type': 'typing_indicator',
            'data': {
                'user_id': self.user_id,
                'username': username,
                'is_typing': is_typing,
            },
        }

        room = await self.get_room(room_id)
        if room and room.type == 'private':
            other_ids = await self.get_other_member_ids(room_id)
            for other_id in other_ids:
                await self.channel_layer.group_send(f'user_{other_id}', typing_data)
        else:
            await self.channel_layer.group_send(f'room_{room_id}', typing_data)

    async def handle_read(self, data):
        room_id = data.get('room_id')
        if not room_id:
            return

        sender_ids = await self.mark_read(room_id)

        for sender_id in sender_ids:
            if str(sender_id) != str(self.user_id):
                await self.channel_layer.group_send(
                    f'user_{sender_id}',
                    {
                        'type': 'read_event',
                        'data': {
                            'room_id': str(room_id),
                            'user_id': str(self.user_id),
                        },
                    },
                )

        unread_count = await self.get_total_unread()
        await self.send(text_data=json.dumps({
            'type': 'unread_count',
            'data': {'total': unread_count},
        }))

    async def handle_recall(self, data):
        message_id = data.get('message_id')
        if not message_id:
            return

        success, room_id = await self.db_recall_message(message_id)
        if not success:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'data': {'message': '撤回失败，消息不存在或超过2分钟'},
            }))
            return

        if room_id:
            room = await self.get_room(room_id)
            recall_data = {
                'type': 'recall_event',
                'data': {
                    'message_id': message_id,
                    'room_id': str(room_id),
                },
            }
            if room and room.type == 'private':
                await self.channel_layer.group_send(f'user_{self.user_id}', recall_data)
                other_ids = await self.get_other_member_ids(room_id)
                for other_id in other_ids:
                    await self.channel_layer.group_send(f'user_{other_id}', recall_data)
            else:
                await self.channel_layer.group_send(f'room_{room_id}', recall_data)

    async def handle_forward(self, data):
        """转发消息到目标会话"""
        message_id = data.get('message_id')
        target_room_id = data.get('target_room_id')
        if not message_id or not target_room_id:
            return await self._error('缺少 message_id 或 target_room_id')

        is_member = await self.is_room_member(target_room_id)
        if not is_member:
            return await self._error('目标会话不存在或无权访问')

        forwarded = await self.db_forward_message(message_id, target_room_id)
        if not forwarded:
            return await self._error('转发失败')

        message_data = await self.format_message(forwarded)
        await self.channel_layer.group_send(
            f'room_{target_room_id}',
            {'type': 'chat_message', 'message': message_data},
        )

    async def handle_report(self, data):
        """举报消息"""
        message_id = data.get('message_id')
        reason = data.get('reason', '')
        description = data.get('description', '')
        if not message_id:
            return await self._error('缺少 message_id')
        if not reason:
            return await self._error('请提供举报原因')

        ok = await self.db_report_message(message_id, reason, description)
        if not ok:
            return await self._error('举报功能暂未开启')

        await self.send(text_data=json.dumps({
            'type': 'report_result',
            'data': {'message_id': str(message_id), 'status': 'submitted'},
        }))

    async def handle_pin(self, data):
        """会话置顶"""
        room_id = data.get('room_id')
        is_pinned = data.get('is_pinned')
        if not room_id or is_pinned is None:
            return await self._error('缺少 room_id 或 is_pinned')

        member = await self.get_room_member(room_id)
        if not member:
            return await self._error('会话不存在或无权访问')

        await self.db_update_member_field(member, 'is_pinned', bool(is_pinned))
        await self.send(text_data=json.dumps({
            'type': 'pin_result',
            'data': {'room_id': str(room_id), 'is_pinned': bool(is_pinned)},
        }))

    async def handle_mute(self, data):
        """会话免打扰"""
        room_id = data.get('room_id')
        is_muted = data.get('is_muted')
        if not room_id or is_muted is None:
            return await self._error('缺少 room_id 或 is_muted')

        member = await self.get_room_member(room_id)
        if not member:
            return await self._error('会话不存在或无权访问')

        await self.db_update_member_field(member, 'is_muted', bool(is_muted))
        await self.send(text_data=json.dumps({
            'type': 'mute_result',
            'data': {'room_id': str(room_id), 'is_muted': bool(is_muted)},
        }))

    async def handle_quick_reply(self, data):
        action = data.get('action')
        room_id = data.get('room_id')

        if action == 'transfer':
            if not room_id:
                return
            is_member = await self.is_room_member(room_id)
            if not is_member:
                return
            await self.do_transfer(room_id)

    async def handle_sync(self, data):
        room_id = data.get('room_id')
        last_msg_id = data.get('last_msg_id')

        if not room_id:
            return

        is_member = await self.is_room_member(room_id)
        if not is_member:
            return

        messages = await self.get_messages_after(room_id, last_msg_id)
        for message in messages:
            message_data = await self.format_message(message)
            await self.send(text_data=json.dumps({
                'type': 'message',
                'data': message_data,
            }))

    # ========== AI 回复与转人工 ==========

    async def handle_ai_response(self, room_id, user_message, user_message_data=None, user_id=None):
        """处理 AI 回复"""
        ai_receiver_id = user_id or self.user_id

        await self.channel_layer.group_send(
            f'user_{ai_receiver_id}',
            {
                'type': 'typing_indicator',
                'data': {
                    'user_id': 'ai',
                    'username': '小迪',
                    'is_typing': True,
                },
            },
        )

        await asyncio.sleep(0.5)

        user_info = await database_sync_to_async(UserCacheService.get_user_info)(ai_receiver_id)
        ai_result = await database_sync_to_async(AIChatService.get_response)(user_message, user_info)

        fallback_key = f'ai_fallback:{room_id}:{ai_receiver_id}'
        is_fallback = (
            not ai_result.get('transfer')
            and ai_result.get('content') == AIChatService.FALLBACK_ANSWER
        )
        if is_fallback:
            fallback_count = cache.get(fallback_key, 0) + 1
            cache.set(fallback_key, fallback_count, 3600)
            if fallback_count >= 3:
                ai_result = {
                    'content': '您的问题我暂时无法解答，正在为您转接人工客服...',
                    'quick_replies': [],
                    'transfer': True,
                }
                cache.delete(fallback_key)
        else:
            cache.delete(fallback_key)

        await self.channel_layer.group_send(
            f'user_{ai_receiver_id}',
            {
                'type': 'typing_indicator',
                'data': {
                    'user_id': 'ai',
                    'username': '小迪',
                    'is_typing': False,
                },
            },
        )

        ai_message = await self.save_ai_message(room_id, ai_result)
        if ai_message:
            message_data = await self.format_message(ai_message)
            await self.channel_layer.group_send(
                f'user_{ai_receiver_id}',
                {'type': 'chat_message', 'message': message_data},
            )

        if ai_result.get('transfer'):
            await self.do_transfer(room_id)

    async def do_transfer(self, room_id):
        """执行转接人工客服"""
        user_info = await database_sync_to_async(UserCacheService.get_user_info)(self.user_id)
        transfer_info = await database_sync_to_async(AIChatService.transfer_to_human)(user_info)

        if transfer_info.get('success'):
            admin_id = transfer_info['admin_id']
            admin_name = transfer_info['admin_name']

            await self.update_room_type(room_id, 'private', admin_id)
            await self.add_room_member(room_id, admin_id)

            system_msg = await self.save_system_message(room_id, transfer_info['message'])
            if system_msg:
                msg_data = await self.format_message(system_msg)
                await self.channel_layer.group_send(
                    f'user_{self.user_id}',
                    {'type': 'chat_message', 'message': msg_data},
                )
                await self.channel_layer.group_send(
                    f'user_{admin_id}',
                    {'type': 'chat_message', 'message': msg_data},
                )

            await self.channel_layer.group_send(
                f'user_{admin_id}',
                {
                    'type': 'transfer',
                    'data': {
                        'room_id': str(room_id),
                        'from': 'ai',
                        'to_admin_id': admin_id,
                        'admin_name': admin_name,
                        'message': transfer_info['message'],
                    },
                },
            )

            await database_sync_to_async(MainSystemClient.webhook_notify)(
                'transfer',
                {
                    'room_id': str(room_id),
                    'user_id': self.user_id,
                    'admin_id': admin_id,
                    'admin_name': admin_name,
                },
            )
        else:
            pending_content = json.dumps({
                'content': transfer_info['message'],
                'status': 'pending',
            }, ensure_ascii=False)
            fallback_msg = await self.save_ai_message(room_id, {
                'content': pending_content,
                'quick_replies': [],
            })
            if fallback_msg:
                msg_data = await self.format_message(fallback_msg)
                await self.channel_layer.group_send(
                    f'room_{room_id}',
                    {'type': 'chat_message', 'message': msg_data},
                )

    # ========== Channel Layer 事件处理 ==========

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message',
            'data': event['message'],
        }))

    async def typing_indicator(self, event):
        await self.send(text_data=json.dumps({
            'type': 'typing',
            'data': event['data'],
        }))

    async def recall_event(self, event):
        await self.send(text_data=json.dumps({
            'type': 'recall',
            'data': event['data'],
        }))

    async def transfer(self, event):
        await self.send(text_data=json.dumps({
            'type': 'transfer',
            'data': event['data'],
        }))

    async def force_disconnect(self, event):
        await self.send(text_data=json.dumps({
            'type': 'force_disconnect',
            'data': {'message': event.get('message', '账号在其他设备登录')},
        }))
        await self.close(code=4002)

    async def unread_count(self, event):
        await self.send(text_data=json.dumps({
            'type': 'unread_count',
            'data': event.get('data', {'total': 0}),
        }))

    async def read_event(self, event):
        await self.send(text_data=json.dumps({
            'type': 'read_event',
            'data': event.get('data', {}),
        }))

    async def presence_event(self, event):
        if event.get('user_id') == str(self.user_id):
            return
        try:
            await self.send(text_data=json.dumps({
                'type': 'presence',
                'data': {
                    'user_id': event['user_id'],
                    'room_id': event.get('room_id'),
                    'online': event['status'] == 'online',
                },
            }))
        except Exception:
            # 对端连接可能已关闭，忽略
            pass

    # ========== 数据库操作 ==========

    @database_sync_to_async
    def get_user_room_ids(self):
        """获取用户所有会话 ID"""
        members = ChatMember.objects.filter(user_id=self.user_id).values_list('room_id', flat=True)
        return set(str(rid) for rid in members)

    @database_sync_to_async
    def is_room_member(self, room_id):
        """验证当前用户是否为会话成员"""
        return ChatMember.objects.filter(room_id=room_id, user_id=self.user_id).exists()

    @database_sync_to_async
    def check_room_member(self, user_id, room_id):
        """检查指定用户是否为会话成员"""
        return ChatMember.objects.filter(room_id=room_id, user_id=str(user_id)).exists()

    @database_sync_to_async
    def get_room_display_name(self, room_id, viewer_id):
        """获取会话显示名称（对指定用户）"""
        room = ChatRoom.objects.filter(id=room_id).first()
        if not room:
            return '未知会话'
        if room.name:
            return room.name
        if room.type == 'ai':
            return '小迪助手'
        other_member = room.members.exclude(user_id=viewer_id).first()
        if other_member:
            return UserCacheService.get_display_name(other_member.user_id) or f'用户{str(other_member.user_id)[-4:]}'
        return '未知会话'

    @database_sync_to_async
    def get_room_avatar(self, room_id, viewer_id):
        """获取会话头像（对指定用户）"""
        room = ChatRoom.objects.filter(id=room_id).first()
        if not room:
            return ''
        if room.avatar:
            return room.avatar
        if room.type == 'ai':
            return '/static/ai-avatar.png'
        other_member = room.members.exclude(user_id=viewer_id).first()
        if other_member:
            return UserCacheService.get_avatar(other_member.user_id) or ''
        return ''

    @database_sync_to_async
    def is_user_muted(self, user_id, room_id):
        """检查指定用户在会话中是否开启免打扰"""
        member = ChatMember.objects.filter(room_id=room_id, user_id=str(user_id)).first()
        return member.is_muted if member else False

    @database_sync_to_async
    def get_room(self, room_id):
        try:
            return ChatRoom.objects.get(id=room_id)
        except ChatRoom.DoesNotExist:
            return None

    @database_sync_to_async
    def get_messages_after(self, room_id, last_msg_id):
        qs = Message.objects.filter(room_id=room_id, is_deleted=False)
        if last_msg_id:
            try:
                last_msg = Message.objects.get(id=last_msg_id)
            except Message.DoesNotExist:
                return []
            qs = qs.filter(created_at__gt=last_msg.created_at)
        qs = qs.order_by('created_at')
        return list(qs)

    @database_sync_to_async
    def save_message(self, room_id, content, msg_type, client_msg_id='', reply_to=None,
                    sender_id=None, receiver_id=None, sender_type='user',
                    is_read=False, is_deleted=False, status='sent'):
        try:
            room = ChatRoom.objects.get(id=room_id)
        except ChatRoom.DoesNotExist:
            return None

        if client_msg_id:
            existing = Message.objects.filter(
                room=room, client_msg_id=client_msg_id
            ).first()
            if existing:
                return existing

        reply_to_msg = None
        if reply_to:
            try:
                reply_to_msg = Message.objects.get(id=reply_to, room=room)
            except Message.DoesNotExist:
                reply_to_msg = None

        max_seq = Message.objects.filter(room=room).aggregate(
            max_seq=Max('seq')
        )['max_seq'] or 0

        actual_receiver_id = receiver_id
        if not actual_receiver_id and room.type in ('private', 'ai'):
            other_member = ChatMember.objects.filter(room=room).exclude(user_id=sender_id).first()
            if other_member:
                actual_receiver_id = other_member.user_id

        message = Message.objects.create(
            room=room,
            sender_id=sender_id,
            receiver_id=actual_receiver_id,
            sender_type=sender_type,
            msg_type=msg_type,
            content=content,
            seq=max_seq + 1,
            client_msg_id=client_msg_id or None,
            reply_to=reply_to_msg,
            is_read=is_read,
            is_deleted=is_deleted,
            status=status,
        )

        room.last_message_at = timezone.now()
        room.save(update_fields=['last_message_at'])

        ChatMember.objects.filter(room=room).exclude(user_id=sender_id).update(
            unread_count=F('unread_count') + 1
        )

        return message

    @database_sync_to_async
    def save_ai_message(self, room_id, ai_result):
        try:
            room = ChatRoom.objects.get(id=room_id)
        except ChatRoom.DoesNotExist:
            return None

        UserCacheService.ensure_ai_user_cache()

        content = ai_result.get('content', '')
        quick_replies = ai_result.get('quick_replies', [])

        if quick_replies:
            msg_type = 'quick_reply'
            content = json.dumps({
                'content': content,
                'options': quick_replies,
            }, ensure_ascii=False)
        else:
            msg_type = 'text'

        max_seq = Message.objects.filter(room=room).aggregate(
            max_seq=Max('seq')
        )['max_seq'] or 0

        message = Message.objects.create(
            room=room,
            sender_id='ai_bot',
            receiver_id=self.user_id,
            sender_type='ai',
            msg_type=msg_type,
            content=content,
            seq=max_seq + 1,
            status='sent',
        )

        room.last_message_at = timezone.now()
        room.save(update_fields=['last_message_at'])

        ChatMember.objects.filter(room=room).exclude(user_id=self.user_id).update(
            unread_count=F('unread_count') + 1
        )

        return message

    @database_sync_to_async
    def save_system_message(self, room_id, content):
        try:
            room = ChatRoom.objects.get(id=room_id)
        except ChatRoom.DoesNotExist:
            return None

        max_seq = Message.objects.filter(room=room).aggregate(
            max_seq=Max('seq')
        )['max_seq'] or 0

        message = Message.objects.create(
            room=room,
            sender_id='system',
            sender_type='system',
            msg_type='system',
            content=content,
            seq=max_seq + 1,
        )

        room.last_message_at = timezone.now()
        room.save(update_fields=['last_message_at'])

        return message

    @database_sync_to_async
    def format_message(self, message):
        sender_name = ''
        sender_avatar = ''

        if message.sender_type == 'ai':
            user_info = UserCacheService.get_user_info('ai_bot')
            if user_info:
                sender_name = user_info.get('display_name') or user_info.get('username') or '小迪助手'
                sender_avatar = user_info.get('avatar') or '/static/ai-avatar.png'
            else:
                sender_name = '小迪助手'
                sender_avatar = '/static/ai-avatar.png'
        elif message.sender_type == 'system':
            sender_name = '系统通知'
            sender_avatar = '/static/system-avatar.png'
        elif message.sender_id:
            sender_name = UserCacheService.get_display_name(message.sender_id)
            sender_avatar = UserCacheService.get_avatar(message.sender_id)

        return {
            'id': str(message.id),
            'room_id': str(message.room_id),
            'sender_id': message.sender_id,
            'receiver_id': message.receiver_id,
            'sender_name': sender_name,
            'sender_avatar': sender_avatar,
            'sender_type': message.sender_type,
            'msg_type': message.msg_type,
            'content': message.content,
            'is_deleted': message.is_deleted,
            'is_read': message.is_read,
            'status': message.status,
            'seq': message.seq,
            'client_msg_id': message.client_msg_id,
            'created_at': message.created_at.isoformat() if message.created_at else None,
        }

    @database_sync_to_async
    def get_total_unread(self):
        result = ChatMember.objects.filter(user_id=self.user_id).aggregate(
            total=Sum('unread_count')
        )
        return result['total'] or 0

    @database_sync_to_async
    def get_user_unread(self, user_id):
        result = ChatMember.objects.filter(user_id=user_id).aggregate(
            total=Sum('unread_count')
        )
        return result['total'] or 0

    @database_sync_to_async
    def get_other_member_ids(self, room_id):
        members = ChatMember.objects.filter(room_id=room_id).exclude(user_id=self.user_id)
        return [str(m.user_id) for m in members]

    @database_sync_to_async
    def mark_read(self, room_id):
        ChatMember.objects.filter(room_id=room_id, user_id=self.user_id).update(
            unread_count=0,
            last_read_at=timezone.now(),
        )
        msgs_to_update = Message.objects.filter(
            room_id=room_id, is_read=False
        ).exclude(
            sender_id=self.user_id
        )
        sender_ids = list(set(
            msgs_to_update.exclude(sender_id__isnull=True).values_list('sender_id', flat=True)
        ))
        msgs_to_update.update(is_read=True, status='read')
        return sender_ids

    @database_sync_to_async
    def db_recall_message(self, message_id):
        try:
            msg = Message.objects.get(id=message_id)
        except Message.DoesNotExist:
            return False, None

        user_info = UserCacheService.get_user_info(self.user_id)
        is_admin = bool(user_info and user_info.get('role') == 'admin')

        if not is_admin:
            if msg.sender_id != self.user_id:
                return False, None
            if (timezone.now() - msg.created_at).total_seconds() > 120:
                return False, None

        msg.is_deleted = True
        msg.save(update_fields=['is_deleted'])
        return True, str(msg.room_id)

    @database_sync_to_async
    def db_forward_message(self, message_id, target_room_id):
        """转发消息到目标会话"""
        try:
            msg = Message.objects.get(id=message_id)
        except Message.DoesNotExist:
            return None

        # 校验当前用户是源消息所在会话成员
        if not ChatMember.objects.filter(room_id=msg.room_id, user_id=self.user_id).exists():
            return None

        try:
            target_room = ChatRoom.objects.get(id=target_room_id)
        except ChatRoom.DoesNotExist:
            return None

        # 校验当前用户是目标会话成员
        if not ChatMember.objects.filter(room_id=target_room_id, user_id=self.user_id).exists():
            return None

        max_seq = Message.objects.filter(room=target_room).aggregate(
            max_seq=Max('seq')
        )['max_seq'] or 0

        actual_receiver_id = None
        if target_room.type in ('private', 'ai'):
            other_member = ChatMember.objects.filter(room=target_room).exclude(user_id=self.user_id).first()
            if other_member:
                actual_receiver_id = other_member.user_id

        forwarded = Message.objects.create(
            room=target_room,
            sender_id=self.user_id,
            receiver_id=actual_receiver_id,
            sender_type='user',
            msg_type=msg.msg_type,
            content=msg.content,
            seq=max_seq + 1,
            is_read=False,
            is_deleted=False,
            status='sent',
        )

        target_room.last_message_at = timezone.now()
        target_room.save(update_fields=['last_message_at'])

        ChatMember.objects.filter(room=target_room).exclude(user_id=self.user_id).update(
            unread_count=F('unread_count') + 1
        )

        return forwarded

    @database_sync_to_async
    def db_report_message(self, message_id, reason, description):
        """举报消息"""
        try:
            from apps.im_admin.models import MessageReport
        except Exception as e:
            logger.warning(f'im_admin.MessageReport 不可用: {e}')
            return False

        logger.info(f'[REPORT] 开始处理举报 message_id={message_id}, reason={reason}, description={description}')

        try:
            msg = Message.objects.get(id=message_id)
            logger.info(f'[REPORT] 找到消息 msg.id={msg.id}, room_id={msg.room_id}, sender_id={msg.sender_id}')
        except Message.DoesNotExist:
            logger.warning(f'[REPORT] 消息不存在 message_id={message_id}')
            return False

        REASON_MAP = {
            '骚扰': 'abuse',
            '色情': 'porn',
            '暴力': 'abuse',
            '违法': 'other',
            '其他': 'other',
        }
        reason_code = REASON_MAP.get(reason, 'other')
        logger.info(f'[REPORT] 原因映射: {reason} -> {reason_code}')

        report = MessageReport.objects.create(
            message_id=str(msg.id),
            room_id=str(msg.room_id),
            reporter_id=self.user_id,
            reported_user_id=msg.sender_id,
            reason=reason_code,
            description=description,
        )
        logger.info(f'[REPORT] 举报创建成功 report.id={report.id}')
        return True

    @database_sync_to_async
    def get_room_member(self, room_id):
        """获取当前用户在会话中的成员记录"""
        return ChatMember.objects.filter(room_id=room_id, user_id=self.user_id).first()

    @database_sync_to_async
    def db_update_member_field(self, member, field, value):
        """更新 ChatMember 字段"""
        setattr(member, field, value)
        member.save(update_fields=[field])

    @database_sync_to_async
    def update_room_type(self, room_id, new_type, admin_id=None):
        try:
            room = ChatRoom.objects.get(id=room_id)
            room.type = new_type
            if admin_id:
                room.assigned_admin_id = admin_id
            room.save(update_fields=['type', 'assigned_admin_id'])
        except ChatRoom.DoesNotExist:
            pass

    @database_sync_to_async
    def add_room_member(self, room_id, user_id):
        ChatMember.objects.get_or_create(room_id=room_id, user_id=user_id)

    async def check_rate_limit(self, sender_id):
        """检查消息发送频率: 10条/分钟"""
        key = f'rate_msg:{sender_id}'
        count = cache.get(key, 0)
        if count >= 10:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'data': {
                    'message': '发送过于频繁，请稍后再试',
                    'code': 'RATE_LIMIT',
                },
            }))
            return False
        cache.set(key, count + 1, 60)
        return True

    async def _error(self, message):
        """发送错误响应给客户端"""
        await self.send(text_data=json.dumps({'type': 'error', 'data': {'message': message}}))

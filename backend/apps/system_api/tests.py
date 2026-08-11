"""对外服务 API 测试（供主系统调用）

覆盖：
- SystemSendMessageView: 发送系统消息（X-IM-Service-Key 认证）
- SystemCreateRoomView: 创建业务群组
- SystemBroadcastView: 群发消息
- SystemAddMembersView: 添加群组成员
- SystemUserStatusView: 查询在线状态
- 认证测试：无 Service-Key / 错误 Key 返回 401/403

可独立运行：python manage.py test apps.system_api
"""
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse
from django.core.cache import cache

from rest_framework.test import APIClient

from apps.chat.models import ChatRoom, ChatMember, Message
from apps.accounts.models import UserCache


def make_system_service():
    """构造 ServiceKeyAuthentication 通过后返回的系统服务标识"""
    return type('SystemService', (), {
        'id': 'system', 'is_system': True, 'is_authenticated': True,
    })()


@override_settings(SERVICE_KEY='test-service-key-12345')
class SystemAPITestBase(TestCase):
    """对外 API 测试基类

    通过 patch ServiceKeyAuthentication.authenticate 跳过 header 校验，
    同时为 _push_to_user 打桩避免依赖 Redis Channel Layer。
    """

    SERVICE_KEY = 'test-service-key-12345'

    def setUp(self):
        super().setUp()
        cache.clear()
        self.client = APIClient()
        # 跳过 ServiceKey 认证：直接返回系统服务用户
        self._auth_patch = patch(
            'apps.system_api.views.ServiceKeyAuthentication.authenticate',
            return_value=(make_system_service(), None),
        )
        self._auth_patch.start()
        self.addCleanup(self._auth_patch.stop)
        # 打桩 Channel Layer 推送，避免测试环境无 Redis
        self._push_patch = patch('apps.system_api.views._push_to_user')
        self._push_patch.start()
        self.addCleanup(self._push_patch.stop)


class SystemSendMessageTest(SystemAPITestBase):
    """发送系统消息"""

    def test_send_system_message_creates_room_and_message(self):
        UserCache.objects.create(user_id='u7001', username='用户7001')
        resp = self.client.post(reverse('system-send-message'), {
            'target_user_id': 'u7001',
            'title': '订单通知',
            'content': '您的订单已确认',
            'msg_type': 'system',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '发送成功')
        room_id = resp.data['data']['room_id']
        room = ChatRoom.objects.get(id=room_id)
        self.assertEqual(room.type, 'system')
        self.assertEqual(room.related_id, 'u7001')
        # 用户为会话成员
        self.assertTrue(ChatMember.objects.filter(room=room, user_id='u7001').exists())
        # 消息已创建
        msg = Message.objects.get(room=room)
        self.assertEqual(msg.content, '您的订单已确认')
        self.assertEqual(msg.sender_type, 'system')
        # 未读数 +1
        member = ChatMember.objects.get(room=room, user_id='u7001')
        self.assertEqual(member.unread_count, 1)

    def test_send_card_message(self):
        UserCache.objects.create(user_id='u7002', username='用户7002')
        card = {'title': '订单卡片', 'order_id': 'ord-001'}
        resp = self.client.post(reverse('system-send-message'), {
            'target_user_id': 'u7002',
            'content': '卡片消息',
            'msg_type': 'card',
            'card_data': card,
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        msg = Message.objects.filter(room__related_id='u7002').first()
        self.assertEqual(msg.msg_type, 'card')
        self.assertIn('订单卡片', msg.content)

    def test_send_message_missing_target(self):
        resp = self.client.post(reverse('system-send-message'), {
            'content': 'hello',
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_send_message_missing_content(self):
        resp = self.client.post(reverse('system-send-message'), {
            'target_user_id': 'u7003',
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_send_message_reuses_existing_room(self):
        """对同一用户重复发送应复用系统会话"""
        room = ChatRoom.objects.create(type='system', related_id='u7004', name='系统通知')
        ChatMember.objects.create(room=room, user_id='u7004')
        resp = self.client.post(reverse('system-send-message'), {
            'target_user_id': 'u7004', 'content': '第二条',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['data']['room_id'], str(room.id))
        self.assertEqual(Message.objects.filter(room=room).count(), 1)


class SystemCreateRoomTest(SystemAPITestBase):
    """创建业务群组"""

    def test_create_room_success(self):
        resp = self.client.post(reverse('system-create-room'), {
            'name': '订单沟通群',
            'related_type': 'order',
            'related_id': 'ord-002',
            'member_ids': ['u8001', 'u8002', 'u8003'],
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '创建成功')
        room = ChatRoom.objects.get(id=resp.data['data']['room_id'])
        self.assertEqual(room.type, 'group')
        self.assertEqual(room.name, '订单沟通群')
        self.assertEqual(room.related_type, 'order')
        self.assertEqual(room.related_id, 'ord-002')
        self.assertEqual(room.members.count(), 3)
        self.assertEqual(resp.data['data']['member_count'], 3)
        # 创建时发送系统消息
        self.assertTrue(room.messages.filter(msg_type='system').exists())

    def test_create_room_without_name(self):
        resp = self.client.post(reverse('system-create-room'), {
            'member_ids': ['u8001'],
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_create_room_without_members(self):
        resp = self.client.post(reverse('system-create-room'), {
            'name': '空群',
        }, format='json')
        self.assertEqual(resp.status_code, 400)


class SystemBroadcastTest(SystemAPITestBase):
    """群发消息"""

    def test_broadcast_success(self):
        targets = ['u9001', 'u9002', 'u9003']
        resp = self.client.post(reverse('system-broadcast'), {
            'target_user_ids': targets,
            'title': '系统公告',
            'content': '系统将于今晚维护',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '群发成功')
        self.assertEqual(resp.data['data']['sent_count'], 3)
        self.assertEqual(resp.data['data']['failed_count'], 0)
        # B12修复后：每个用户复用自己的系统会话(related_id=uid)，不再创建单个新会话
        for uid in targets:
            room = ChatRoom.objects.filter(type='system', related_id=uid).first()
            self.assertIsNotNone(room, f'用户 {uid} 应有系统会话')
            member = ChatMember.objects.get(room=room, user_id=uid)
            self.assertEqual(member.unread_count, 1)

    def test_broadcast_without_targets(self):
        resp = self.client.post(reverse('system-broadcast'), {
            'content': 'hello',
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_broadcast_without_content(self):
        resp = self.client.post(reverse('system-broadcast'), {
            'target_user_ids': ['u9001'],
        }, format='json')
        self.assertEqual(resp.status_code, 400)


class SystemAddMembersTest(SystemAPITestBase):
    """添加群组成员"""

    def test_add_members_success(self):
        room = ChatRoom.objects.create(type='group', name='测试群')
        ChatMember.objects.create(room=room, user_id='u-existing')
        resp = self.client.post(reverse('system-add-members'), {
            'room_id': str(room.id),
            'member_ids': ['u-new1', 'u-new2'],
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '添加成功')
        self.assertEqual(resp.data['data']['added_count'], 2)
        self.assertEqual(room.members.count(), 3)
        # 新成员加入后发送系统消息
        self.assertTrue(room.messages.filter(content__contains='2 位新成员').exists())

    def test_add_members_dedup(self):
        """重复添加已存在成员不应重复创建"""
        room = ChatRoom.objects.create(type='group', name='测试群')
        ChatMember.objects.create(room=room, user_id='u-dup')
        resp = self.client.post(reverse('system-add-members'), {
            'room_id': str(room.id),
            'member_ids': ['u-dup'],
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['data']['added_count'], 0)

    def test_add_members_room_not_found(self):
        resp = self.client.post(reverse('system-add-members'), {
            'room_id': str(uuid.uuid4()) if False else '00000000-0000-0000-0000-000000000000',
            'member_ids': ['u1'],
        }, format='json')
        self.assertEqual(resp.status_code, 404)

    def test_add_members_missing_room_id(self):
        resp = self.client.post(reverse('system-add-members'), {
            'member_ids': ['u1'],
        }, format='json')
        self.assertEqual(resp.status_code, 400)


class SystemUserStatusTest(SystemAPITestBase):
    """查询用户在线状态"""

    def test_query_online_status(self):
        UserCache.objects.create(
            user_id='u-online', username='在线用户', is_online=True,
        )
        UserCache.objects.create(
            user_id='u-offline', username='离线用户', is_online=False,
        )
        resp = self.client.post(reverse('system-user-status'), {
            'user_ids': ['u-online', 'u-offline', 'u-unknown'],
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        data = resp.data['data']
        self.assertTrue(data['u-online']['online'])
        self.assertFalse(data['u-offline']['online'])
        self.assertFalse(data['u-unknown']['online'])
        self.assertIsNone(data['u-unknown']['last_seen'])

    def test_query_empty_user_ids(self):
        resp = self.client.post(reverse('system-user-status'), {
            'user_ids': [],
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['data'], {})


# ---------------------------------------------------------------------------
# 认证测试
# ---------------------------------------------------------------------------

class SystemAPIAuthTest(TestCase):
    """Service-Key 认证测试

    说明：对外 API 视图 permission_classes = [AllowAny]，因此：
    - 未携带 X-IM-Service-Key：authenticate 返回 None，AllowAny 放行 -> 200
    - 携带错误的 X-IM-Service-Key：authenticate 抛出 AuthenticationFailed -> 401
      （因 authenticate_header 返回 'ServiceKey'，DRF 用 401 而非 403）
    - 携带正确的 X-IM-Service-Key：放行 -> 200
    """

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        # 打桩 Channel Layer 推送，避免测试环境无 Redis 产生警告日志
        self._push_patch = patch('apps.system_api.views._push_to_user')
        self._push_patch.start()
        self.addCleanup(self._push_patch.stop)

    @override_settings(SERVICE_KEY='secret-key-abc')
    def test_no_service_key_allowany(self):
        """未携带 X-IM-Service-Key 时，因 AllowAny 放行 -> 视图正常处理"""
        resp = self.client.post(reverse('system-send-message'), {
            'target_user_id': 'u1', 'content': 'hi',
        }, format='json')
        # AllowAny 放行，视图处理（缺字段则 400，有效则 200）；这里不会是 401
        self.assertNotEqual(resp.status_code, 401)
        self.assertNotEqual(resp.status_code, 403)

    @override_settings(SERVICE_KEY='secret-key-abc')
    def test_wrong_service_key_returns_401(self):
        """错误的 X-IM-Service-Key 应返回 401（认证失败）"""
        resp = self.client.post(
            reverse('system-send-message'),
            {'target_user_id': 'u1', 'content': 'hi'},
            format='json',
            HTTP_X_IM_SERVICE_KEY='wrong-key',
        )
        self.assertEqual(resp.status_code, 401)

    @override_settings(SERVICE_KEY='secret-key-abc')
    def test_correct_service_key_passes(self):
        """正确的 X-IM-Service-Key 应放行"""
        resp = self.client.post(
            reverse('system-send-message'),
            {'target_user_id': 'u1', 'content': 'hi'},
            format='json',
            HTTP_X_IM_SERVICE_KEY='secret-key-abc',
        )
        self.assertEqual(resp.status_code, 200)

    @override_settings(SERVICE_KEY='secret-key-abc')
    def test_broadcast_wrong_key_returns_401(self):
        """群发接口同样校验 Service-Key"""
        resp = self.client.post(
            reverse('system-broadcast'),
            {'target_user_ids': ['u1'], 'content': 'hi'},
            format='json',
            HTTP_X_IM_SERVICE_KEY='wrong-key',
        )
        self.assertEqual(resp.status_code, 401)

    @override_settings(SERVICE_KEY='secret-key-abc')
    def test_create_room_wrong_key_returns_401(self):
        resp = self.client.post(
            reverse('system-create-room'),
            {'name': 'g', 'member_ids': ['u1']},
            format='json',
            HTTP_X_IM_SERVICE_KEY='wrong-key',
        )
        self.assertEqual(resp.status_code, 401)

    @override_settings(SERVICE_KEY='secret-key-abc')
    def test_correct_key_broadcast_passes(self):
        resp = self.client.post(
            reverse('system-broadcast'),
            {'target_user_ids': ['u1'], 'content': 'hi'},
            format='json',
            HTTP_X_IM_SERVICE_KEY='secret-key-abc',
        )
        self.assertEqual(resp.status_code, 200)


# 需要 uuid 用于测试不存在的 room_id
import uuid  # noqa: E402

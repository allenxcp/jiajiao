"""聊天核心功能测试

覆盖 ChatRoom/ChatMember/Message/Contact/FriendRequest 模型与会话/消息/
联系人/拉黑/删除好友/未读数/文件上传等 REST 接口。

使用 DRF APIClient 模拟认证：通过 MockIMUser + force_authenticate 跳过
JWTViaMainSystemAuthentication（避免调用主系统 API）。所有测试方法以
test_ 开头，可独立运行：python manage.py test apps.chat
"""
import io
import uuid
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile

from rest_framework.test import APIClient

from apps.chat.models import ChatRoom, ChatMember, Message, Contact, FriendRequest
from apps.accounts.models import UserCache


# ---------------------------------------------------------------------------
# 测试辅助工具
# ---------------------------------------------------------------------------

def make_mock_user(user_id='u1001', role='student', username='测试用户'):
    """构造一个带 is_authenticated=True 的内存用户对象，供 force_authenticate 使用"""
    return type('MockIMUser', (), {
        'id': str(user_id),
        'user_id': str(user_id),
        'role': role,
        'username': username,
        'avatar': '/avatar/test.png',
        'is_authenticated': True,
    })()


def create_user_cache(user_id='u1001', role='student', username='测试用户',
                      avatar='/avatar/test.png', is_online=False):
    """创建/更新 UserCache 记录，避免序列化器触发主系统调用"""
    return UserCache.objects.update_or_create(
        user_id=str(user_id),
        defaults={
            'username': username,
            'phone': '13800000000',
            'role': role,
            'avatar': avatar,
            'is_online': is_online,
        },
    )[0]


class BaseChatAPITestCase(TestCase):
    """聊天 API 测试基类

    - 提供 APIClient
    - 默认创建并认证一个普通学生用户
    - 清空 Redis 缓存避免跨用例污染
    - patch 掉 UserCacheService.get_user_info 避免任何主系统调用
    """

    USER_ID = 'u1001'

    def setUp(self):
        super().setUp()
        cache.clear()
        self.client = APIClient()
        self.user = make_mock_user(self.USER_ID)
        create_user_cache(self.USER_ID)
        self.client.force_authenticate(user=self.user)
        # 主系统信息一律走本地 UserCache，避免真实 HTTP 调用
        self._user_info_patch = patch(
            'apps.accounts.services.UserCacheService.get_user_info',
            side_effect=self._fake_get_user_info,
        )
        self._user_info_patch.start()
        self.addCleanup(self._user_info_patch.stop)

    @staticmethod
    def _fake_get_user_info(user_id, token=None):
        user_id = str(user_id)
        try:
            uc = UserCache.objects.get(user_id=user_id)
            return {
                'id': uc.user_id,
                'username': uc.username,
                'phone': uc.phone,
                'role': uc.role,
                'avatar': uc.avatar,
                'is_online': uc.is_online,
            }
        except UserCache.DoesNotExist:
            return None


# ---------------------------------------------------------------------------
# 模型测试
# ---------------------------------------------------------------------------

class ChatModelTest(TestCase):
    """聊天模型创建与字段默认值测试"""

    def test_create_chat_room_private(self):
        room = ChatRoom.objects.create(type='private')
        self.assertEqual(room.type, 'private')
        self.assertTrue(room.is_active)
        self.assertIsNone(room.name)
        self.assertIsNotNone(room.id)
        self.assertIsNotNone(room.created_at)

    def test_create_chat_room_group_with_business(self):
        room = ChatRoom.objects.create(
            type='group', name='物理辅导群',
            related_type='demand', related_id='demand-001',
        )
        self.assertEqual(room.type, 'group')
        self.assertEqual(room.name, '物理辅导群')
        self.assertEqual(room.related_type, 'demand')
        self.assertEqual(room.related_id, 'demand-001')

    def test_chat_member_unique_together(self):
        room = ChatRoom.objects.create(type='private')
        ChatMember.objects.create(room=room, user_id='u1')
        with self.assertRaises(Exception):
            ChatMember.objects.create(room=room, user_id='u1')

    def test_chat_member_defaults(self):
        room = ChatRoom.objects.create(type='private')
        member = ChatMember.objects.create(room=room, user_id='u1')
        self.assertEqual(member.role, 'member')
        self.assertEqual(member.unread_count, 0)
        self.assertFalse(member.is_muted)
        self.assertIsNone(member.last_read_at)

    def test_message_creation_and_ordering(self):
        room = ChatRoom.objects.create(type='private')
        m1 = Message.objects.create(room=room, content='hello', sender_id='u1')
        m2 = Message.objects.create(room=room, content='world', sender_id='u2')
        # ordering = ['-created_at']
        ordered = list(Message.objects.filter(room=room))
        self.assertEqual(ordered[0], m2)
        self.assertEqual(ordered[1], m1)
        self.assertEqual(m1.msg_type, 'text')
        self.assertEqual(m1.sender_type, 'user')
        self.assertFalse(m1.is_deleted)

    def test_contact_defaults(self):
        Contact.objects.create(user_id='u1', target_user_id='u2')
        c = Contact.objects.get(user_id='u1', target_user_id='u2')
        self.assertEqual(c.relation_type, 'stranger')
        self.assertFalse(c.is_pinned)
        self.assertTrue(c.allow_temporary)

    def test_friend_request_defaults(self):
        FriendRequest.objects.create(from_user_id='u1', to_user_id='u2')
        fr = FriendRequest.objects.get(from_user_id='u1', to_user_id='u2')
        self.assertEqual(fr.status, 'pending')
        self.assertIsNone(fr.handled_at)


# ---------------------------------------------------------------------------
# 会话视图测试
# ---------------------------------------------------------------------------

class RoomViewTest(BaseChatAPITestCase):
    """会话列表 / 创建私聊 / 创建群聊 / 创建 AI 会话"""

    def test_get_room_list(self):
        room = ChatRoom.objects.create(type='private')
        ChatMember.objects.create(room=room, user_id=self.USER_ID)
        url = reverse('room-list')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['code'], 0)
        self.assertEqual(resp.data['data']['total'], 1)
        self.assertEqual(resp.data['data']['results'][0]['id'], str(room.id))

    def test_get_room_list_only_own_rooms(self):
        """只返回当前用户加入的会话"""
        room_mine = ChatRoom.objects.create(type='private')
        ChatMember.objects.create(room=room_mine, user_id=self.USER_ID)
        room_other = ChatRoom.objects.create(type='private')
        ChatMember.objects.create(room=room_other, user_id='u-other')
        resp = self.client.get(reverse('room-list'))
        self.assertEqual(resp.data['data']['total'], 1)

    def test_create_private_room(self):
        target = 'u2001'
        create_user_cache(target, username='对方用户')
        resp = self.client.post(reverse('room-list'), {
            'type': 'private', 'target_user_id': target,
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['code'], 0)
        self.assertEqual(resp.data['message'], '创建成功')
        room_id = resp.data['data']['id']
        room = ChatRoom.objects.get(id=room_id)
        self.assertEqual(room.type, 'private')
        member_ids = set(room.members.values_list('user_id', flat=True))
        self.assertEqual(member_ids, {self.USER_ID, target})
        # 同时创建 temporary Contact
        c = Contact.objects.get(user_id=self.USER_ID, target_user_id=target)
        self.assertEqual(c.relation_type, 'temporary')

    def test_create_private_room_blocked_returns_error(self):
        target = 'u2002'
        create_user_cache(target)
        # 对方拉黑了我
        Contact.objects.create(
            user_id=target, target_user_id=self.USER_ID, relation_type='blocked',
        )
        resp = self.client.post(reverse('room-list'), {
            'type': 'private', 'target_user_id': target,
        }, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertNotEqual(resp.data['code'], 0)

    def test_create_private_room_with_self(self):
        resp = self.client.post(reverse('room-list'), {
            'type': 'private', 'target_user_id': self.USER_ID,
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_create_private_room_existing(self):
        target = 'u2003'
        create_user_cache(target)
        room = ChatRoom.objects.create(type='private')
        ChatMember.objects.create(room=room, user_id=self.USER_ID)
        ChatMember.objects.create(room=room, user_id=target)
        resp = self.client.post(reverse('room-list'), {
            'type': 'private', 'target_user_id': target,
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '会话已存在')
        self.assertEqual(resp.data['data']['id'], str(room.id))

    def test_create_group_room(self):
        member2 = 'u3001'
        create_user_cache(member2, username='成员2')
        resp = self.client.post(reverse('room-list'), {
            'type': 'group',
            'name': '数学辅导群',
            'member_ids': [member2],  # 创建者会被自动追加
            'related_type': 'demand',
            'related_id': 'd-001',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '创建成功')
        room = ChatRoom.objects.get(id=resp.data['data']['id'])
        self.assertEqual(room.type, 'group')
        self.assertEqual(room.name, '数学辅导群')
        member_ids = set(room.members.values_list('user_id', flat=True))
        self.assertEqual(member_ids, {self.USER_ID, member2})
        # 创建时发送一条系统消息
        self.assertTrue(room.messages.filter(msg_type='system').exists())

    def test_create_group_room_without_name(self):
        resp = self.client.post(reverse('room-list'), {
            'type': 'group', 'member_ids': ['u3002'],
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_create_ai_room(self):
        resp = self.client.post(reverse('room-list'), {'type': 'ai'}, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '创建成功')
        room = ChatRoom.objects.get(id=resp.data['data']['id'])
        self.assertEqual(room.type, 'ai')
        self.assertEqual(room.members.filter(user_id=self.USER_ID).count(), 1)
        # 创建时发送一条 quick_reply 欢迎消息
        welcome = room.messages.first()
        self.assertIsNotNone(welcome)
        self.assertEqual(welcome.sender_type, 'ai')
        self.assertEqual(welcome.msg_type, 'quick_reply')

    def test_create_ai_room_existing(self):
        """重复创建 AI 会话应返回已存在的会话"""
        room = ChatRoom.objects.create(type='ai', name='小迪助手')
        ChatMember.objects.create(room=room, user_id=self.USER_ID)
        resp = self.client.post(reverse('room-list'), {'type': 'ai'}, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '会话已存在')
        self.assertEqual(resp.data['data']['id'], str(room.id))

    def test_create_room_invalid_type(self):
        resp = self.client.post(reverse('room-list'), {'type': 'unknown'}, format='json')
        self.assertEqual(resp.status_code, 400)


# ---------------------------------------------------------------------------
# 消息视图测试
# ---------------------------------------------------------------------------

class MessageViewTest(BaseChatAPITestCase):
    """获取历史消息(分页) / 标记已读"""

    def setUp(self):
        super().setUp()
        self.room = ChatRoom.objects.create(type='private')
        ChatMember.objects.create(
            room=self.room, user_id=self.USER_ID, unread_count=5,
        )

    def test_get_messages_pagination(self):
        for i in range(25):
            Message.objects.create(room=self.room, content=f'消息{i}', sender_id='u-other')
        url = reverse('message-list', args=[self.room.id])
        resp = self.client.get(url, {'page': 1, 'page_size': 10})
        self.assertEqual(resp.status_code, 200)
        data = resp.data['data']
        self.assertEqual(data['total'], 25)
        self.assertEqual(len(data['results']), 10)
        self.assertEqual(data['page'], 1)
        self.assertTrue(data['has_next'])

    def test_get_messages_page2(self):
        for i in range(15):
            Message.objects.create(room=self.room, content=f'消息{i}', sender_id='u-other')
        url = reverse('message-list', args=[self.room.id])
        resp = self.client.get(url, {'page': 2, 'page_size': 10})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data['data']['results']), 5)

    def test_get_messages_not_member(self):
        other_room = ChatRoom.objects.create(type='private')
        # 当前用户不是该会话成员
        url = reverse('message-list', args=[other_room.id])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 404)

    def test_mark_room_read(self):
        url = reverse('room-read', args=[self.room.id])
        resp = self.client.put(url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '已标记已读')
        member = ChatMember.objects.get(room=self.room, user_id=self.USER_ID)
        self.assertEqual(member.unread_count, 0)
        self.assertIsNotNone(member.last_read_at)
        # 响应中返回总未读数
        self.assertIn('unread_count', resp.data['data'])

    def test_mark_read_not_member(self):
        other_room = ChatRoom.objects.create(type='private')
        url = reverse('room-read', args=[other_room.id])
        resp = self.client.put(url)
        self.assertEqual(resp.status_code, 404)


# ---------------------------------------------------------------------------
# 联系人视图测试
# ---------------------------------------------------------------------------

class ContactViewTest(BaseChatAPITestCase):
    """联系人列表 / 发送好友请求 / 接受 / 拒绝 / 设置备注名"""

    TARGET = 'u4001'

    def setUp(self):
        super().setUp()
        create_user_cache(self.TARGET, username='目标用户')

    def test_get_contact_list(self):
        Contact.objects.create(
            user_id=self.USER_ID, target_user_id=self.TARGET,
            relation_type='friend', remark='小明',
        )
        Contact.objects.create(
            user_id=self.USER_ID, target_user_id='u4002',
            relation_type='temporary',
        )
        resp = self.client.get(reverse('contact-list'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['data']['total'], 2)

    def test_get_contact_list_filter_by_type(self):
        Contact.objects.create(
            user_id=self.USER_ID, target_user_id=self.TARGET, relation_type='friend',
        )
        Contact.objects.create(
            user_id=self.USER_ID, target_user_id='u4002', relation_type='temporary',
        )
        resp = self.client.get(reverse('contact-list'), {'type': 'friend'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['data']['total'], 1)
        self.assertEqual(resp.data['data']['results'][0]['target_user_id'], self.TARGET)

    def test_get_contact_list_keyword(self):
        Contact.objects.create(
            user_id=self.USER_ID, target_user_id=self.TARGET,
            relation_type='friend', remark='小明老师',
        )
        resp = self.client.get(reverse('contact-list'), {'keyword': '小明'})
        self.assertEqual(resp.data['data']['total'], 1)

    def test_send_friend_request(self):
        resp = self.client.post(reverse('friend-request-list'), {
            'target_user_id': self.TARGET,
            'message': '我是你的同学',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '好友请求已发送')
        fr = FriendRequest.objects.get(from_user_id=self.USER_ID, to_user_id=self.TARGET)
        self.assertEqual(fr.status, 'pending')
        self.assertEqual(fr.message, '我是你的同学')

    def test_send_friend_request_to_self(self):
        resp = self.client.post(reverse('friend-request-list'), {
            'target_user_id': self.USER_ID,
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_send_friend_request_already_friend(self):
        Contact.objects.create(
            user_id=self.USER_ID, target_user_id=self.TARGET, relation_type='friend',
        )
        resp = self.client.post(reverse('friend-request-list'), {
            'target_user_id': self.TARGET,
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_send_friend_request_blocked(self):
        Contact.objects.create(
            user_id=self.TARGET, target_user_id=self.USER_ID, relation_type='blocked',
        )
        resp = self.client.post(reverse('friend-request-list'), {
            'target_user_id': self.TARGET,
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_send_friend_request_duplicate(self):
        FriendRequest.objects.create(
            from_user_id=self.USER_ID, to_user_id=self.TARGET, status='pending',
        )
        resp = self.client.post(reverse('friend-request-list'), {
            'target_user_id': self.TARGET,
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_accept_friend_request(self):
        fr = FriendRequest.objects.create(
            from_user_id=self.TARGET, to_user_id=self.USER_ID, status='pending',
        )
        resp = self.client.put(
            reverse('friend-request-detail', args=[fr.id]),
            {'action': 'accept'}, format='json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['data']['status'], 'accepted')
        fr.refresh_from_db()
        self.assertEqual(fr.status, 'accepted')
        self.assertIsNotNone(fr.handled_at)
        # 双方 Contact 升级为 friend
        c1 = Contact.objects.get(user_id=self.USER_ID, target_user_id=self.TARGET)
        c2 = Contact.objects.get(user_id=self.TARGET, target_user_id=self.USER_ID)
        self.assertEqual(c1.relation_type, 'friend')
        self.assertEqual(c2.relation_type, 'friend')

    def test_reject_friend_request(self):
        fr = FriendRequest.objects.create(
            from_user_id=self.TARGET, to_user_id=self.USER_ID, status='pending',
        )
        resp = self.client.put(
            reverse('friend-request-detail', args=[fr.id]),
            {'action': 'reject'}, format='json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['data']['status'], 'rejected')
        fr.refresh_from_db()
        self.assertEqual(fr.status, 'rejected')

    def test_accept_friend_request_already_handled(self):
        fr = FriendRequest.objects.create(
            from_user_id=self.TARGET, to_user_id=self.USER_ID, status='accepted',
        )
        resp = self.client.put(
            reverse('friend-request-detail', args=[fr.id]),
            {'action': 'accept'}, format='json',
        )
        self.assertEqual(resp.status_code, 400)

    def test_accept_friend_request_not_for_me(self):
        """只能处理发给自己的好友请求"""
        fr = FriendRequest.objects.create(
            from_user_id=self.USER_ID, to_user_id=self.TARGET, status='pending',
        )
        resp = self.client.put(
            reverse('friend-request-detail', args=[fr.id]),
            {'action': 'accept'}, format='json',
        )
        self.assertEqual(resp.status_code, 404)

    def test_set_remark(self):
        Contact.objects.create(
            user_id=self.USER_ID, target_user_id=self.TARGET, relation_type='friend',
        )
        resp = self.client.put(
            reverse('contact-detail', args=[self.TARGET]),
            {'remark': '物理老师'}, format='json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '更新成功')
        c = Contact.objects.get(user_id=self.USER_ID, target_user_id=self.TARGET)
        self.assertEqual(c.remark, '物理老师')

    def test_set_remark_creates_contact_if_absent(self):
        """设置备注时若 Contact 不存在会自动创建（temporary）"""
        resp = self.client.put(
            reverse('contact-detail', args=[self.TARGET]),
            {'remark': '备注'}, format='json',
        )
        self.assertEqual(resp.status_code, 200)
        c = Contact.objects.get(user_id=self.USER_ID, target_user_id=self.TARGET)
        self.assertEqual(c.relation_type, 'temporary')
        self.assertEqual(c.remark, '备注')


# ---------------------------------------------------------------------------
# 拉黑视图测试
# ---------------------------------------------------------------------------

class BlockViewTest(BaseChatAPITestCase):
    """拉黑 / 取消拉黑（验证恢复状态）"""

    TARGET = 'u5001'

    def setUp(self):
        super().setUp()
        create_user_cache(self.TARGET, username='拉黑目标')

    def test_block_user(self):
        resp = self.client.post(reverse('contact-block', args=[self.TARGET]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '已拉黑')
        c = Contact.objects.get(user_id=self.USER_ID, target_user_id=self.TARGET)
        self.assertEqual(c.relation_type, 'blocked')

    def test_block_then_unblock_restores_temporary(self):
        """拉黑后取消拉黑，对方未将自己加为好友 -> 恢复为 temporary"""
        Contact.objects.create(
            user_id=self.USER_ID, target_user_id=self.TARGET, relation_type='temporary',
        )
        # 拉黑
        self.client.post(reverse('contact-block', args=[self.TARGET]))
        c = Contact.objects.get(user_id=self.USER_ID, target_user_id=self.TARGET)
        self.assertEqual(c.relation_type, 'blocked')
        # 取消拉黑
        resp = self.client.delete(reverse('contact-block', args=[self.TARGET]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '已取消拉黑')
        c.refresh_from_db()
        self.assertEqual(c.relation_type, 'temporary')

    def test_unblock_restores_friend_if_reverse_friend(self):
        """对方已将自己加为好友，取消拉黑后恢复为 friend"""
        Contact.objects.create(
            user_id=self.TARGET, target_user_id=self.USER_ID, relation_type='friend',
        )
        c = Contact.objects.create(
            user_id=self.USER_ID, target_user_id=self.TARGET, relation_type='blocked',
        )
        resp = self.client.delete(reverse('contact-block', args=[self.TARGET]))
        self.assertEqual(resp.status_code, 200)
        c.refresh_from_db()
        self.assertEqual(c.relation_type, 'friend')

    def test_unblock_nonexistent_contact(self):
        """对不存在的联系人取消拉黑不报错"""
        resp = self.client.delete(reverse('contact-block', args=['u-not-exist']))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '已取消拉黑')


# ---------------------------------------------------------------------------
# 删除好友测试
# ---------------------------------------------------------------------------

class FriendDeleteViewTest(BaseChatAPITestCase):
    """删除好友（验证降级为 temporary）"""

    TARGET = 'u6001'

    def test_delete_friend_downgrade_to_temporary(self):
        Contact.objects.create(
            user_id=self.USER_ID, target_user_id=self.TARGET, relation_type='friend',
        )
        Contact.objects.create(
            user_id=self.TARGET, target_user_id=self.USER_ID, relation_type='friend',
        )
        resp = self.client.delete(reverse('friend-delete', args=[self.TARGET]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '好友关系已解除')
        c1 = Contact.objects.get(user_id=self.USER_ID, target_user_id=self.TARGET)
        c2 = Contact.objects.get(user_id=self.TARGET, target_user_id=self.USER_ID)
        self.assertEqual(c1.relation_type, 'temporary')
        self.assertEqual(c2.relation_type, 'temporary')

    def test_delete_friend_non_friend_no_effect(self):
        """非好友关系删除不应升级为 temporary"""
        Contact.objects.create(
            user_id=self.USER_ID, target_user_id=self.TARGET, relation_type='blocked',
        )
        self.client.delete(reverse('friend-delete', args=[self.TARGET]))
        c = Contact.objects.get(user_id=self.USER_ID, target_user_id=self.TARGET)
        self.assertEqual(c.relation_type, 'blocked')


# ---------------------------------------------------------------------------
# 未读数测试
# ---------------------------------------------------------------------------

class UnreadCountViewTest(BaseChatAPITestCase):
    """获取未读数"""

    def test_get_unread_count(self):
        room1 = ChatRoom.objects.create(type='private')
        ChatMember.objects.create(room=room1, user_id=self.USER_ID, unread_count=3)
        room2 = ChatRoom.objects.create(type='group')
        ChatMember.objects.create(room=room2, user_id=self.USER_ID, unread_count=5)
        resp = self.client.get(reverse('unread-count'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['data']['total'], 8)

    def test_get_unread_count_zero(self):
        resp = self.client.get(reverse('unread-count'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['data']['total'], 0)


# ---------------------------------------------------------------------------
# 文件上传测试
# ---------------------------------------------------------------------------

class FileUploadViewTest(BaseChatAPITestCase):
    """文件上传"""

    def test_upload_image_success(self):
        img = SimpleUploadedFile(
            'test.png', b'\x89PNG\r\n\x1a\n' + b'0' * 100, content_type='image/png',
        )
        resp = self.client.post(reverse('file-upload'), {'file': img, 'type': 'image'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '上传成功')
        self.assertIn('url', resp.data['data'])
        self.assertEqual(resp.data['data']['type'], 'image')
        self.assertTrue(resp.data['data']['url'].startswith('/media/chat/'))
        self.assertTrue(resp.data['data']['url'].endswith('.png'))

    def test_upload_without_file(self):
        resp = self.client.post(reverse('file-upload'), {'type': 'file'})
        self.assertEqual(resp.status_code, 400)

    def test_upload_unsupported_ext(self):
        f = SimpleUploadedFile('hack.exe', b'0' * 100, content_type='application/octet-stream')
        resp = self.client.post(reverse('file-upload'), {'file': f, 'type': 'file'})
        self.assertEqual(resp.status_code, 400)

    def test_upload_file_too_large(self):
        """超过 file 类型 20MB 限制"""
        big = SimpleUploadedFile(
            'big.pdf', b'0' * (21 * 1024 * 1024), content_type='application/pdf',
        )
        resp = self.client.post(reverse('file-upload'), {'file': big, 'type': 'file'})
        self.assertEqual(resp.status_code, 400)

    def test_upload_txt_file(self):
        f = SimpleUploadedFile('note.txt', b'hello world', content_type='text/plain')
        resp = self.client.post(reverse('file-upload'), {'file': f, 'type': 'file'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['data']['ext'], 'txt')

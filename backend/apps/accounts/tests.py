"""认证与用户缓存测试

覆盖：
- UserCache 模型字段与默认值
- UserCacheService.get_user_info: 缓存命中 / DB 命中 / 调用主系统 API（mock）
- UserCacheService.update_online_status

可独立运行：python manage.py test apps.accounts
"""
from datetime import timedelta
from unittest.mock import patch, MagicMock

from django.test import TestCase
from django.core.cache import cache
from django.utils import timezone

from apps.accounts.models import UserCache
from apps.accounts.services import UserCacheService


# ---------------------------------------------------------------------------
# 模型测试
# ---------------------------------------------------------------------------

class UserCacheModelTest(TestCase):
    """UserCache 模型"""

    def test_create_user_cache(self):
        uc = UserCache.objects.create(
            user_id='u1001', username='张三',
            phone='13800000001', role='student',
            avatar='/avatar/u1001.png', is_online=True,
        )
        self.assertEqual(uc.user_id, 'u1001')
        self.assertEqual(uc.username, '张三')
        self.assertEqual(uc.role, 'student')
        self.assertTrue(uc.is_online)
        self.assertIsNotNone(uc.updated_at)
        self.assertIsNone(uc.last_seen_at)

    def test_user_cache_defaults(self):
        uc = UserCache.objects.create(user_id='u1002')
        self.assertEqual(uc.role, 'student')
        self.assertFalse(uc.is_online)
        self.assertIsNone(uc.username)
        self.assertIsNone(uc.phone)
        self.assertIsNone(uc.avatar)
        self.assertIsNone(uc.last_seen_at)

    def test_user_id_is_primary_key(self):
        """user_id 是主键，重复插入应触发唯一约束"""
        UserCache.objects.create(user_id='u1003')
        with self.assertRaises(Exception):
            UserCache.objects.create(user_id='u1003')

    def test_str_fields(self):
        uc = UserCache.objects.create(user_id='u1004', username='李四', role='teacher')
        self.assertEqual(uc.role, 'teacher')
        self.assertEqual(uc.username, '李四')

    def test_update_online_status_field(self):
        uc = UserCache.objects.create(user_id='u1005', is_online=True)
        uc.is_online = False
        uc.last_seen_at = timezone.now()
        uc.save()
        uc.refresh_from_db()
        self.assertFalse(uc.is_online)
        self.assertIsNotNone(uc.last_seen_at)


# ---------------------------------------------------------------------------
# 服务测试
# ---------------------------------------------------------------------------

class UserCacheServiceTest(TestCase):
    """UserCacheService 行为测试"""

    def setUp(self):
        cache.clear()

    def test_get_user_info_from_cache(self):
        """Redis 缓存命中时不查 DB 也不调主系统"""
        user_info = {
            'id': 'u2001', 'username': '缓存用户', 'role': 'student',
            'avatar': '/a.png', 'is_online': True,
        }
        cache.set('user_info:u2001', user_info, 3600)
        # 即使 DB 无记录、主系统不可达也应返回缓存数据
        with patch('apps.accounts.services.MainSystemClient') as mc:
            result = UserCacheService.get_user_info('u2001')
            mc.get_user_info.assert_not_called()
        self.assertEqual(result['username'], '缓存用户')

    def test_get_user_info_from_db(self):
        """无 Redis 缓存但 DB 有记录 -> 返回 DB 数据并回填缓存"""
        UserCache.objects.create(
            user_id='u2002', username='DB用户', role='teacher',
            avatar='/db.png', is_online=False, phone='13900000000',
        )
        with patch('apps.accounts.services.MainSystemClient') as mc:
            result = UserCacheService.get_user_info('u2002')
            mc.get_user_info.assert_not_called()
        self.assertEqual(result['username'], 'DB用户')
        self.assertEqual(result['role'], 'teacher')
        # 缓存被回填
        self.assertIsNotNone(cache.get('user_info:u2002'))

    def test_get_user_info_calls_main_system(self):
        """DB 未命中且无 token -> 调用 MainSystemClient.get_user_info"""
        remote_info = {
            'id': 'u2003', 'username': '远程用户', 'role': 'student',
            'avatar': '/remote.png',
        }
        with patch(
            'apps.accounts.services.MainSystemClient.get_user_info',
            return_value=remote_info,
        ) as mock_get:
            result = UserCacheService.get_user_info('u2003')
            mock_get.assert_called_once_with('u2003')
        self.assertEqual(result['username'], '远程用户')
        # 主系统返回的数据应写入 DB 缓存
        self.assertTrue(UserCache.objects.filter(user_id='u2003').exists())
        uc = UserCache.objects.get(user_id='u2003')
        self.assertEqual(uc.username, '远程用户')

    def test_get_user_info_with_token_calls_verify(self):
        """携带 token 时应调用 verify_token 而非 get_user_info"""
        remote_info = {'id': 'u2004', 'username': 'Token用户', 'role': 'student'}
        with patch(
            'apps.accounts.services.MainSystemClient.verify_token',
            return_value=remote_info,
        ) as mock_verify:
            with patch(
                'apps.accounts.services.MainSystemClient.get_user_info',
            ) as mock_get:
                result = UserCacheService.get_user_info('u2004', token='abc')
                mock_verify.assert_called_once_with('abc')
                mock_get.assert_not_called()
        self.assertEqual(result['username'], 'Token用户')

    def test_get_user_info_none_when_main_system_fails(self):
        """主系统返回 None 时应返回 None"""
        with patch(
            'apps.accounts.services.MainSystemClient.get_user_info',
            return_value=None,
        ):
            result = UserCacheService.get_user_info('u-unknown')
        self.assertIsNone(result)

    def test_update_online_status_online(self):
        UserCache.objects.create(user_id='u2005', is_online=False)
        UserCacheService.update_online_status('u2005', True)
        uc = UserCache.objects.get(user_id='u2005')
        self.assertTrue(uc.is_online)
        # 上线不更新 last_seen_at
        self.assertIsNone(uc.last_seen_at)
        # 缓存被清除
        self.assertIsNone(cache.get('user_info:u2005'))

    def test_update_online_status_offline_sets_last_seen(self):
        uc = UserCache.objects.create(user_id='u2006', is_online=True)
        before = timezone.now()
        UserCacheService.update_online_status('u2006', False)
        uc.refresh_from_db()
        self.assertFalse(uc.is_online)
        self.assertIsNotNone(uc.last_seen_at)
        self.assertGreaterEqual(uc.last_seen_at, before - timedelta(seconds=1))

    def test_update_online_status_nonexistent_user_no_create(self):
        """对不存在用户更新状态不应创建记录"""
        UserCacheService.update_online_status('u-not-exist', True)
        self.assertFalse(UserCache.objects.filter(user_id='u-not-exist').exists())

    def test_get_display_name_from_cache(self):
        UserCache.objects.create(user_id='u2007', username='显示名用户')
        name = UserCacheService.get_display_name('u2007')
        self.assertEqual(name, '显示名用户')

    def test_get_display_name_fallback(self):
        """无任何信息时返回 用户+后四位"""
        with patch(
            'apps.accounts.services.MainSystemClient.get_user_info',
            return_value=None,
        ):
            name = UserCacheService.get_display_name('u-abcd-1234')
        self.assertEqual(name, '用户1234')

    def test_get_avatar_returns_empty_when_no_info(self):
        with patch(
            'apps.accounts.services.MainSystemClient.get_user_info',
            return_value=None,
        ):
            self.assertEqual(UserCacheService.get_avatar('u-no-info'), '')

    def test_get_online_admins(self):
        UserCache.objects.create(user_id='admin1', role='admin', is_online=True, username='管理员1')
        UserCache.objects.create(user_id='admin2', role='admin', is_online=False, username='管理员2')
        UserCache.objects.create(user_id='admin3', role='admin', is_online=True, username='管理员3')
        UserCache.objects.create(user_id='stu1', role='student', is_online=True, username='学生')
        admins = UserCacheService.get_online_admins()
        admin_ids = {a['user_id'] for a in admins}
        self.assertEqual(admin_ids, {'admin1', 'admin3'})

    def test_cache_ttl_is_set(self):
        """DB 命中后应按 CACHE_TTL 回填缓存"""
        UserCache.objects.create(user_id='u2008', username='TTL用户')
        UserCacheService.get_user_info('u2008')
        self.assertIsNotNone(cache.get('user_info:u2008'))

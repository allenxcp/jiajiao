"""
用户认证模块单元测试
覆盖：短信验证码登录、发送验证码、管理员登录、冻结用户拦截、已删除接口不可访问

运行方式：
  cd backend
  python manage.py test tests.test_auth --verbosity=2
"""
from django.test import TestCase
from rest_framework.test import APIClient
from django.core.cache import cache
from apps.users.models import User


class SMSLoginTestCase(TestCase):
    """短信验证码登录测试"""

    def setUp(self):
        self.client = APIClient()
        cache.clear()

    def test_sms_login_new_user_auto_register(self):
        """新手机号登录 → 自动注册，返回token和is_new=True"""
        resp = self.client.post('/api/v1/auth/sms-login/', {
            'phone': '13900000001',
            'code': '123455',
            'role': 'student',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()['data']
        self.assertIn('token', data)
        self.assertIn('refresh_token', data)
        self.assertTrue(data['is_new'])
        self.assertEqual(data['user']['role'], 'student')
        self.assertTrue(User.objects.filter(phone='13900000001').exists())

    def test_sms_login_existing_user(self):
        """已注册手机号登录 → 不重复创建，is_new=False"""
        User.objects.create(
            phone='13900000002',
            username='testuser1',
            role='teacher',
            user_id=900001,
        )
        resp = self.client.post('/api/v1/auth/sms-login/', {
            'phone': '13900000002',
            'code': '123455',
            'role': 'teacher',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()['data']
        self.assertFalse(data['is_new'])
        self.assertEqual(data['user']['role'], 'teacher')
        self.assertEqual(User.objects.filter(phone='13900000002').count(), 1)

    def test_sms_login_wrong_code(self):
        """错误验证码 → 登录失败"""
        resp = self.client.post('/api/v1/auth/sms-login/', {
            'phone': '13900000003',
            'code': '000000',
            'role': 'student',
        }, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('验证码错误', resp.json()['message'])

    def test_sms_login_with_cached_code(self):
        """使用缓存中的验证码登录 → 成功"""
        phone = '13900000004'
        cache.set(f'sms:{phone}', '654321', timeout=300)
        resp = self.client.post('/api/v1/auth/sms-login/', {
            'phone': phone,
            'code': '654321',
            'role': 'student',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertIsNone(cache.get(f'sms:{phone}'))

    def test_sms_login_empty_phone(self):
        """空手机号 → 报错"""
        resp = self.client.post('/api/v1/auth/sms-login/', {
            'phone': '',
            'code': '123455',
        }, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('手机号', resp.json()['message'])

    def test_sms_login_frozen_user(self):
        """冻结用户 → 拒绝登录"""
        User.objects.create(
            phone='13900000005',
            username='frozenuser',
            role='student',
            status='frozen',
            user_id=800005,
        )
        resp = self.client.post('/api/v1/auth/sms-login/', {
            'phone': '13900000005',
            'code': '123455',
            'role': 'student',
        }, format='json')
        self.assertEqual(resp.status_code, 403)
        self.assertIn('冻结', resp.json()['message'])

    def test_sms_login_default_role_student(self):
        """不传role → 默认student"""
        resp = self.client.post('/api/v1/auth/sms-login/', {
            'phone': '13900000006',
            'code': '123455',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['data']['user']['role'], 'student')

    def test_sms_login_returns_valid_jwt(self):
        """返回的token可用于认证"""
        resp = self.client.post('/api/v1/auth/sms-login/', {
            'phone': '13900000007',
            'code': '123455',
            'role': 'student',
        }, format='json')
        token = resp.json()['data']['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        me_resp = self.client.get('/api/v1/users/me/')
        self.assertEqual(me_resp.status_code, 200)

    def test_sms_login_user_id_generation(self):
        """学生和教师生成不同范围的user_id"""
        resp1 = self.client.post('/api/v1/auth/sms-login/', {
            'phone': '13900000008', 'code': '123455', 'role': 'student',
        }, format='json')
        student_uid = resp1.json()['data']['user']['user_id']
        self.assertGreaterEqual(student_uid, 800000)
        self.assertLess(student_uid, 900000)

        resp2 = self.client.post('/api/v1/auth/sms-login/', {
            'phone': '13900000009', 'code': '123455', 'role': 'teacher',
        }, format='json')
        teacher_uid = resp2.json()['data']['user']['user_id']
        self.assertGreaterEqual(teacher_uid, 900000)


class SendSMSTestCase(TestCase):
    """发送验证码测试"""

    def setUp(self):
        self.client = APIClient()
        cache.clear()

    def test_send_sms_success(self):
        """发送验证码 → 成功，验证码存入缓存"""
        resp = self.client.post('/api/v1/auth/send-sms/', {'phone': '13900000010'}, format='json')
        self.assertEqual(resp.status_code, 200)
        cached_code = cache.get('sms:13900000010')
        self.assertIsNotNone(cached_code)
        self.assertEqual(len(cached_code), 6)

    def test_send_sms_empty_phone(self):
        """空手机号 → 报错"""
        resp = self.client.post('/api/v1/auth/send-sms/', {'phone': ''}, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('手机号', resp.json()['message'])


class AdminLoginTestCase(TestCase):
    """管理员登录测试"""

    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username='admin',
            password='admin123456',
            phone='10000000000',
            email='admin@test.com',
            role='admin',
            user_id=100001,
        )

    def test_admin_login_success(self):
        """正确用户名+密码 → 登录成功"""
        resp = self.client.post('/api/v1/admin/auth/login/', {
            'username': 'admin',
            'password': 'admin123456',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()['data']
        self.assertIn('token', data)
        self.assertEqual(data['user']['role'], 'admin')

    def test_admin_login_wrong_password(self):
        """错误密码 → 登录失败"""
        resp = self.client.post('/api/v1/admin/auth/login/', {
            'username': 'admin',
            'password': 'wrongpassword',
        }, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('错误', resp.json()['message'])

    def test_admin_login_non_admin_role(self):
        """非admin角色 → 拒绝"""
        User.objects.create_user(
            username='student1',
            password='test123456',
            phone='13900000020',
            email='student1@test.com',
            role='student',
            user_id=800020,
        )
        resp = self.client.post('/api/v1/admin/auth/login/', {
            'username': 'student1',
            'password': 'test123456',
        }, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('管理员', resp.json()['message'])

    def test_admin_login_frozen_admin(self):
        """冻结的管理员 → 拒绝"""
        self.admin.status = 'frozen'
        self.admin.save()
        resp = self.client.post('/api/v1/admin/auth/login/', {
            'username': 'admin',
            'password': 'admin123456',
        }, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('冻结', resp.json()['message'])

    def test_admin_login_empty_fields(self):
        """空用户名或密码 → 报错"""
        resp = self.client.post('/api/v1/admin/auth/login/', {
            'username': '',
            'password': '',
        }, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('请输入', resp.json()['message'])

    def test_admin_login_nonexistent_user(self):
        """不存在的用户 → 报错"""
        resp = self.client.post('/api/v1/admin/auth/login/', {
            'username': 'ghost',
            'password': 'whatever',
        }, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('错误', resp.json()['message'])


class DeletedEndpointsTestCase(TestCase):
    """验证已删除的接口返回404"""

    def setUp(self):
        self.client = APIClient()

    def test_password_login_deleted(self):
        """用户名密码登录接口已删除 → 404"""
        resp = self.client.post('/api/v1/auth/login/', {'username': 'x', 'password': 'x'}, format='json')
        self.assertEqual(resp.status_code, 404)

    def test_register_deleted(self):
        """注册接口已删除 → 404"""
        resp = self.client.post('/api/v1/auth/register/', {'username': 'x', 'password': 'x'}, format='json')
        self.assertEqual(resp.status_code, 404)

    def test_change_password_deleted(self):
        """修改密码接口已删除 → 404"""
        resp = self.client.post('/api/v1/users/change-password/', {}, format='json')
        self.assertEqual(resp.status_code, 404)

    def test_register_sms_deleted(self):
        """短信注册接口已删除 → 404"""
        resp = self.client.post('/api/v1/auth/register-sms/', {'phone': 'x', 'code': 'x'}, format='json')
        self.assertEqual(resp.status_code, 404)


class LogoutTestCase(TestCase):
    """退出登录测试"""

    def setUp(self):
        self.client = APIClient()
        cache.clear()
        resp = self.client.post('/api/v1/auth/sms-login/', {
            'phone': '13900000030',
            'code': '123455',
            'role': 'student',
        }, format='json')
        self.token = resp.json()['data']['token']

    def test_logout_requires_auth(self):
        """未认证 → 401"""
        resp = self.client.post('/api/v1/auth/logout/', {}, format='json')
        self.assertEqual(resp.status_code, 401)

    def test_logout_success(self):
        """认证后退出 → 成功"""
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        resp = self.client.post('/api/v1/auth/logout/', {}, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('退出', resp.json()['data']['message'])

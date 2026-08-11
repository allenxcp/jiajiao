"""
管理员账号设置接口测试
覆盖：profile 查询、password 修改、权限校验、IM 旧接口已迁移

运行方式：
  cd backend
  python manage.py test tests.test_admin_profile --verbosity=2
"""
from django.test import TestCase
from rest_framework.test import APIClient
from apps.users.models import User


class AdminProfileTestCase(TestCase):
    """管理员个人信息接口测试"""

    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username='admin',
            password='admin123456',
            phone='10000000000',
            email='admin@test.com',
            role='admin',
        )
        self.student = User.objects.create_user(
            username='student1',
            password='student123456',
            phone='13900000020',
            email='student1@test.com',
            role='student',
        )

    def _login_admin(self):
        resp = self.client.post('/api/v1/admin/auth/login/', {
            'username': 'admin',
            'password': 'admin123456',
        }, format='json')
        return resp.json()['data']['token']

    def test_profile_requires_auth(self):
        """未登录 → 401"""
        resp = self.client.get('/api/v1/admin/profile/')
        self.assertEqual(resp.status_code, 401)

    def test_profile_non_admin_forbidden(self):
        """非管理员 → 403"""
        self.client.force_authenticate(user=self.student)
        resp = self.client.get('/api/v1/admin/profile/')
        self.assertEqual(resp.status_code, 403)

    def test_profile_admin_success(self):
        """管理员 → 200，返回完整字段"""
        token = self._login_admin()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get('/api/v1/admin/profile/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()['data']
        self.assertEqual(data['username'], 'admin')
        self.assertEqual(data['role'], 'admin')
        self.assertEqual(data['phone'], '10000000000')
        self.assertIn('date_joined', data)
        self.assertIn('id', data)

    def test_password_requires_auth(self):
        """未登录修改密码 → 401"""
        resp = self.client.post('/api/v1/admin/password/', {
            'old_password': 'x',
            'new_password': 'y',
        }, format='json')
        self.assertEqual(resp.status_code, 401)

    def test_password_wrong_old(self):
        """旧密码错误 → 失败"""
        token = self._login_admin()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.post('/api/v1/admin/password/', {
            'old_password': 'wrongold',
            'new_password': 'newpass123',
        }, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('旧密码', resp.json()['message'])

    def test_password_too_short(self):
        """新密码 <6 位 → 失败"""
        token = self._login_admin()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.post('/api/v1/admin/password/', {
            'old_password': 'admin123456',
            'new_password': '123',
        }, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('6位', resp.json()['message'])

    def test_password_missing_fields(self):
        """缺字段 → 失败"""
        token = self._login_admin()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.post('/api/v1/admin/password/', {
            'old_password': '',
            'new_password': '',
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_password_success_and_relogin(self):
        """修改成功后可用新密码登录"""
        token = self._login_admin()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.post('/api/v1/admin/password/', {
            'old_password': 'admin123456',
            'new_password': 'newpass654',
        }, format='json')
        self.assertEqual(resp.status_code, 200)

        # 旧密码登录失败
        resp_old = self.client.post('/api/v1/admin/auth/login/', {
            'username': 'admin',
            'password': 'admin123456',
        }, format='json')
        self.assertEqual(resp_old.status_code, 400)

        # 新密码登录成功
        resp_new = self.client.post('/api/v1/admin/auth/login/', {
            'username': 'admin',
            'password': 'newpass654',
        }, format='json')
        self.assertEqual(resp_new.status_code, 200)


class AdminProfileMigrationTestCase(TestCase):
    """验证 IM 旧接口已删除（迁移到 admin_panel）"""

    def setUp(self):
        self.client = APIClient()

    def test_im_profile_deleted(self):
        """/api/im/admin/profile/ → 404"""
        resp = self.client.get('/api/im/admin/profile/')
        self.assertEqual(resp.status_code, 404)

    def test_im_password_deleted(self):
        """/api/im/admin/password/ → 404"""
        resp = self.client.post('/api/im/admin/password/', {}, format='json')
        self.assertEqual(resp.status_code, 404)

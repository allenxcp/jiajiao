"""
教师审核结果站内信通知测试
验证：审核通过/拒绝时自动创建Notification，教师端可收到
"""
from django.test import TestCase
from rest_framework.test import APIClient
from django.core.cache import cache
from apps.users.models import User, TeacherProfile
from apps.notification.models import Notification


class AuditNotificationTestCase(TestCase):
    """教师审核结果站内信通知测试"""

    def setUp(self):
        self.client = APIClient()
        cache.clear()

        # 创建管理员
        self.admin = User.objects.create_user(
            username='admin',
            password='admin123456',
            phone='10000000000',
            email='admin@test.com',
            role='admin',
            user_id=100001,
        )

        # 创建教师用户 + TeacherProfile
        self.teacher_user = User.objects.create(
            phone='13900000001',
            username='teacher001',
            role='teacher',
            user_id=900001,
        )
        self.teacher_profile = TeacherProfile.objects.create(
            user=self.teacher_user,
            real_name='张老师',
            audit_status='pending',
        )

        # 管理员登录获取token
        resp = self.client.post('/api/v1/admin/auth/login/', {
            'username': 'admin',
            'password': 'admin123456',
        }, format='json')
        self.token = resp.json()['data']['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')

    def test_audit_approve_creates_notification(self):
        """审核通过 → 创建站内信通知"""
        resp = self.client.post(
            f'/api/v1/admin/teachers/{self.teacher_profile.id}/audit/',
            {'action': 'approve', 'remark': '材料齐全，审核通过'},
            format='json',
        )
        self.assertEqual(resp.status_code, 200)

        # 验证 TeacherProfile 状态更新
        self.teacher_profile.refresh_from_db()
        self.assertEqual(self.teacher_profile.audit_status, 'approved')

        # 验证 Notification 已创建
        notif = Notification.objects.filter(
            user=self.teacher_user,
            title='教师审核结果',
        ).first()
        self.assertIsNotNone(notif, '审核通过应创建站内信通知')
        self.assertEqual(notif.type, 'system')
        self.assertIn('通过', notif.content)
        self.assertFalse(notif.is_read)

    def test_audit_reject_creates_notification(self):
        """审核拒绝 → 创建站内信通知，含拒绝原因"""
        resp = self.client.post(
            f'/api/v1/admin/teachers/{self.teacher_profile.id}/audit/',
            {'action': 'reject', 'remark': '证件照片模糊，请重新上传'},
            format='json',
        )
        self.assertEqual(resp.status_code, 200)

        self.teacher_profile.refresh_from_db()
        self.assertEqual(self.teacher_profile.audit_status, 'rejected')

        notif = Notification.objects.filter(
            user=self.teacher_user,
            title='教师审核结果',
        ).first()
        self.assertIsNotNone(notif, '审核拒绝应创建站内信通知')
        self.assertIn('未通过', notif.content)
        self.assertIn('证件照片模糊', notif.content)

    def test_teacher_can_read_audit_notification(self):
        """教师端能收到审核通知"""
        # 先执行审核
        self.client.post(
            f'/api/v1/admin/teachers/{self.teacher_profile.id}/audit/',
            {'action': 'approve', 'remark': '通过'},
            format='json',
        )

        # 教师端登录获取token
        teacher_client = APIClient()
        resp = teacher_client.post('/api/v1/auth/sms-login/', {
            'phone': '13900000001',
            'code': '123455',
            'role': 'teacher',
        }, format='json')
        teacher_token = resp.json()['data']['token']
        teacher_client.credentials(HTTP_AUTHORIZATION=f'Bearer {teacher_token}')

        # 教师查看通知列表
        notif_resp = teacher_client.get('/api/v1/notifications/')
        self.assertEqual(notif_resp.status_code, 200)
        results = notif_resp.json()['data']['results']
        audit_notifs = [n for n in results if n['title'] == '教师审核结果']
        self.assertEqual(len(audit_notifs), 1)
        self.assertIn('通过', audit_notifs[0]['content'])
        self.assertFalse(audit_notifs[0]['is_read'])

    def test_teacher_mark_audit_notification_read(self):
        """教师可标记审核通知为已读"""
        # 审核通过
        self.client.post(
            f'/api/v1/admin/teachers/{self.teacher_profile.id}/audit/',
            {'action': 'approve', 'remark': '通过'},
            format='json',
        )

        # 获取通知ID
        notif = Notification.objects.filter(
            user=self.teacher_user,
            title='教师审核结果',
        ).first()

        # 教师登录并标记已读
        teacher_client = APIClient()
        resp = teacher_client.post('/api/v1/auth/sms-login/', {
            'phone': '13900000001',
            'code': '123455',
            'role': 'teacher',
        }, format='json')
        teacher_token = resp.json()['data']['token']
        teacher_client.credentials(HTTP_AUTHORIZATION=f'Bearer {teacher_token}')

        read_resp = teacher_client.put(f'/api/v1/notifications/{notif.id}/read/')
        self.assertEqual(read_resp.status_code, 200)

        # 验证数据库已更新
        notif.refresh_from_db()
        self.assertTrue(notif.is_read)

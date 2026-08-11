"""
模拟API：支付、短信、优惠券、课表导出等23项功能
"""
import json
import hashlib
import time
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Sum, Count, Q
from django.db import models as db_models
from django.utils import timezone
from datetime import timedelta
from common.utils.response import api_response, api_error
from common.utils.permissions import IsAdmin
from apps.users.models import User, TeacherProfile
from apps.order.models import Order
from apps.appointment.models import Appointment


# ======== 1. 模拟支付API ========

class MockPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        """模拟支付"""
        method = request.data.get('method', 'wechat')
        try:
            order = Order.objects.get(id=order_id)
        except Order.DoesNotExist:
            return api_error('订单不存在', status=404)
        if order.status != 'pending':
            return api_error('订单状态不允许支付')

        # 模拟支付成功
        order.status = 'payed'
        order.payment_method = method
        order.transaction_id = f'MOCK{time.strftime("%Y%m%d%H%M%S")}{order_id[:8]}'
        order.save()
        return api_response({
            'message': f'模拟支付成功({method})',
            'order_id': order.id, 'status': order.status,
            'transaction_id': order.transaction_id,
        })


class MockPaymentCallbackView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        """模拟支付回调"""
        order_id = request.data.get('out_trade_no', '')
        transaction_id = request.data.get('transaction_id', f'MOCK{int(time.time())}')
        try:
            order = Order.objects.get(id=order_id)
        except Order.DoesNotExist:
            return api_error('订单不存在')
        if order.status == 'pending':
            order.status = 'payed'
            order.transaction_id = transaction_id
            order.payment_method = request.data.get('method', 'mock')
            order.save()
        return api_response({'return_code': 'SUCCESS', 'result_code': 'SUCCESS'})


# ======== 2. 短信模拟已存在(万能码123455)，无需新增 ========


# ======== 3. 腾讯会议入会(模拟) ========

class MockMeetingView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, appointment_id):
        """模拟创建/获取会议"""
        try:
            apt = Appointment.objects.get(id=appointment_id)
        except Appointment.DoesNotExist:
            return api_error('预约不存在', status=404)

        if not apt.meeting_id:
            apt.meeting_id = f'MOCK_MEETING_{int(time.time())}'
            apt.meeting_password = str(timezone.now().microsecond)[:6]
            apt.meeting_url = f'https://meeting.tencent.com/dm/{apt.meeting_id}'
            apt.save()

        return api_response({
            'meeting_id': apt.meeting_id,
            'meeting_password': apt.meeting_password,
            'meeting_url': apt.meeting_url,
            'join_url': apt.meeting_url,
            'message': '模拟会议已创建（开发环境）',
        })


# ======== 4. 教师详情评价数据(bug fix - 已在前端实现，后端需返回reviews) ========

class TeacherReviewsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, teacher_id):
        from apps.review.models import Review
        reviews = Review.objects.filter(
            teacher_id=teacher_id, status='approved'
        ).select_related('student').order_by('-created_at')[:20]
        data = [{
            'id': r.id, 'rating': r.rating, 'content': r.content,
            'tags': r.tags, 'is_anonymous': r.is_anonymous,
            'student_name': '匿名学生' if r.is_anonymous else (r.student.username if r.student else ''),
            'created_at': r.created_at.isoformat() if r.created_at else '',
            'reply': r.reply,
        } for r in reviews]
        return api_response({'results': data})


# ======== 5. 教师名片分享 ========

class TeacherShareCardView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, teacher_id):
        try:
            t = TeacherProfile.objects.select_related('user').get(id=teacher_id, audit_status='approved')
        except TeacherProfile.DoesNotExist:
            return api_error('教师不存在', status=404)
        return api_response({
            'id': str(t.id), 'real_name': t.user.username, 'display_name': t.user.username[0] + '老师' if t.user.username else '',
            'avatar': t.user.avatar if t.user else '',
            'subjects': t.subjects, 'price_min': float(t.price_min or 0),
            'price_max': float(t.price_max or 0), 'education': t.education,
            'graduate_school': t.graduate_school, 'avg_rating': float(t.avg_rating or 0),
            'teaching_years': t.teaching_years, 'introduction': t.introduction,
            'share_url': f'/teachers/{teacher_id}',
            'qrcode_url': f'/api/v1/teachers/{teacher_id}/qrcode/',  # 模拟二维码
        })


# ======== 6. 优惠券系统(模拟) ========

class MockCouponView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """获取用户可用优惠券(模拟数据)"""
        coupons = [
            {'id': 1, 'name': '新用户专享', 'discount': 20, 'min_amount': 100, 'expire_at': (timezone.now() + timedelta(days=30)).isoformat(), 'is_used': False},
            {'id': 2, 'name': '暑期优惠', 'discount': 15, 'min_amount': 200, 'expire_at': (timezone.now() + timedelta(days=60)).isoformat(), 'is_used': False},
            {'id': 3, 'name': '满100减10', 'discount': 10, 'min_amount': 100, 'expire_at': (timezone.now() + timedelta(days=15)).isoformat(), 'is_used': True},
        ]
        return api_response({'results': coupons})


# ======== 7. 课表导出(ics格式) ========

class CalendarExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """导出课程为ics日历文件"""
        from django.http import HttpResponse
        apts = Appointment.objects.filter(
            Q(student=request.user) | Q(teacher__user=request.user),
            status='confirmed'
        ).select_related('teacher')

        lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//JiaJiao//CN']
        for a in apts:
            lines.append('BEGIN:VEVENT')
            lines.append(f'DTSTART:{a.start_time.strftime("%Y%m%dT%H%M%S")}')
            lines.append(f'DTEND:{a.end_time.strftime("%Y%m%dT%H%M%S")}')
            lines.append(f'SUMMARY:家教课程 - {a.teacher.user.username if a.teacher else ""}')
            lines.append(f'DESCRIPTION:{a.remark or "家教辅导"}')
            lines.append('END:VEVENT')
        lines.append('END:VCALENDAR')

        response = HttpResponse('\r\n'.join(lines), content_type='text/calendar')
        response['Content-Disposition'] = 'attachment; filename="jiajiao_calendar.ics"'
        return response


# ======== 8. 会议录制管理(模拟) ========

class MockRecordingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """模拟录制文件列表"""
        recordings = [
            {'id': 1, 'title': '数学辅导课 2026-06-28', 'duration': 3600, 'file_size': '125MB', 'url': '#', 'created_at': '2026-06-28T18:00:00'},
            {'id': 2, 'title': '英语辅导课 2026-06-27', 'duration': 2700, 'file_size': '98MB', 'url': '#', 'created_at': '2026-06-27T19:00:00'},
        ]
        return api_response({'results': recordings, 'message': '模拟录制数据（开发环境）'})


# ======== 9. 数据统计报表(增强) ========

class EnhancedReportView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        """增强统计报表"""
        from apps.demand.models import TutorDemand
        from apps.review.models import Review

        report_type = request.GET.get('type', 'summary')
        data = {}

        if report_type in ('summary', 'all'):
            today = timezone.now().date()
            month_ago = today - timedelta(days=30)

            # 月度统计
            monthly_orders = Order.objects.filter(created_at__date__gte=month_ago)
            monthly_revenue = monthly_orders.filter(status='payed').aggregate(s=Sum('amount'))['s'] or 0
            monthly_commission = monthly_orders.filter(status='payed').aggregate(s=Sum('commission'))['s'] or 0

            # 转化率
            total_demands = TutorDemand.objects.count()
            matched_demands = TutorDemand.objects.filter(status='寻找中').count()
            match_rate = round((matched_demands / total_demands * 100) if total_demands else 0, 1)

            # 评价统计
            reviews = Review.objects.filter(status='approved')
            total_reviews = reviews.count()
            avg_rating = round(reviews.aggregate(avg=db_models.Avg('rating'))['avg'] or 0, 1)

            data = {
                'monthly': {
                    'revenue': round(float(monthly_revenue), 2),
                    'commission': round(float(monthly_commission), 2),
                    'order_count': monthly_orders.count(),
                },
                'conversion': {'demand_total': total_demands, 'match_rate': match_rate},
                'review_stats': {'total': total_reviews, 'avg_rating': avg_rating},
                'generated_at': today.isoformat(),
            }

        return api_response(data)


# ======== 10. 邮箱注册 ========

class EmailRegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email', '')
        password = request.data.get('password', '')
        role = request.data.get('role', 'student')

        if not email or not password:
            return api_error('邮箱和密码不能为空')
        if User.objects.filter(email=email).exists():
            return api_error('该邮箱已被注册')

        user = User.objects.create_user(
            username=email.split('@')[0],
            email=email, password=password, role=role
        )
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)
        return api_response({
            'token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'user': {'id': user.id, 'username': user.username, 'role': user.role}
        })


# ======== 11. 角色切换申请 ========

class RoleSwitchView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        new_role = request.data.get('role', '')
        if new_role not in ('student', 'teacher', 'parent'):
            return api_error('无效的角色')

        user = request.user
        old_role = user.role
        user.role = new_role
        user.save()

        # 模拟审核流程：教师角色需审核
        if new_role == 'teacher':
            TeacherProfile.objects.get_or_create(
                user=user,
                defaults={'audit_status': 'pending'}
            )
        return api_response({
            'message': f'角色已从{old_role}切换为{new_role}',
            'old_role': old_role, 'new_role': new_role,
            'note': '教师角色需等待审核' if new_role == 'teacher' else ''
        })


# ======== 12. 违约金规则 ========

class PenaltyRuleView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """获取违约金规则"""
        from apps.admin_panel.models import get_config
        return api_response({
            'cancel_before_hours': int(get_config('cancel_before_hours', '24')),
            'penalty_rate': int(get_config('penalty_rate', '10')),
            'free_cancel_enabled': get_config('free_cancel_enabled', 'true') == 'true',
            'message': '课程开始前24小时可免费取消，超时扣除10%违约金',
        })


# ======== 13. 批量预约处理 ========

class BatchAppointmentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """批量操作预约"""
        action = request.data.get('action', '')
        ids = request.data.get('ids', [])

        if not ids or action not in ('confirm', 'cancel'):
            return api_error('参数错误')

        count = 0
        for aid in ids:
            try:
                apt = Appointment.objects.get(id=aid)
                if action == 'confirm' and apt.status == 'pending':
                    apt.status = 'confirmed'; apt.save(); count += 1
                elif action == 'cancel':
                    apt.status = 'canceled'; apt.cancel_reason = '批量取消'
                    apt.save(); count += 1
            except Appointment.DoesNotExist:
                pass

        return api_response({'message': f'成功处理{count}条预约', 'count': count})


# ======== 14. 差异化科目/年级价格 ========

class TeacherPriceConfigView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """获取教师差异化价格（模拟默认值）"""
        try:
            tp = TeacherProfile.objects.get(user=request.user)
        except TeacherProfile.DoesNotExist:
            return api_error('未找到教师资料')

        return api_response({
            'base_price_min': float(tp.price_min or 0),
            'base_price_max': float(tp.price_max or 0),
            'subject_prices': [],  # 模拟：不同科目价格
            'grade_prices': [],    # 模拟：不同年级价格
            'message': '教师个人中心可设置基础价格范围',
        })

    def put(self, request):
        """保存差异化价格（模拟）"""
        data = request.data
        try:
            tp = TeacherProfile.objects.get(user=request.user)
        except TeacherProfile.DoesNotExist:
            return api_error('未找到教师资料')

        if 'price_min' in data:
            tp.price_min = data['price_min']
        if 'price_max' in data:
            tp.price_max = data['price_max']
        tp.save()
        return api_response({'message': '价格已更新（模拟）'})


# ======== 15. 评价申诉 ========

class ReviewAppealView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, review_id):
        from apps.review.models import Review
        try:
            review = Review.objects.get(id=review_id, teacher__user=request.user)
        except Review.DoesNotExist:
            return api_error('评价不存在', status=404)

        reason = request.data.get('reason', '')
        if review.status not in ('approved',):
            return api_error('仅已通过的评价可申诉')

        review.status = 'pending'
        review.save()
        return api_response({'message': '申诉已提交，等待管理员审核（模拟）'})


# ======== 16. 消息推送设置 ========

class NotificationSettingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """获取通知偏好（localStorage模拟存储）"""
        return api_response({
            'appointment_notify': True, 'course_reminder': True,
            'review_notify': True, 'demand_notify': True,
            'sms_enabled': False, 'email_enabled': True,
        })

    def put(self, request):
        """保存通知偏好（模拟）"""
        return api_response({'message': '通知偏好已保存（模拟）'})


# ======== 17. 学生列表(教师视角) ========

class StudentListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """教师查看学生列表（有需求的学生）"""
        from apps.demand.models import TutorDemand
        demands = TutorDemand.objects.filter(status='寻找中').select_related('user').order_by('-created_at')[:20]
        data = [{
            'id': str(d.id), 'demand_title': d.title,
            'subject': d.subject, 'grade_level': d.grade_level,
            'budget_min': d.budget_min, 'budget_max': d.budget_max,
            'student_name': d.user.username if d.user else '',
            'created_at': d.created_at.isoformat() if d.created_at else '',
        } for d in demands]
        return api_response({'results': data})


# ======== 18. 评价时间限制 ========

class ReviewTimeLimitView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id=None):
        """检查订单是否在评价时效内"""
        if order_id:
            try:
                order = Order.objects.get(id=order_id)
            except Order.DoesNotExist:
                return api_error('订单不存在', status=404)
            days = (timezone.now().date() - order.created_at.date()).days
            can_review = days <= 30
            return api_response({'can_review': can_review, 'days_passed': days, 'limit_days': 30})

        return api_response({
            'days_after_course': 30,
            'message': '课程完成后30天内可评价（模拟）',
        })


# ======== 19. 批量详情面板 ========

class BatchConfirmView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """批量确认预约（教师端）"""
        ids = request.data.get('ids', [])
        count = 0
        for aid in ids:
            try:
                apt = Appointment.objects.get(id=aid, teacher__user=request.user, status='pending')
                apt.status = 'confirmed'; apt.save(); count += 1
            except Appointment.DoesNotExist:
                pass
        return api_response({'message': f'成功确认{count}条预约', 'count': count})


# ========== 回执通知API ==========

class NotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, notification_id):
        """标记单条通知已读，同时更新公告回执"""
        from apps.notification.models import Notification
        try:
            n = Notification.objects.get(id=notification_id, user=request.user)
        except Notification.DoesNotExist:
            return api_error('通知不存在', status=404)

        n.is_read = True
        n.save()

        # 如果通知来自公告，更新公告回执
        if n.source_announcement_id:
            from apps.admin_panel.models import AnnouncementReceipt
            AnnouncementReceipt.objects.filter(
                announcement_id=n.source_announcement_id,
                user=request.user
            ).update(is_read=True, read_at=timezone.now())

        return api_response({'message': '已标记为已读'})

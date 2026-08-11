import logging
import random
import uuid
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.conf import settings
from django.core.cache import cache
from common.utils.response import api_response, api_error
from rest_framework.views import APIView
from common.utils.permissions import IsParent, IsTeacher
from .models import User, Child, TeacherProfile, TeacherSchedule, StudentProfile, Favorite, Shortlist
from .serializers import (
    UserSerializer,
    ChildSerializer, TeacherProfileSerializer, TeacherPublicSerializer, TeacherScheduleSerializer,
    StudentProfileSerializer,
)
from .services import (
    get_user_profile_data, update_user_profile, SmsService,
)
logger = logging.getLogger(__name__)

__all__ = [
    'AuthViewSet', 'UserViewSet', 'ChildViewSet', 'TeacherViewSet', 'ScheduleViewSet', 'StudentViewSet',
]


class AuthViewSet(viewsets.GenericViewSet):
    """用户认证接口"""
    queryset = User.objects.all()

    def get_permissions(self):
        if self.action in ('sms_login', 'send_sms'):
            return [AllowAny()]
        return [IsAuthenticated()]

    @action(methods=['post'], detail=False, permission_classes=[AllowAny])
    def sms_login(self, request):
        phone = request.data.get('phone', '')
        code = request.data.get('code', '')
        role = request.data.get('role', 'student')

        if not phone:
            return api_error('手机号不能为空')

        cached = cache.get(f'sms:{phone}')
        if not cached or cached != code:
            return api_error('验证码错误')
        cache.delete(f'sms:{phone}')

        # 更新对应短信记录的验证时间
        from apps.admin_panel.models import SmsLog
        from django.utils.timezone import now
        latest_sms = SmsLog.objects.filter(
            phone=phone, code=code, verified_at__isnull=True
        ).order_by('-created_at').first()
        if latest_sms:
            latest_sms.verified_at = now()
            latest_sms.save(update_fields=['verified_at'])

        user, created = User.objects.get_or_create(
            phone=phone,
            defaults={'username': None, 'role': role}
        )

        if user.status in ('frozen', 'inactive'):
            return api_error('账号已被冻结或未激活', code=403, status=403)
        # 更新最后登录时间
        user.last_login = now()
        user.save(update_fields=['last_login'])
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        refresh_token = str(refresh)
        return api_response({
            'token': access_token,
            'refresh_token': refresh_token,
            'access': access_token,
            'refresh': refresh_token,
            'user': UserSerializer(user).data,
            'is_new': created,
        })

    @action(methods=['post'], detail=False, permission_classes=[AllowAny])
    def send_sms(self, request):
        phone = request.data.get('phone', '')
        if not phone:
            return api_error('手机号不能为空')

        # 频率限制：同一手机号60秒内只能发送一次
        rate_key = f'sms_rate:{phone}'
        if cache.get(rate_key):
            return api_error('发送过于频繁，请稍后再试')

        code = str(random.randint(100000, 999999))
        expire_seconds = 300
        cache.set(f'sms:{phone}', code, timeout=expire_seconds)
        cache.set(rate_key, '1', timeout=60)  # 60秒频率限制

        # 记录短信发送日志
        from apps.admin_panel.models import SmsLog
        from django.utils.timezone import now, timedelta
        sms_log = SmsLog.objects.create(
            phone=phone,
            code=code,
            ip=self._get_client_ip(request),
            expire_at=now() + timedelta(seconds=expire_seconds),
        )

        # 调用阿里云短信接口真实发送验证码
        try:
            resp = SmsService.send_verify_code(phone, code)
            sms_log.status = 'success'
            sms_log.response = str(resp)
            sms_log.save()
            logger.info(f'短信发送成功: phone={phone}')
        except Exception as e:
            sms_log.status = 'failed'
            sms_log.error_msg = str(e)
            sms_log.save()
            logger.error(f'短信发送失败: phone={phone}, error={e}')
            # 发送失败时不暴露错误细节，但仍返回成功（避免被攻击者探测）

        return api_response({'message': '验证码已发送'})

    def _get_client_ip(self, request):
        """获取客户端真实 IP"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '')

    @action(methods=['post'], detail=False)
    def logout(self, request):
        return api_response({'message': '已退出登录'})


class UserViewSet(viewsets.GenericViewSet):
    """用户信息接口"""
    queryset = User.objects.all()
    permission_classes = [IsAuthenticated]

    @action(methods=['get', 'put'], detail=False)
    def me(self, request):
        if request.method == 'GET':
            data = get_user_profile_data(request.user)
            return api_response(data)

        data = update_user_profile(request.user, request.data)
        return api_response(data)

    @action(methods=['get'], detail=False)
    def stats(self, request):
        from apps.appointment.models import Appointment
        from apps.order.models import Order
        from apps.demand.models import TutorDemand
        from django.db.models import Q

        user = request.user

        if user.role == 'student':
            appointment_filter = Q(student=user)
            order_filter = Q(student=user)
        else:
            appointment_filter = Q(parent=user)
            order_filter = Q(parent=user)

        if user.role == 'teacher':
            try:
                teacher = TeacherProfile.objects.get(user=user)
                appointment_filter = Q(teacher=teacher)
                order_filter = Q(teacher=teacher)
            except TeacherProfile.DoesNotExist:
                pass

        stats = {
            'appointments': Appointment.objects.filter(appointment_filter, status__in=('pending', 'confirmed')).count(),
            'demands': TutorDemand.objects.filter(user=user, status='寻找中').count(),
        }
        try:
            stats['children'] = user.children.count()
        except Exception:
            stats['children'] = 0

        if user.role == 'teacher':
            try:
                teacher = TeacherProfile.objects.get(user=user)
                stats['responses'] = TutorDemand.objects.filter(responses__teacher=teacher).distinct().count()
            except TeacherProfile.DoesNotExist:
                stats['responses'] = 0

        return api_response(stats)

    @action(methods=['get'], detail=False, permission_classes=[AllowAny])
    def verify_token(self, request):
        """验证 JWT 并返回用户信息（供 IM 系统调用）"""
        from rest_framework_simplejwt.authentication import JWTAuthentication
        from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

        auth = JWTAuthentication()
        header = auth.get_header(request)
        if header is None:
            return api_error('未提供认证信息', status=401)
        raw_token = auth.get_raw_token(header)
        if raw_token is None:
            return api_error('无效的认证信息', status=401)

        try:
            validated_token = auth.get_validated_token(raw_token)
            user_id = validated_token['user_id']
            user = User.objects.get(id=user_id)
        except (InvalidToken, TokenError, User.DoesNotExist):
            return api_error('认证失败', status=401)

        # 检查服务间密钥（IM 系统调用时携带）
        service_key = request.META.get('HTTP_X_SERVICE_KEY', '')
        is_service_call = bool(service_key)

        return api_response({
            'id': str(user.id),
            'username': user.username or '',
            'phone': user.phone or '',
            'role': user.role,
            'avatar': user.avatar or '',
            'status': user.status,
        })

    @action(methods=['get'], detail=False, permission_classes=[AllowAny])
    def user_info(self, request):
        """获取指定用户信息（供 IM 系统调用，通过 user_id 查询）"""
        service_key = request.META.get('HTTP_X_SERVICE_KEY', '')
        if service_key != getattr(settings, 'IM_SERVICE_KEY', 'im-service-secret-key'):
            return api_error('无权访问', status=403)

        user_id = request.query_params.get('user_id', '')
        if not user_id:
            return api_error('缺少 user_id 参数')

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return api_error('用户不存在', status=404)

        return api_response({
            'id': str(user.id),
            'username': user.username or '',
            'phone': user.phone or '',
            'role': user.role,
            'avatar': user.avatar or '',
            'status': user.status,
        })


class ChildViewSet(viewsets.ModelViewSet):
    serializer_class = ChildSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.role == 'parent':
            return Child.objects.filter(parent=self.request.user)
        return Child.objects.none()

    def perform_create(self, serializer):
        serializer.save(parent=self.request.user)


class TeacherViewSet(viewsets.GenericViewSet):
    queryset = TeacherProfile.objects.filter(audit_status='approved')
    serializer_class = TeacherPublicSerializer
    permission_classes = [AllowAny]

    @action(methods=['get'], detail=False)
    def list(self, request):
        qs = self.get_queryset().select_related('user')

        subject = request.query_params.get('subject', '')
        grade = request.query_params.get('grade', '')
        education = request.query_params.get('education', '')
        price_range = request.query_params.get('price_range', '')
        keyword = request.query_params.get('keyword', '')
        sort_by = request.query_params.get('sort_by', '')
        has_course = request.query_params.get('has_course', '')
        has_review = request.query_params.get('has_review', '')

        # 价格区间解析：格式如 0-50 / 200-99999，使用区间重叠判断
        if price_range and '-' in price_range:
            try:
                p_min, p_max = price_range.split('-', 1)
                qs = qs.filter(price_min__lte=float(p_max), price_max__gte=float(p_min))
            except ValueError:
                pass

        if education:
            qs = qs.filter(education=education)

        if keyword:
            qs = qs.filter(user__username__contains=keyword)

        # SQLite 不支持 JSONField 的 contains 查询，对科目/年级在 Python 中过滤
        teachers = list(qs.order_by('-avg_rating', '-created_at'))
        if subject:
            teachers = [t for t in teachers if subject in (t.subjects or [])]
        if grade:
            teachers = [t for t in teachers if grade in (t.grade_levels or [])]

        # 排序支持
        if sort_by == 'rating':
            teachers = sorted(teachers, key=lambda t: (t.avg_rating or 0), reverse=True)

        # 有课程 / 有评价
        if has_course == '1':
            teachers = [t for t in teachers if t.teaching_cases and str(t.teaching_cases).strip()]
        if has_review == '1':
            teachers = [t for t in teachers if (t.review_count or 0) > 0]

        from django.core.paginator import Paginator
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 12))
        paginator = Paginator(teachers, page_size)
        page_obj = paginator.get_page(page)

        results = []
        for t in page_obj:
            data = TeacherPublicSerializer(t).data
            data['user_id'] = str(t.user.id) if t.user else None
            results.append(data)

        return api_response({
            'results': results,
            'total': paginator.count,
            'page': page,
            'page_size': page_size,
        })

    @action(methods=['get'], detail=True)
    def retrieve(self, request, pk=None):
        from django.shortcuts import get_object_or_404
        teacher = get_object_or_404(TeacherProfile, id=pk, audit_status='approved')
        data = TeacherPublicSerializer(teacher).data
        data['user_uuid'] = str(teacher.user.id) if teacher.user else None
        data['teaching_cases'] = teacher.teaching_cases
        data['exp_images'] = teacher.exp_images
        return api_response(data)

    @action(methods=['get'], detail=True)
    def schedule(self, request, pk=None):
        from django.shortcuts import get_object_or_404
        teacher = get_object_or_404(TeacherProfile, id=pk)
        schedules = TeacherSchedule.objects.filter(teacher=teacher)
        return api_response(TeacherScheduleSerializer(schedules, many=True).data)

    @action(methods=['post'], detail=False, permission_classes=[IsAuthenticated])
    def apply(self, request):
        from .services import update_user_profile
        # 允许任意已登录用户申请成为教师
        if request.user.role not in ('student', 'parent', 'teacher'):
            return api_error('当前角色无法申请教师入驻')
        # 将用户角色设为教师
        request.user.role = 'teacher'
        request.user.save()
        data = update_user_profile(request.user, request.data)
        return api_response(data)


class ScheduleViewSet(viewsets.ModelViewSet):
    serializer_class = TeacherScheduleSerializer
    permission_classes = [IsAuthenticated, IsTeacher]

    def get_queryset(self):
        teacher = TeacherProfile.objects.get(user=self.request.user)
        return TeacherSchedule.objects.filter(teacher=teacher)

    def perform_create(self, serializer):
        teacher = TeacherProfile.objects.get(user=self.request.user)
        serializer.save(teacher=teacher)


class StudentViewSet(viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]

    @action(methods=['get', 'put'], detail=False)
    def profile(self, request):
        profile, _ = StudentProfile.objects.get_or_create(user=request.user)
        if request.method == 'GET':
            return api_response(StudentProfileSerializer(profile).data)
        serializer = StudentProfileSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return api_response(serializer.data)
        return api_error(serializer.errors)


class FavoriteView(APIView):
    """教师收藏管理"""
    permission_classes = [IsAuthenticated]

    def get(self, request, teacher_id=None):
        """获取收藏列表 或 检查是否已收藏"""
        if teacher_id:
            # 检查是否已收藏
            is_favorited = Favorite.objects.filter(
                user=request.user, teacher_id=teacher_id
            ).exists()
            return api_response({'is_favorited': is_favorited})
        # 收藏列表
        favorites = Favorite.objects.filter(user=request.user).select_related('teacher')
        result = []
        for f in favorites:
            t = f.teacher
            result.append({
                'id': str(f.id),
                'teacher_id': str(t.id),
                'teacher_name': t.user.username,
                'teacher_display_name': getattr(t, 'display_name', '') or t.user.username or '',
                'subject': (t.subjects or [None])[0] if t.subjects else None,
                'avatar': t.user.avatar if hasattr(t.user, 'avatar') else '',
                'price_min': t.price_min,
                'price_max': t.price_max,
                'avg_rating': getattr(t, 'avg_rating', 4.5),
                'created_at': f.created_at.strftime('%Y-%m-%d %H:%M'),
            })
        return api_response({'results': result, 'count': len(result)})

    def post(self, request, teacher_id=None):
        """添加收藏"""
        if not teacher_id:
            teacher_id = request.data.get('teacher_id')
        if not teacher_id:
            return api_error('请提供教师ID')
        try:
            teacher = TeacherProfile.objects.get(id=teacher_id)
        except TeacherProfile.DoesNotExist:
            return api_error('教师不存在')
        favorite, created = Favorite.objects.get_or_create(
            user=request.user, teacher=teacher
        )
        if not created:
            return api_response({'is_favorited': True}, message='已收藏过')
        return api_response({'is_favorited': True}, message='收藏成功')

    def delete(self, request, teacher_id=None):
        """取消收藏"""
        if not teacher_id:
            teacher_id = request.data.get('teacher_id') or request.query_params.get('teacher_id')
        if not teacher_id:
            return api_error('请提供教师ID')
        Favorite.objects.filter(user=request.user, teacher_id=teacher_id).delete()
        return api_response({'is_favorited': False}, message='已取消收藏')


class ShortlistView(APIView):
    """教师备选管理"""
    permission_classes = [IsAuthenticated]

    def get(self, request, teacher_id=None):
        """获取备选列表 或 检查是否已添加备选"""
        if teacher_id:
            is_shortlisted = Shortlist.objects.filter(
                user=request.user, teacher_id=teacher_id
            ).exists()
            return api_response({'is_shortlisted': is_shortlisted})
        shortlists = Shortlist.objects.filter(user=request.user).select_related('teacher')
        result = []
        for s in shortlists:
            t = s.teacher
            result.append({
                'id': str(s.id),
                'teacher_id': str(t.id),
                'teacher_name': t.user.username,
                'teacher_display_name': getattr(t, 'display_name', '') or t.user.username or '',
                'subject': (t.subjects or [None])[0] if t.subjects else None,
                'avatar': t.user.avatar if hasattr(t.user, 'avatar') else '',
                'price_min': t.price_min,
                'price_max': t.price_max,
                'avg_rating': getattr(t, 'avg_rating', 4.5),
                'created_at': s.created_at.strftime('%Y-%m-%d %H:%M'),
            })
        return api_response({'results': result, 'count': len(result)})

    def post(self, request, teacher_id=None):
        """添加备选"""
        if not teacher_id:
            teacher_id = request.data.get('teacher_id')
        if not teacher_id:
            return api_error('请提供教师ID')
        try:
            teacher = TeacherProfile.objects.get(id=teacher_id)
        except TeacherProfile.DoesNotExist:
            return api_error('教师不存在')
        shortlist, created = Shortlist.objects.get_or_create(
            user=request.user, teacher=teacher
        )
        if not created:
            return api_response({'is_shortlisted': True}, message='已添加到备选')
        return api_response({'is_shortlisted': True}, message='添加备选成功')

    def delete(self, request, teacher_id=None):
        """移除备选"""
        if not teacher_id:
            teacher_id = request.data.get('teacher_id') or request.query_params.get('teacher_id')
        if not teacher_id:
            return api_error('请提供教师ID')
        Shortlist.objects.filter(user=request.user, teacher_id=teacher_id).delete()
        return api_response({'is_shortlisted': False}, message='已从备选移除')


class PageContentView(APIView):
    """页面内容API - 公开访问"""
    permission_classes = [AllowAny]

    PAGE_KEYS = {
        'guide': '使用指南',
        'faq': '常见问题',
        'contact': '联系客服',
        'feedback': '意见反馈',
        'about': '平台介绍',
        'teacher_join': '教师入驻',
        'partner': '合作伙伴',
        'careers': '加入我们',
    }

    def get(self, request):
        page_key = request.query_params.get('page')
        if not page_key or page_key not in self.PAGE_KEYS:
            return api_error('无效的页面标识')

        from apps.admin_panel.models import get_config
        title = get_config(f'page_{page_key}_title', self.PAGE_KEYS[page_key])
        content = get_config(f'page_{page_key}_content', '')

        return api_response({
            'title': title,
            'content': content,
            'page_key': page_key,
            'page_label': self.PAGE_KEYS[page_key],
        })

    def get_all(self, request):
        """获取所有页面内容"""
        from apps.admin_panel.models import get_config
        result = {}
        for key, label in self.PAGE_KEYS.items():
            result[key] = {
                'title': get_config(f'page_{key}_title', label),
                'content': get_config(f'page_{key}_content', ''),
                'label': label,
            }
        return api_response(result)

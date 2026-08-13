from rest_framework.views import APIView
from django.db.models import Q
from django.db.models import Sum
from django.core.paginator import Paginator
from django.utils.timezone import now, timedelta
from common.utils.response import api_response, api_error
from common.utils.permissions import IsAdmin
from apps.users.models import User, TeacherProfile, StudentProfile, Child
from apps.users.serializers import ChildSerializer
from apps.appointment.models import Appointment
from apps.order.models import Order
from apps.accounts.models import UserCache
from apps.im_admin.models import UserPunishment, MessageReport
from .utils import log_action, mask_phone

# 用户最近活动视为在线的时间窗口
ONLINE_THRESHOLD = timedelta(minutes=30)


class AdminUserView(APIView):
    """用户管理"""
    permission_classes = [IsAdmin]

    def get(self, request):
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        keyword = request.GET.get('keyword', '')
        role = request.GET.get('role', '')
        status = request.GET.get('status', '')
        is_online = request.GET.get('is_online', '')

        # 管理员不连 IM WebSocket，UserCache 无记录；用 last_login 兜底刷新在线状态
        viewer = request.user
        if viewer.role == 'admin' and (not viewer.last_login or viewer.last_login < now() - timedelta(minutes=5)):
            viewer.last_login = now()
            viewer.save(update_fields=['last_login'])

        qs = User.objects.all().select_related('teacher_profile')
        if keyword:
            qs = qs.filter(
                Q(phone__contains=keyword) |
                Q(id__contains=keyword) |
                Q(username__contains=keyword)
            )
        if role:
            qs = qs.filter(role=role)
        if status:
            qs = qs.filter(status=status)

        qs = qs.order_by('-created_at')

        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)

        # 批量关联 IM 状态（避免 N+1）
        user_ids = [str(u.id) for u in page_obj]
        cache_map = {c.user_id: c for c in UserCache.objects.filter(user_id__in=user_ids)}
        mute_map = {p.user_id: p for p in UserPunishment.objects.filter(
            user_id__in=user_ids, punishment_type='mute', is_active=True
        )}
        ban_map = {p.user_id: p for p in UserPunishment.objects.filter(
            user_id__in=user_ids, punishment_type='ban', is_active=True
        )}

        threshold = now() - ONLINE_THRESHOLD
        results = []
        for u in page_obj:
            tp = getattr(u, 'teacher_profile', None)
            real_name = u.username or ''
            uid = str(u.id)
            cache = cache_map.get(uid)
            # 在线判断：IM UserCache 标记在线 或 最近 30 分钟内有 last_login 活动均视为在线
            # （管理员不连 IM WebSocket，UserCache 可能存在脏记录或缺失，需要 last_login 兜底）
            cache_online = cache.is_online if cache else False
            cache_seen = cache.last_seen_at if cache else None
            recent_login = bool(u.last_login and u.last_login >= threshold)
            is_online_now = cache_online or recent_login
            # 最后活动时间取 UserCache.last_seen_at 与 last_login 的较大值
            seen_candidates = [t for t in [cache_seen, u.last_login] if t]
            last_seen = max(seen_candidates) if seen_candidates else None
            item = {
                'id': u.id, 'real_name': real_name,
                'phone': mask_phone(u.phone or ''), 'role': u.role, 'status': u.status, 'user_id': str(u.id),
                'created_at': u.created_at.isoformat() if u.created_at else '',
                'last_login': u.last_login.isoformat() if u.last_login else None,
                'is_online': is_online_now,
                'last_seen_at': last_seen.isoformat() if last_seen else None,
                'is_muted': uid in mute_map,
                'is_banned': uid in ban_map,
            }
            # 在线状态筛选
            if is_online == 'true' and not item['is_online']:
                continue
            if is_online == 'false' and item['is_online']:
                continue
            if u.role == 'teacher':
                item['teacher_profile'] = {
                    'audit_status': tp.audit_status if tp else '',
                    'id': str(tp.id) if tp else ''
                }
            else:
                item['teacher_profile'] = None
            results.append(item)

        return api_response({
            'results': results, 'total': paginator.count,
            'page': page, 'page_size': page_size
        })

    def put(self, request, pk):
        try:
            user = User.objects.get(id=pk)
        except User.DoesNotExist:
            return api_error('用户不存在', status=404)
        new_status = request.data.get('status', '')
        if new_status not in ('active', 'frozen'):
            return api_error('无效状态')
        user.status = new_status
        user.save()
        log_action(request.user, 'freeze_user', 'user', str(pk),
                   f'用户状态改为: {new_status}', request)
        return api_response({'message': '操作成功'})


class AdminUserDetailView(APIView):
    """用户详情"""
    permission_classes = [IsAdmin]

    def get(self, request, pk):
        try:
            user = User.objects.get(id=pk)
        except User.DoesNotExist:
            return api_error('用户不存在', status=404)

        data = {
            'id': user.id, 'username': user.username, 'phone': mask_phone(user.phone or ''),
            'email': user.email or '', 'role': user.role, 'status': user.status,
            'user_id': str(user.id), 'avatar': user.avatar or '',
            'created_at': user.created_at.isoformat() if user.created_at else ''
        }

        if user.role == 'teacher':
            profile = TeacherProfile.objects.filter(user=user).first()
            if profile:
                from apps.users.serializers import TeacherProfileSerializer
                data['profile'] = TeacherProfileSerializer(profile).data
                data['course_count'] = Appointment.objects.filter(teacher=profile).count()
                data['revenue'] = round(float(
                    Order.objects.filter(teacher=profile, status='payed')
                    .aggregate(total=Sum('amount'))['total'] or 0
                ), 2)
        elif user.role in ('student', 'parent'):
            profile = StudentProfile.objects.filter(user=user).first()
            if profile:
                from apps.users.serializers import StudentProfileSerializer
                data['profile'] = StudentProfileSerializer(profile).data
            data['children'] = ChildSerializer(
                Child.objects.filter(parent=user), many=True
            ).data

        return api_response(data)

    def delete(self, request, pk):
        try:
            user = User.objects.get(id=pk)
        except User.DoesNotExist:
            return api_error('用户不存在', status=404)

        if str(request.user.id) == str(pk):
            return api_error('不能删除当前登录的管理员账号', status=400)

        uid = str(pk)
        username = user.username or user.phone or uid

        # 清理 IM 相关以 user_id 字符串记录的关联数据
        UserCache.objects.filter(user_id=uid).delete()
        UserPunishment.objects.filter(user_id=uid).delete()
        MessageReport.objects.filter(Q(reporter_id=uid) | Q(reported_user_id=uid)).delete()

        # 删除用户，Django 级联删除其他 FK 关联数据
        user.delete()

        log_action(request.user, 'delete_user', 'user', uid,
                   f'删除用户: {username}', request)
        return api_response({'message': '用户已删除'})


class AdminUserRoleView(APIView):
    """修改用户角色"""
    permission_classes = [IsAdmin]

    def put(self, request, pk):
        try:
            user = User.objects.get(id=pk)
        except User.DoesNotExist:
            return api_error('用户不存在', status=404)

        role = request.data.get('role', '')
        if role not in ('student', 'parent', 'teacher', 'admin'):
            return api_error('无效的角色')

        user.role = role
        user.save()
        log_action(request.user, 'change_role', 'user', pk,
                   f'角色改为 {role}', request)
        return api_response({'message': '角色已更新'})

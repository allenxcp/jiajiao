from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from django.utils import timezone
from django.db.models import Count, Max, Q
from datetime import timedelta
from common.utils.response import api_response
from common.utils.permissions import IsAdmin
from apps.users.models import User
from ..models import AccessLog, UserActionLog


class AccessLogSubmitView(APIView):
    """前端页面访问记录提交 - 允许匿名访问"""
    authentication_classes = []  # 跳过 JWT 认证，避免无效 token 触发 401
    permission_classes = [AllowAny]

    def post(self, request):
        path = request.data.get('path', '')[:500]
        url = request.data.get('url', '')[:500]
        referer = request.data.get('referer', '')[:500]

        if not path:
            return api_response({'error': 'path 不能为空'}, code=400)

        # 过滤管理后台访问
        if path.startswith('/admin') or referer.startswith('/admin'):
            return api_response({'message': '后台访问已忽略'})

        AccessLog.objects.create(
            url=url or request.build_absolute_uri()[:500],
            path=path,
            method='GET',
            ip=self._get_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
            referer=referer,
            user=request.user if request.user.is_authenticated else None,
            created_at=timezone.now(),
        )

        return api_response({'message': '记录成功'})

    def _get_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()[:50]
        return request.META.get('REMOTE_ADDR', '')[:50]


class UserActionLogSubmitView(APIView):
    """用户前端操作记录提交 - 需要登录"""
    permission_classes = [AllowAny]

    def post(self, request):
        if not request.user.is_authenticated:
            return api_response({'message': '未登录不记录'})

        action = request.data.get('action', 'other')
        element = request.data.get('element', '')[:200]
        path = request.data.get('path', '')[:500]
        url = request.data.get('url', '')[:500]
        detail = request.data.get('detail') or {}

        if not path:
            return api_response({'error': 'path 不能为空'}, code=400)

        UserActionLog.objects.create(
            user=request.user,
            action=action,
            element=element,
            path=path,
            url=url,
            detail=detail,
            ip=self._get_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
        )

        return api_response({'message': '记录成功'})

    def _get_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()[:50]
        return request.META.get('REMOTE_ADDR', '')[:50]


class UserActionLogListView(APIView):
    """管理员查看用户操作日志 - 按用户归类"""
    permission_classes = [IsAdmin]

    def get(self, request):
        user_id = request.query_params.get('user_id')
        action = request.query_params.get('action')
        date_from = request.query_params.get('date_from')
        page_size = int(request.query_params.get('page_size', 20))

        if user_id:
            # 查看某个用户的详细操作日志
            qs = UserActionLog.objects.filter(user_id=user_id).order_by('-created_at')
            if action:
                qs = qs.filter(action=action)
            if date_from:
                qs = qs.filter(created_at__date__gte=date_from)

            paginator = PageNumberPagination()
            paginator.page_size = page_size
            result = paginator.paginate_queryset(qs, request)
            data = [{
                'id': str(item.id),
                'action': item.action,
                'action_label': item.get_action_display(),
                'element': item.element,
                'path': item.path,
                'url': item.url,
                'detail': item.detail,
                'ip': item.ip,
                'created_at': item.created_at.isoformat(),
            } for item in result]
            return paginator.get_paginated_response(data)

        # 按用户归类：先在 UserActionLog 上聚合得到 user_id 与统计，避免 JOIN+distinct 去重失效
        keyword = request.query_params.get('keyword', '').strip()

        agg_qs = UserActionLog.objects.values('user_id').annotate(
            action_count=Count('id'),
            last_action_at=Max('created_at'),
        ).order_by('-action_count', '-last_action_at')

        if keyword:
            # 关键字过滤需要回查 User
            matched_ids = list(
                User.objects.filter(
                    Q(username__icontains=keyword) |
                    Q(phone__icontains=keyword)
                ).values_list('id', flat=True)
            )
            agg_qs = agg_qs.filter(user_id__in=matched_ids)

        paginator = PageNumberPagination()
        paginator.page_size = page_size
        result = paginator.paginate_queryset(agg_qs, request)

        # 批量拉取这页对应的 User，避免 N+1
        user_ids = [item['user_id'] for item in result]
        users_map = {u.id: u for u in User.objects.filter(id__in=user_ids)}

        data = []
        for item in result:
            u = users_map.get(item['user_id'])
            data.append({
                'id': str(item['user_id']),
                'username': (u.username or u.phone or str(item['user_id'])[:8]) if u else str(item['user_id']),
                'phone': (u.phone or '') if u else '',
                'role': (u.role or '') if u else '',
                'action_count': item['action_count'],
                'last_action_at': item['last_action_at'].isoformat() if item['last_action_at'] else '',
            })
        return paginator.get_paginated_response(data)

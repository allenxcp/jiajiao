from rest_framework.views import APIView
from django.core.paginator import Paginator
from common.utils.response import api_response
from common.utils.permissions import IsAdmin
from ..models import AdminLog


class AdminLogView(APIView):
    """操作日志"""
    permission_classes = [IsAdmin]

    def get(self, request):
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        action = request.GET.get('action', '')
        date_from = request.GET.get('date_from', '')

        qs = AdminLog.objects.select_related('admin').all()
        if action:
            qs = qs.filter(action=action)
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)

        qs = qs.order_by('-created_at')

        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)

        results = [{
            'admin_name': l.admin.username if l.admin else '',
            'action': l.get_action_display(),
            'target_type': l.target_type,
            'target_id': l.target_id,
            'detail': l.detail,
            'ip': l.ip or '',
            'created_at': l.created_at.isoformat(),
        } for l in page_obj]

        return api_response({
            'results': results, 'total': paginator.count,
            'page': page, 'page_size': page_size
        })

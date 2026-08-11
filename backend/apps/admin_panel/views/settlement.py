from rest_framework.views import APIView
from django.core.paginator import Paginator
from common.utils.response import api_response, api_error
from common.utils.permissions import IsAdmin
from apps.order.models import Settlement
from apps.notification.push import NotificationService
from .utils import log_action


class AdminSettlementView(APIView):
    """结算提现"""
    permission_classes = [IsAdmin]

    def get(self, request):
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        status = request.GET.get('status', '')
        teacher_name = request.GET.get('teacher_name', '')

        qs = Settlement.objects.select_related('teacher').all()
        if status:
            qs = qs.filter(status=status)
        if teacher_name:
            qs = qs.filter(teacher__user__username__contains=teacher_name)

        qs = qs.order_by('-created_at')
        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)

        results = [{
            'id': s.id, 'status': s.status,
            'teacher_name': s.teacher.user.username if s.teacher else '',
            'period_start': s.period_start.isoformat() if s.period_start else '',
            'period_end': s.period_end.isoformat() if s.period_end else '',
            'total_income': float(s.total_income or 0),
            'total_commission': float(s.total_commission or 0),
            'net_income': float(s.net_income or 0),
            'created_at': s.created_at.isoformat() if s.created_at else '',
        } for s in page_obj]

        return api_response({
            'results': results, 'total': paginator.count,
            'page': page, 'page_size': page_size
        })

    def post(self, request, pk=None):
        action = request.data.get('action', '')
        remark = request.data.get('remark', '')
        if not pk:
            return api_error('缺少结算ID')

        try:
            s = Settlement.objects.select_related('teacher__user').get(id=pk)
        except Settlement.DoesNotExist:
            return api_error('结算记录不存在', status=404)

        if action not in ('processing', 'paid'):
            return api_error('无效的操作')

        s.status = action
        s.save()

        msg = f'您的提现申请已处理: {remark}' if remark else '您的提现申请已处理'
        if s.teacher and s.teacher.user:
            NotificationService.create(s.teacher.user, 'system', '提现处理通知', msg)

        log_action(request.user, 'refund', 'settlement', str(pk),
                   f'提现处理: {action}, 备注: {remark}', request)
        return api_response({'message': '处理完成', 'status': s.status})

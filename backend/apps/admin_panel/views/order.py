from rest_framework.views import APIView
from django.db.models import Q
from django.core.paginator import Paginator
from common.utils.response import api_response, api_error
from common.utils.permissions import IsAdmin
from apps.order.models import Order
from apps.appointment.models import Appointment
from .utils import log_action, mask_phone


class AdminOrderView(APIView):
    """订单管理"""
    permission_classes = [IsAdmin]

    def get(self, request, pk=None):
        if pk:
            return self._get_detail(pk)

        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        keyword = request.GET.get('keyword', '')
        status = request.GET.get('status', '')
        date_from = request.GET.get('date_from', '')
        date_to = request.GET.get('date_to', '')

        qs = Order.objects.select_related(
            'appointment', 'teacher', 'student', 'parent'
        ).all()

        if keyword:
            qs = qs.filter(
                Q(id__contains=keyword) |
                Q(teacher__user__username__contains=keyword)
            )
        if status:
            qs = qs.filter(status=status)
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)

        qs = qs.order_by('-created_at')

        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)

        results = []
        for o in page_obj:
            results.append({
                'id': o.id,
                'amount': float(o.amount),
                'commission': float(o.commission),
                'teacher_income': float(o.teacher_income),
                'payment_method': o.payment_method or '',
                'status': o.status,
                'transaction_id': o.transaction_id or '',
                'teacher_name': o.teacher.user.username if o.teacher else '',
                'student_name': o.student.username if o.student else '',
                'start_time': o.appointment.start_time.isoformat() if o.appointment and o.appointment.start_time else '',
                'end_time': o.appointment.end_time.isoformat() if o.appointment and o.appointment.end_time else '',
                'meeting_id': o.appointment.meeting_id if o.appointment else '',
                'created_at': o.created_at.isoformat(),
            })

        return api_response({
            'results': results, 'total': paginator.count,
            'page': page, 'page_size': page_size
        })

    def _get_detail(self, pk):
        try:
            o = Order.objects.select_related(
                'appointment', 'teacher', 'teacher__user', 'student', 'parent'
            ).get(id=pk)
        except Order.DoesNotExist:
            return api_error('订单不存在', status=404)

        data = {
            'id': o.id,
            'amount': float(o.amount),
            'commission': float(o.commission),
            'teacher_income': float(o.teacher_income),
            'payment_method': o.payment_method or '',
            'status': o.status,
            'transaction_id': o.transaction_id or '',
            'created_at': o.created_at.isoformat(),
            'updated_at': o.updated_at.isoformat(),
            'teacher': {
                'id': str(o.teacher.id) if o.teacher else '',
                'real_name': o.teacher.user.username if o.teacher else '',
                'phone': mask_phone(o.teacher.user.phone if o.teacher and o.teacher.user else ''),
            } if o.teacher else None,
            'student': {
                'id': o.student.id if o.student else '',
                'username': o.student.username if o.student else '',
                'phone': mask_phone(o.student.phone if o.student else ''),
            } if o.student else None,
            'appointment': {
                'id': o.appointment.id if o.appointment else '',
                'start_time': o.appointment.start_time.isoformat() if o.appointment and o.appointment.start_time else '',
                'end_time': o.appointment.end_time.isoformat() if o.appointment and o.appointment.end_time else '',
                'meeting_id': o.appointment.meeting_id if o.appointment else '',
                'meeting_url': o.appointment.meeting_url if o.appointment else '',
                'status': o.appointment.status if o.appointment else '',
            } if o.appointment else None,
        }
        return api_response(data)


class AdminOrderRefundView(APIView):
    """订单退款"""
    permission_classes = [IsAdmin]

    def post(self, request, pk):
        reason = request.data.get('reason', '管理员操作退款')
        try:
            order = Order.objects.get(id=pk)
        except Order.DoesNotExist:
            return api_error('订单不存在', status=404)

        if order.status != 'payed':
            return api_error('仅已支付订单可退款')

        order.status = 'refunded'
        order.save()

        if order.appointment:
            order.appointment.status = 'canceled'
            order.appointment.save()

        log_action(request.user, 'refund', 'order', pk,
                   f'退款原因: {reason}', request)

        return api_response({'message': '退款处理完成', 'status': order.status})

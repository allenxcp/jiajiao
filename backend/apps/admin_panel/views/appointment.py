from rest_framework.views import APIView
from django.core.paginator import Paginator
from common.utils.response import api_response, api_error
from common.utils.permissions import IsAdmin
from apps.appointment.models import Appointment
from apps.order.models import Order
from .utils import log_action, mask_phone


class AdminAppointmentView(APIView):
    """预约管理"""
    permission_classes = [IsAdmin]

    def get(self, request, pk=None):
        if pk:
            return self._get_detail(pk)

        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        status = request.GET.get('status', '')
        teacher_name = request.GET.get('teacher_name', '')
        student_name = request.GET.get('student_name', '')
        date_from = request.GET.get('date_from', '')
        date_to = request.GET.get('date_to', '')

        qs = Appointment.objects.select_related('teacher', 'student').all()
        if status:
            qs = qs.filter(status=status)
        if teacher_name:
            qs = qs.filter(teacher__user__username__contains=teacher_name)
        if student_name:
            qs = qs.filter(student__username__contains=student_name)
        if date_from:
            qs = qs.filter(start_time__date__gte=date_from)
        if date_to:
            qs = qs.filter(start_time__date__lte=date_to)

        qs = qs.order_by('-created_at')
        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)

        results = [{
            'id': a.id, 'start_time': a.start_time.isoformat() if a.start_time else '',
            'end_time': a.end_time.isoformat() if a.end_time else '',
            'status': a.status, 'is_trial': a.is_trial,
            'teacher_name': a.teacher.user.username if a.teacher else '',
            'teacher_phone': mask_phone(a.teacher.user.phone if a.teacher and a.teacher.user else ''),
            'student_name': a.student.username if a.student else '',
            'student_phone': mask_phone(a.student.phone if a.student else ''),
            'meeting_id': a.meeting_id, 'meeting_url': a.meeting_url,
            'remark': a.remark, 'cancel_reason': a.cancel_reason,
            'created_at': a.created_at.isoformat() if a.created_at else '',
        } for a in page_obj]

        return api_response({
            'results': results, 'total': paginator.count,
            'page': page, 'page_size': page_size
        })

    def _get_detail(self, pk):
        try:
            a = Appointment.objects.select_related('teacher__user', 'student').get(id=pk)
        except Appointment.DoesNotExist:
            return api_error('预约不存在', status=404)

        data = {
            'id': a.id, 'start_time': a.start_time.isoformat() if a.start_time else '',
            'end_time': a.end_time.isoformat() if a.end_time else '',
            'status': a.status, 'is_trial': a.is_trial,
            'meeting_id': a.meeting_id, 'meeting_password': a.meeting_password,
            'meeting_url': a.meeting_url, 'actual_duration': a.actual_duration,
            'remark': a.remark, 'cancel_reason': a.cancel_reason,
            'teacher': {
                'id': a.teacher.id if a.teacher else '',
                'real_name': a.teacher.user.username if a.teacher else '',
                'phone': mask_phone(a.teacher.user.phone if a.teacher and a.teacher.user else ''),
            } if a.teacher else None,
            'student': {
                'id': a.student.id if a.student else '',
                'username': a.student.username if a.student else '',
                'phone': mask_phone(a.student.phone if a.student else ''),
            } if a.student else None,
            'created_at': a.created_at.isoformat() if a.created_at else '',
        }
        return api_response(data)


class AdminAppointmentInterveneView(APIView):
    """预约介入处理"""
    permission_classes = [IsAdmin]

    def post(self, request, pk):
        remark = request.data.get('remark', '管理员介入')
        try:
            apt = Appointment.objects.get(id=pk)
        except Appointment.DoesNotExist:
            return api_error('预约不存在', status=404)

        apt.status = 'canceled'
        apt.cancel_reason = f'管理员介入: {remark}'
        apt.save()

        order = Order.objects.filter(appointment=apt, status='payed').first()
        if order:
            order.status = 'refunded'
            order.save()

        log_action(request.user, 'intervene_appointment', 'appointment', str(pk),
                   f'介入处理: {remark}', request)
        return api_response({'message': '已处理'})

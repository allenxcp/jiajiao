from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from common.utils.response import api_response, api_error
from .client import TencentMeetingClient
from apps.appointment.models import Appointment


class MeetingViewSet(viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]

    @action(methods=['post'], detail=False)
    def create(self, request, appointment_id=None):
        try:
            appointment = Appointment.objects.get(id=appointment_id)
        except Appointment.DoesNotExist:
            return api_error('预约不存在')
        teacher = appointment.teacher
        subject = f'{teacher.user.username} - 一对一辅导'
        result = TencentMeetingClient.create_meeting(
            subject=subject,
            start_time=appointment.start_time.strftime('%Y-%m-%d %H:%M:%S'),
            end_time=appointment.end_time.strftime('%Y-%m-%d %H:%M:%S'),
        )
        appointment.meeting_id = result['meeting_id']
        appointment.meeting_password = result['password']
        appointment.meeting_url = result['join_url']
        appointment.save()
        return api_response(result, status=status.HTTP_201_CREATED)

    @action(methods=['get'], detail=False)
    def info(self, request, appointment_id=None):
        try:
            a = Appointment.objects.get(id=appointment_id)
        except Appointment.DoesNotExist:
            return api_error('预约不存在')
        return api_response({
            'meeting_id': a.meeting_id,
            'password': a.meeting_password,
            'join_url': a.meeting_url,
        })

    @action(methods=['get'], detail=False)
    def status(self, request, appointment_id=None):
        try:
            a = Appointment.objects.get(id=appointment_id)
        except Appointment.DoesNotExist:
            return api_error('预约不存在')
        return api_response({'meeting_id': a.meeting_id, 'appointment_status': a.status})

"""Async tasks for appointment flow."""
from celery import shared_task
import logging

logger = logging.getLogger(__name__)


@shared_task
def create_meeting_task(appointment_id):
    """异步创建腾讯会议"""
    try:
        from apps.appointment.models import Appointment
        from apps.meeting.client import TencentMeetingClient
        appointment = Appointment.objects.select_related('teacher').get(id=appointment_id)
        result = TencentMeetingClient.create_meeting(
            subject=f'{appointment.teacher.user.username} - 一对一辅导',
            start_time=appointment.start_time.strftime('%Y-%m-%d %H:%M:%S'),
            end_time=appointment.end_time.strftime('%Y-%m-%d %H:%M:%S'),
        )
        appointment.meeting_id = result['meeting_id']
        appointment.meeting_password = result['password']
        appointment.meeting_url = result['join_url']
        appointment.save(update_fields=['meeting_id', 'meeting_password', 'meeting_url'])
        logger.info(f'Meeting created for appointment {appointment_id}')
    except Exception as e:
        logger.error(f'Failed to create meeting for appointment {appointment_id}: {e}')


@shared_task
def create_order_task(appointment_id):
    """确认预约后异步创建订单"""
    try:
        from apps.appointment.models import Appointment
        from apps.order.services import create_order_for_appointment
        appointment = Appointment.objects.select_related('teacher', 'student', 'parent').get(id=appointment_id)
        create_order_for_appointment(appointment)
        logger.info(f'Order created for appointment {appointment_id}')
    except Exception as e:
        logger.error(f'Failed to create order for appointment {appointment_id}: {e}')

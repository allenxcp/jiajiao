from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError
from django.db import models as db_models
from common.utils.response import api_response, api_error
from common.utils.permissions import IsTeacher
from .models import Appointment
from .serializers import AppointmentSerializer
from apps.users.models import TeacherProfile
from apps.notification.push import NotificationService
from .services import confirm_appointment, cancel_appointment, check_time_conflict


class AppointmentViewSet(viewsets.ModelViewSet):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role in ('student', 'parent'):
            return Appointment.objects.filter(
                db_models.Q(student=user) | db_models.Q(parent=user)
            ).select_related('teacher', 'child')
        elif user.role == 'teacher':
            try:
                teacher = TeacherProfile.objects.get(user=user)
                return Appointment.objects.filter(teacher=teacher).select_related('student', 'parent', 'child')
            except TeacherProfile.DoesNotExist:
                return Appointment.objects.none()
        return Appointment.objects.none()

    def create(self, request, *args, **kwargs):
        """创建预约，支持多个 slot 合并为一条预约记录"""
        from .services import check_slots_conflict, _slot_to_datetime

        teacher_id = request.data.get('teacher_id')
        slots = request.data.get('slots')

        if teacher_id and isinstance(slots, list) and slots:
            conflicts = check_slots_conflict(teacher_id, request.user, slots)
            if conflicts:
                return api_response({
                    'conflict': True,
                    'conflicts': conflicts,
                    'message': '、'.join([c['message'] for c in conflicts]),
                }, message='时间冲突，请选择其他时间')

        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        from .services import check_slots_conflict, _slot_to_datetime

        teacher_id = self.request.data.get('teacher_id')
        slots = self.request.data.get('slots', [])

        if isinstance(slots, list) and slots:
            conflicts = check_slots_conflict(teacher_id, self.request.user, slots)
            if conflicts:
                raise ValidationError('所选时段存在冲突')

            # 用第一个 slot 填充 start_time/end_time 保持兼容
            first_start, first_end = _slot_to_datetime(slots[0])
            teacher = TeacherProfile.objects.get(id=teacher_id)
            user = self.request.user

            if user.role == 'parent':
                appointment = serializer.save(
                    parent=user, teacher=teacher,
                    start_time=first_start, end_time=first_end, slots=slots
                )
            else:
                appointment = serializer.save(
                    student=user, teacher=teacher,
                    start_time=first_start, end_time=first_end, slots=slots
                )

            # 通知老师有新预约
            time_desc = ', '.join([f"{s['date']} {s['start_time']}-{s['end_time']}" for s in slots])
            NotificationService.create(
                teacher.user, 'appointment', '收到新预约',
                f'您有一个新的预约请求，时间：{time_desc}'
            )
        else:
            # 兼容旧格式
            start_time = serializer.validated_data['start_time']
            end_time = serializer.validated_data['end_time']

            if check_time_conflict(teacher_id, start_time, end_time):
                raise ValidationError('该时间段教师已有预约')

            teacher = TeacherProfile.objects.get(id=teacher_id)
            user = self.request.user
            if user.role == 'parent':
                appointment = serializer.save(parent=user, teacher=teacher)
            else:
                appointment = serializer.save(student=user, teacher=teacher)

            NotificationService.create(
                teacher.user, 'appointment', '收到新预约',
                f'您有一个新的预约请求，时间：{start_time.strftime("%m月%d日 %H:%M")} - {end_time.strftime("%H:%M")}'
            )

    @action(methods=['post'], detail=True, permission_classes=[IsAuthenticated, IsTeacher])
    def confirm(self, request, pk=None):
        appointment = self.get_object()
        try:
            confirm_appointment(appointment, request.user)
        except PermissionError as e:
            return api_error(str(e))
        except ValueError as e:
            return api_error(str(e))
        return api_response({'message': '预约已确认'})

    @action(methods=['post'], detail=True, permission_classes=[IsAuthenticated])
    def cancel(self, request, pk=None):
        appointment = self.get_object()
        reason = request.data.get('reason', '')
        try:
            cancel_appointment(appointment, request.user, reason)
        except ValueError as e:
            return api_error(str(e))
        return api_response({'message': '预约已取消'})

    @action(methods=['get'], detail=False)
    def calendar(self, request):
        """课表日历数据"""
        appointments = self.get_queryset().filter(status__in=('confirmed', 'completed'))
        events = []
        for a in appointments:
            events.append({
                'id': a.id,
                'title': f'{a.teacher.user.username}' if request.user.role != 'teacher' else (a.student.username if a.student else '学生'),
                'start': a.start_time.isoformat(),
                'end': a.end_time.isoformat(),
                'status': a.status,
            })
        return api_response(events)

    @action(methods=['get'], detail=False)
    def teacher_booked_slots(self, request):
        """获取指定教师在指定日期已占用的时段"""
        teacher_id = request.query_params.get('teacher_id')
        date = request.query_params.get('date')

        if not teacher_id or not date:
            return api_error('缺少参数', status=400)

        try:
            from datetime import datetime
            date_obj = datetime.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            return api_error('日期格式错误', status=400)

        # 旧数据：start_time/end_time
        booked_slots = Appointment.objects.filter(
            teacher_id=teacher_id,
            start_time__date=date_obj,
            end_time__date=date_obj,
        ).exclude(status='canceled').values('start_time', 'end_time')

        result = []
        for slot in booked_slots:
            result.append({
                'start_time': slot['start_time'].strftime('%H:%M'),
                'end_time': slot['end_time'].strftime('%H:%M'),
            })

        # 新数据：slots JSONField
        slot_appointments = Appointment.objects.filter(
            teacher_id=teacher_id,
        ).exclude(status='canceled').exclude(slots__isnull=True)

        for appt in slot_appointments:
            for s in (appt.slots or []):
                if s.get('date') == date:
                    result.append({
                        'start_time': s['start_time'],
                        'end_time': s['end_time'],
                    })

        return api_response({'booked_slots': result})

"""预约业务逻辑层 — 从 views.py 下沉"""
from rest_framework.exceptions import ValidationError
from apps.appointment.models import Appointment
from apps.users.models import TeacherProfile
from apps.notification.push import NotificationService


def confirm_appointment(appointment, teacher_user):
    """教师确认预约 — 状态变更+异步任务+通知"""
    try:
        teacher = TeacherProfile.objects.get(user=teacher_user)
    except TeacherProfile.DoesNotExist:
        raise ValueError('教师资料不存在')

    if appointment.teacher_id != teacher.id:
        raise PermissionError('无权操作此预约')
    if appointment.status != 'pending':
        raise ValueError('当前状态不可确认')

    appointment.status = 'confirmed'
    appointment.save()

    # 异步创建腾讯会议和订单
    from tasks.appointment_tasks import create_meeting_task, create_order_task
    create_meeting_task.delay(appointment.id)
    create_order_task.delay(appointment.id)

    # 通知学生/家长
    target = appointment.student or appointment.parent
    if target:
        time_desc = ''
        if appointment.slots and len(appointment.slots) > 0:
            time_desc = ', '.join([f"{s['date']} {s['start_time']}-{s['end_time']}" for s in appointment.slots])
        else:
            time_desc = f"{appointment.start_time.strftime('%m月%d日 %H:%M')} - {appointment.end_time.strftime('%H:%M')}"
        NotificationService.create(
            target, 'appointment', '预约已确认',
            f'教师{teacher.user.username}已确认您的预约，上课时间：{time_desc}'
        )
    return appointment


def cancel_appointment(appointment, user, reason=''):
    """取消预约 — 状态变更+通知对方"""
    if appointment.status not in ('pending', 'confirmed'):
        raise ValueError('当前状态不可取消')

    appointment.status = 'canceled'
    appointment.cancel_reason = reason
    appointment.save()

    # 确定通知对象
    if user.role in ('student', 'parent'):
        target = appointment.teacher.user
    elif user.role == 'teacher':
        target = appointment.student or appointment.parent
    else:
        target = None

    if target:
        NotificationService.create(
            target, 'appointment', '预约已取消',
            f'预约已被取消，原因：{reason}' if reason else '预约已被取消'
        )
    return appointment


def check_time_conflict(teacher_id, start_time, end_time):
    """检查教师时间冲突"""
    return Appointment.objects.filter(
        teacher_id=teacher_id,
        start_time__lt=end_time,
        end_time__gt=start_time,
    ).exclude(status='canceled').exists()


def _slot_to_datetime(slot):
    """将 slot 字典转换为 datetime 范围"""
    from datetime import datetime
    date = slot.get('date')
    start = slot.get('start_time')
    end = slot.get('end_time')
    if not (date and start and end):
        return None, None
    start_dt = datetime.strptime(f"{date} {start}", '%Y-%m-%d %H:%M')
    end_dt = datetime.strptime(f"{date} {end}", '%Y-%m-%d %H:%M')
    return start_dt, end_dt


def _check_slot_conflicts(teacher_id, user, start_dt, end_dt):
    """检查单个 slot 是否与已有预约冲突，返回冲突列表"""
    from django.db import models as db_models
    conflicts = []

    # 旧数据：start_time/end_time 直接存储
    teacher_conflicts = Appointment.objects.filter(
        teacher_id=teacher_id,
        start_time__lt=end_dt,
        end_time__gt=start_dt,
    ).exclude(status='canceled').values('start_time', 'end_time')

    for c in teacher_conflicts:
        conflicts.append({
            'type': 'teacher',
            'message': f"教师该时段已有预约：{c['start_time'].strftime('%m月%d日 %H:%M')} - {c['end_time'].strftime('%H:%M')}",
        })

    user_conflicts = Appointment.objects.filter(
        db_models.Q(student=user) | db_models.Q(parent=user),
        start_time__lt=end_dt,
        end_time__gt=start_dt,
    ).exclude(status='canceled').values('start_time', 'end_time')

    for c in user_conflicts:
        conflicts.append({
            'type': 'self',
            'message': f"您该时段已有预约：{c['start_time'].strftime('%m月%d日 %H:%M')} - {c['end_time'].strftime('%H:%M')}",
        })

    # 新数据：slots JSONField 中存储的时段
    teacher_slot_conflicts = Appointment.objects.filter(
        teacher_id=teacher_id,
    ).exclude(status='canceled').exclude(slots__isnull=True)

    for appt in teacher_slot_conflicts:
        for s in (appt.slots or []):
            s_start, s_end = _slot_to_datetime(s)
            if s_start and s_end and s_start < end_dt and s_end > start_dt:
                conflicts.append({
                    'type': 'teacher',
                    'message': f"教师该时段已有预约：{s_start.strftime('%m月%d日 %H:%M')} - {s_end.strftime('%H:%M')}",
                })

    user_slot_conflicts = Appointment.objects.filter(
        db_models.Q(student=user) | db_models.Q(parent=user),
    ).exclude(status='canceled').exclude(slots__isnull=True)

    for appt in user_slot_conflicts:
        for s in (appt.slots or []):
            s_start, s_end = _slot_to_datetime(s)
            if s_start and s_end and s_start < end_dt and s_end > start_dt:
                conflicts.append({
                    'type': 'self',
                    'message': f"您该时段已有预约：{s_start.strftime('%m月%d日 %H:%M')} - {s_end.strftime('%H:%M')}",
                })

    return conflicts


def check_slots_conflict(teacher_id, user, slots):
    """检查多个 slot 是否冲突，返回所有冲突信息"""
    all_conflicts = []
    for slot in slots:
        start_dt, end_dt = _slot_to_datetime(slot)
        if not start_dt or not end_dt:
            continue
        all_conflicts.extend(_check_slot_conflicts(teacher_id, user, start_dt, end_dt))
    return all_conflicts

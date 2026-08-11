"""需求业务逻辑层 — 从 views.py 下沉"""
from rest_framework import status
from common.utils.response import api_response, api_error
from apps.demand.models import TutorDemand, DemandResponse
from apps.demand.serializers import DemandSerializer, DemandResponseSerializer
from apps.users.models import TeacherProfile
from apps.notification.push import NotificationService


def respond_to_demand(demand, teacher_user, message='', is_public=True):
    """教师响应需求 — 创建响应+发通知"""
    if teacher_user.role != 'teacher':
        raise ValueError('仅教师角色可响应需求')

    try:
        teacher = TeacherProfile.objects.get(user=teacher_user)
    except TeacherProfile.DoesNotExist:
        raise ValueError('请先完成教师入驻')

    if teacher.audit_status != 'approved':
        raise ValueError('您的教师资料尚未通过审核，请先完成实名认证和资料完善')

    if DemandResponse.objects.filter(demand=demand, teacher=teacher).exists():
        raise ValueError('您已响应过此需求')

    resp = DemandResponse.objects.create(
        demand=demand, teacher=teacher, message=message, is_public=is_public
    )

    # 通知中包含响应内容
    teacher_display = teacher.user.username or '教师'
    notif_content = f'教师{teacher_display}响应了您的辅导需求'
    if message:
        notif_content += f'，留言：{message}'
    NotificationService.create(
        demand.user, 'demand', '有教师响应了您的需求', notif_content,
        related_id=str(resp.id)
    )
    return resp


def save_draft(user, data):
    """保存需求草稿：草稿状态为暂存"""
    data = data.copy()
    data['status'] = '暂存'
    data['audit_status'] = 'pending'
    draft = TutorDemand.objects.filter(user=user, status='暂存').first()
    if draft:
        serializer = DemandSerializer(draft, data=data)
    else:
        serializer = DemandSerializer(data=data)
    if serializer.is_valid():
        serializer.save(user=user)
        return serializer.data
    raise ValueError(serializer.errors)

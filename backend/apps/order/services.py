"""订单业务逻辑层 — 从 views.py 下沉"""
import time
import uuid
import logging
from django.db import models
from apps.order.models import Order, Settlement
from apps.users.models import TeacherProfile

logger = logging.getLogger(__name__)


def generate_order_id():
    """生成唯一订单号"""
    return f"JJ{time.strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"


def create_order_for_appointment(appointment):
    """为预约创建订单 — 供 appointment/tasks 调用"""
    teacher = appointment.teacher
    amount = float(teacher.price_min) if teacher.price_min else 0

    # 佣金率优先从 SystemConfig 表读取（与后台展示一致），fallback 到 settings
    from apps.admin_panel.models import get_config
    try:
        commission_rate = float(get_config('commission_rate', '20'))
    except Exception:
        from django.conf import settings
        commission_rate = getattr(settings, 'PLATFORM_COMMISSION_RATE', 20)

    commission = round(amount * commission_rate / 100, 2)
    teacher_income = round(amount - commission, 2)

    order = Order.objects.create(
        id=generate_order_id(),
        appointment=appointment,
        student=appointment.student,
        parent=appointment.parent,
        teacher=teacher,
        amount=amount,
        commission=commission,
        teacher_income=teacher_income,
        status='pending',
    )
    return order


def pay_order(order, payment_method='wechat'):
    """支付订单 — 状态机变更"""
    if order.status != 'pending':
        raise ValueError('订单状态不可支付')
    order.status = 'payed'
    order.payment_method = payment_method
    order.transaction_id = f"TXN{uuid.uuid4().hex[:16].upper()}"
    order.save()
    return order


def withdraw_settlements(user):
    """教师提现申请"""
    if user.role != 'teacher':
        raise PermissionError('仅教师可申请提现')

    try:
        teacher = TeacherProfile.objects.get(user=user)
    except TeacherProfile.DoesNotExist:
        raise ValueError('教师资料不存在')

    settlements = Settlement.objects.filter(teacher=teacher, status='pending')
    total = settlements.aggregate(total=models.Sum('net_income'))['total'] or 0
    if total <= 0:
        raise ValueError('没有可提现的金额')

    settlements.update(status='processing')
    return float(total)


def get_teacher_income(teacher):
    """获取教师收入统计"""
    orders = Order.objects.filter(teacher=teacher, status='payed')
    total_income = sum(float(o.teacher_income) for o in orders)
    pending = Settlement.objects.filter(
        teacher=teacher, status__in=('pending', 'processing')
    ).aggregate(total=models.Sum('net_income'))['total'] or 0
    return {
        'total_income': round(total_income, 2),
        'pending_withdraw': round(float(pending), 2),
        'completed_orders': orders.count(),
    }

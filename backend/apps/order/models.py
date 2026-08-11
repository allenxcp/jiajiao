from django.db import models
import uuid


class Order(models.Model):
    STATUS_CHOICES = [('pending', '待支付'), ('payed', '已支付'), ('completed', '已完成'), ('refunded', '已退款')]

    id = models.CharField('订单号', max_length=32, primary_key=True)
    appointment = models.OneToOneField('appointment.Appointment', on_delete=models.CASCADE, related_name='order', verbose_name='预约')
    student = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='student_orders', verbose_name='学生')
    parent = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='parent_orders', verbose_name='家长')
    teacher = models.ForeignKey('users.TeacherProfile', on_delete=models.CASCADE, related_name='orders', verbose_name='教师')
    amount = models.DecimalField('订单金额', max_digits=10, decimal_places=2)
    commission = models.DecimalField('平台佣金', max_digits=10, decimal_places=2, default=0)
    teacher_income = models.DecimalField('教师收入', max_digits=10, decimal_places=2, default=0)
    payment_method = models.CharField('支付方式', max_length=20, blank=True, null=True)
    transaction_id = models.CharField('交易号', max_length=64, blank=True, null=True)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default='pending')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orders'
        verbose_name = '订单'
        verbose_name_plural = verbose_name


class Settlement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    STATUS_CHOICES = [('pending', '待提现'), ('processing', '处理中'), ('paid', '已打款')]

    teacher = models.ForeignKey('users.TeacherProfile', on_delete=models.CASCADE, related_name='settlements', verbose_name='教师')
    period_start = models.DateField('开始日期')
    period_end = models.DateField('结束日期')
    total_income = models.DecimalField('总收入', max_digits=10, decimal_places=2, default=0)
    total_commission = models.DecimalField('总佣金', max_digits=10, decimal_places=2, default=0)
    net_income = models.DecimalField('净收入', max_digits=10, decimal_places=2, default=0)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default='pending')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'settlements'
        verbose_name = '结算账单'
        verbose_name_plural = verbose_name

from django.db import models
import uuid


class Appointment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    STATUS_CHOICES = [
        ('pending', '待确认'),
        ('confirmed', '已确认'),
        ('completed', '已完成'),
        ('canceled', '已取消'),
    ]

    student = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='student_appointments', verbose_name='学生')
    parent = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='parent_appointments', verbose_name='家长')
    child = models.ForeignKey('users.Child', on_delete=models.SET_NULL, null=True, blank=True, verbose_name='孩子')
    teacher = models.ForeignKey('users.TeacherProfile', on_delete=models.CASCADE, related_name='appointments', verbose_name='教师')
    start_time = models.DateTimeField('开始时间', blank=True, null=True)
    end_time = models.DateTimeField('结束时间', blank=True, null=True)
    slots = models.JSONField('预约时段', blank=True, null=True, default=list, help_text='多个预约时间段，如 [{"date":"2026-07-19","start_time":"14:00","end_time":"15:00"}, ...]')
    is_trial = models.BooleanField('是否试课', default=False)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default='pending')
    meeting_id = models.CharField('腾讯会议ID', max_length=50, blank=True, null=True)
    meeting_password = models.CharField('会议密码', max_length=20, blank=True, null=True)
    meeting_url = models.CharField('入会链接', max_length=255, blank=True, null=True)
    actual_duration = models.IntegerField('实际时长(分钟)', blank=True, null=True)
    remark = models.TextField('备注', blank=True, null=True)
    cancel_reason = models.TextField('取消原因', blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'appointments'
        verbose_name = '预约'
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=['teacher', 'start_time']),
            models.Index(fields=['student']),
            models.Index(fields=['parent']),
            models.Index(fields=['status']),
        ]

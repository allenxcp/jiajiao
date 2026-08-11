from django.db import models
import uuid


class TutorDemand(models.Model):
    STATUS_CHOICES = [
        ('暂存', '暂存'), ('审核中', '审核中'), ('拒绝', '拒绝'),
        ('寻找中', '寻找中'), ('上课中', '上课中'), ('结束', '结束'),
    ]
    AUDIT_STATUS_CHOICES = [('pending', '待审核'), ('approved', '已通过'), ('rejected', '已拒绝')]
    WORK_TYPE_CHOICES = [('不限', '不限'), ('兼职', '兼职'), ('全职', '全职')]
    GENDER_CHOICES = [('不限', '不限'), ('男', '男'), ('女', '女')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='demands', verbose_name='用户')
    subject = models.CharField('科目', max_length=50)
    grade_level = models.CharField('年级', max_length=20)
    title = models.CharField('需求标题', max_length=100, blank=True, null=True)
    description = models.TextField('需求描述', blank=True, null=True)
    budget_min = models.IntegerField('预算下限', blank=True, null=True)
    budget_max = models.IntegerField('预算上限', blank=True, null=True)
    work_type = models.CharField('工作性质', max_length=10, choices=WORK_TYPE_CHOICES, default='不限')
    gender = models.CharField('性别要求', max_length=10, choices=GENDER_CHOICES, default='不限')
    preferred_time = models.JSONField('可排课时段', default=list, blank=True, null=True)
    images = models.JSONField('图片', default=list, blank=True)
    is_urgent = models.BooleanField('是否紧急', default=False)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default='审核中')
    audit_status = models.CharField('审核状态', max_length=10, choices=AUDIT_STATUS_CHOICES, default='pending')
    audit_remark = models.TextField('审核备注', blank=True, null=True)
    view_count = models.IntegerField('浏览次数', default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tutor_demands'
        verbose_name = '辅导需求'
        verbose_name_plural = verbose_name
        indexes = [models.Index(fields=['status', 'subject', 'grade_level'])]


class DemandResponse(models.Model):
    STATUS_CHOICES = [('pending', '待响应'), ('accepted', '已接受'), ('rejected', '已拒绝')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    demand = models.ForeignKey(TutorDemand, on_delete=models.CASCADE, related_name='responses', verbose_name='需求')
    teacher = models.ForeignKey('users.TeacherProfile', on_delete=models.CASCADE, verbose_name='教师')
    message = models.TextField('响应消息', blank=True, null=True)
    is_public = models.BooleanField('是否公开', default=True)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default='pending')

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'demand_responses'
        verbose_name = '需求响应'
        verbose_name_plural = verbose_name
        unique_together = [['demand', 'teacher']]

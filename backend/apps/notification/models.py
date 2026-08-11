from django.db import models
import uuid


class Notification(models.Model):
    NOTIFY_TYPES = [('system', '系统'), ('appointment', '预约'), ('course', '课程'), ('review', '评价'), ('demand', '需求')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='notifications', verbose_name='用户')
    type = models.CharField('类型', max_length=20, choices=NOTIFY_TYPES, default='system')
    title = models.CharField('标题', max_length=200)
    content = models.TextField('内容', blank=True, null=True)
    related_id = models.CharField('关联ID', max_length=64, blank=True, null=True)
    source_announcement_id = models.CharField('来源公告ID', max_length=64, blank=True, null=True)
    is_read = models.BooleanField('是否已读', default=False)

    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'notifications'
        verbose_name = '通知'
        verbose_name_plural = verbose_name
        indexes = [models.Index(fields=['user', 'is_read'])]

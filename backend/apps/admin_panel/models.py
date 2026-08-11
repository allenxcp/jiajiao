from django.db import models
import uuid


class SystemConfig(models.Model):
    """系统配置表 - 键值对存储"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField('配置键', max_length=50, unique=True)
    value = models.TextField('配置值')
    description = models.TextField('描述', blank=True, null=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'system_configs'
        verbose_name = '系统配置'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.key} = {self.value}'


class Announcement(models.Model):
    """平台公告"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField('标题', max_length=200)
    content = models.TextField('内容')
    target_role = models.CharField('推送范围', max_length=20, default='all',
                                   choices=[('all', '全站'), ('student', '学生/家长'), ('teacher', '教师'), ('specific', '具体个人')])
    target_user_ids = models.JSONField('指定用户ID列表', default=list, blank=True)
    status = models.CharField('状态', max_length=10, default='draft',
                              choices=[('draft', '编辑'), ('pushed', '已推送'), ('revoked', '已撤销')])
    is_active = models.BooleanField('是否启用', default=True)
    pushed_at = models.DateTimeField('推送时间', blank=True, null=True)
    sent_count = models.IntegerField('推送成功数', default=0)
    failed_count = models.IntegerField('推送失败数', default=0)
    created_by = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, verbose_name='发布人')
    created_at = models.DateTimeField('发布时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'announcements'
        verbose_name = '公告'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']


class AnnouncementReceipt(models.Model):
    """公告阅读回执"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    announcement = models.ForeignKey(Announcement, on_delete=models.CASCADE, related_name='receipts')
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='announcement_receipts')
    is_read = models.BooleanField('是否已读', default=False)
    read_at = models.DateTimeField('阅读时间', blank=True, null=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'announcement_receipts'
        unique_together = [('announcement', 'user')]


class AdminLog(models.Model):
    """管理员操作日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ACTION_CHOICES = [
        ('audit_teacher', '审核教师'),
        ('freeze_user', '冻结/解冻用户'),
        ('update_config', '修改配置'),
        ('refund', '退款处理'),
        ('ban_demand', '下架需求'),
        ('intervene_appointment', '介入预约'),
        ('broadcast', '消息群发'),
        ('change_role', '修改角色'),
    ]

    admin = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, verbose_name='操作人')
    action = models.CharField('操作类型', max_length=50, choices=ACTION_CHOICES)
    target_type = models.CharField('对象类型', max_length=50)
    target_id = models.CharField('对象ID', max_length=100)
    detail = models.TextField('操作详情', blank=True, null=True)
    ip = models.CharField('IP地址', max_length=50, blank=True, null=True)
    created_at = models.DateTimeField('操作时间', auto_now_add=True)

    class Meta:
        db_table = 'admin_logs'
        verbose_name = '操作日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']


class Feedback(models.Model):
    """用户反馈"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='feedbacks', verbose_name='用户', blank=True, null=True)
    content = models.TextField('反馈内容')
    contact = models.CharField('联系方式', max_length=100, blank=True, null=True)
    status = models.CharField('状态', max_length=10, default='pending',
                              choices=[('pending', '待处理'), ('replied', '已回复'), ('resolved', '已解决')])
    reply = models.TextField('回复内容', blank=True, null=True)
    replied_by = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True,
                                   related_name='feedback_replies', verbose_name='回复人')
    replied_at = models.DateTimeField('回复时间', blank=True, null=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'feedbacks'
        verbose_name = '用户反馈'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.content[:30]}'


class AccessLog(models.Model):
    """网站访问日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    url = models.CharField('访问URL', max_length=500)
    path = models.CharField('访问路径', max_length=500, db_index=True)
    method = models.CharField('请求方法', max_length=10)
    ip = models.CharField('IP地址', max_length=50, blank=True, null=True)
    user_agent = models.CharField('User-Agent', max_length=500, blank=True, null=True)
    referer = models.CharField('来源页面', max_length=500, blank=True, null=True)
    user = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, blank=True, verbose_name='用户')
    created_at = models.DateTimeField('访问时间', auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'access_logs'
        verbose_name = '访问日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['path', 'created_at']),
            models.Index(fields=['created_at']),
        ]


class UserActionLog(models.Model):
    """用户前端操作日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ACTION_TYPES = [
        ('page_view', '页面访问'),
        ('click', '点击'),
        ('login', '登录'),
        ('logout', '退出'),
        ('submit', '提交表单'),
        ('favorite', '收藏'),
        ('shortlist', '加入备选'),
        ('appointment', '预约'),
        ('demand', '发布需求'),
        ('other', '其他'),
    ]

    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='action_logs', verbose_name='用户')
    action = models.CharField('操作类型', max_length=20, choices=ACTION_TYPES, default='other')
    element = models.CharField('操作元素', max_length=200, blank=True, null=True)
    path = models.CharField('页面路径', max_length=500, db_index=True)
    url = models.CharField('完整URL', max_length=500)
    detail = models.JSONField('详情', default=dict, blank=True)
    ip = models.CharField('IP地址', max_length=50, blank=True, null=True)
    user_agent = models.CharField('User-Agent', max_length=500, blank=True, null=True)
    created_at = models.DateTimeField('操作时间', auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'user_action_logs'
        verbose_name = '用户操作日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['action', 'created_at']),
        ]


def get_config(key, default=None):
    """读取系统配置"""
    obj = SystemConfig.objects.filter(key=key).first()
    if obj:
        return obj.value
    return default


def set_config(key, value, description=''):
    """写入系统配置"""
    obj, _ = SystemConfig.objects.update_or_create(
        key=key,
        defaults={'value': str(value), 'description': description}
    )
    return obj


class SmsLog(models.Model):
    """短信发送记录"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone = models.CharField('手机号', max_length=20, db_index=True)
    code = models.CharField('验证码', max_length=10, blank=True, null=True)
    status = models.CharField('发送状态', max_length=20, default='pending',
                              choices=[('pending', '发送中'), ('success', '成功'), ('failed', '失败')])
    response = models.TextField('接口响应', blank=True, null=True)
    error_msg = models.TextField('错误信息', blank=True, null=True)
    ip = models.CharField('IP地址', max_length=50, blank=True, null=True)
    expire_at = models.DateTimeField('验证码过期时间', blank=True, null=True)
    verified_at = models.DateTimeField('验证时间', blank=True, null=True)
    created_at = models.DateTimeField('发送时间', auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'sms_logs'
        verbose_name = '短信发送记录'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.phone} - {self.status} - {self.created_at}'

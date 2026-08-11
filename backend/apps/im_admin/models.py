"""管理后台模型"""
import uuid
from django.db import models


class MessageReport(models.Model):
    """消息举报"""
    REPORT_REASONS = [
        ('spam', '垃圾信息'),
        ('abuse', '辱骂攻击'),
        ('porn', '色情低俗'),
        ('ad', '广告推广'),
        ('other', '其他'),
    ]
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('ignored', '已忽略'),
        ('warned', '已警告'),
        ('muted', '已禁言'),
        ('banned', '已封禁'),
        ('deleted', '已删除'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    message_id = models.CharField('被举报的消息ID', max_length=64)
    room_id = models.CharField('会话ID', max_length=64, blank=True, null=True)
    reporter_id = models.CharField('举报人', max_length=64)
    reported_user_id = models.CharField('被举报人', max_length=64, blank=True, null=True)
    reason = models.CharField('举报原因', max_length=10, choices=REPORT_REASONS)
    description = models.TextField('补充说明', blank=True, null=True)
    status = models.CharField('处理状态', max_length=10, choices=STATUS_CHOICES, default='pending')
    handled_by = models.CharField('处理人', max_length=64, blank=True, null=True)
    handled_at = models.DateTimeField('处理时间', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'im_message_reports'
        ordering = ['-created_at']


class UserPunishment(models.Model):
    """用户处罚记录（禁言/封禁）"""
    PUNISHMENT_TYPES = [
        ('mute', '禁言'),
        ('ban', '封禁'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.CharField('用户ID', max_length=64)
    punishment_type = models.CharField('处罚类型', max_length=10, choices=PUNISHMENT_TYPES)
    duration = models.IntegerField('时长（秒），0=永久', default=0)
    reason = models.TextField('原因', blank=True, null=True)
    is_active = models.BooleanField('是否生效', default=True)
    expires_at = models.DateTimeField('过期时间', null=True, blank=True)
    created_by = models.CharField('操作人', max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'im_user_punishments'
        ordering = ['-created_at']


class SystemConfig(models.Model):
    """系统配置"""
    config_key = models.CharField('配置键', max_length=50, primary_key=True)
    config_value = models.TextField('配置值')
    description = models.CharField('描述', max_length=200, blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'im_system_configs'


class AdminLog(models.Model):
    """管理员操作日志"""
    ACTION_TYPES = [
        ('login', '登录'),
        ('logout', '退出'),
        ('mute_user', '禁言'),
        ('ban_user', '封禁'),
        ('unmute_user', '解禁'),
        ('unban_user', '解封'),
        ('delete_message', '删除消息'),
        ('close_room', '关闭会话'),
        ('dissolve_room', '解散群组'),
        ('handle_report', '处理举报'),
        ('update_config', '修改配置'),
        ('change_password', '修改密码'),
        ('broadcast', '群发'),
        ('rotate_key', '密钥轮换'),
        ('add_sensitive_word', '新增敏感词'),
        ('delete_sensitive_word', '删除敏感词'),
        ('update_sensitive_word', '修改敏感词'),
        ('create_knowledge', '新增知识库'),
        ('update_knowledge', '修改知识库'),
        ('delete_knowledge', '删除知识库'),
        ('import_knowledge', '导入知识库'),
        ('delete_file', '删除文件'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    admin_id = models.CharField('管理员ID', max_length=64)
    action = models.CharField('操作类型', max_length=30, choices=ACTION_TYPES)
    target_type = models.CharField('目标类型', max_length=20, blank=True, null=True)
    target_id = models.CharField('目标ID', max_length=64, blank=True, null=True)
    detail = models.TextField('详情', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'im_admin_logs'
        ordering = ['-created_at']


class SensitiveWord(models.Model):
    """敏感词"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    word = models.CharField('敏感词', max_length=100, unique=True)
    category = models.CharField('分类', max_length=20, default='general')
    is_active = models.BooleanField('是否启用', default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'im_sensitive_words'
        ordering = ['-created_at']

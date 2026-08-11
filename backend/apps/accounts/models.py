"""用户缓存模型"""
from django.db import models


class UserCache(models.Model):
    """缓存主系统用户信息，避免频繁跨系统调用"""
    user_id = models.CharField('主系统用户ID', max_length=64, primary_key=True)
    username = models.CharField('用户名', max_length=100, blank=True, null=True)
    phone = models.CharField('手机号', max_length=20, blank=True, null=True)
    role = models.CharField('角色', max_length=10, default='student')
    avatar = models.CharField('头像', max_length=255, blank=True, null=True)
    is_online = models.BooleanField('是否在线', default=False)
    last_seen_at = models.DateTimeField('最后在线时间', null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'im_user_cache'

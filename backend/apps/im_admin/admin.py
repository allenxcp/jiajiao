"""Django Admin 注册"""
from django.contrib import admin
from .models import (
    MessageReport, UserPunishment, SystemConfig, AdminLog, SensitiveWord,
)


@admin.register(MessageReport)
class MessageReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'message_id', 'reporter_id', 'reason', 'status', 'handled_by', 'created_at')
    list_filter = ('reason', 'status', 'created_at')
    search_fields = ('message_id', 'reporter_id', 'description', 'handled_by')
    readonly_fields = ('id', 'created_at')
    ordering = ['-created_at']


@admin.register(UserPunishment)
class UserPunishmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'user_id', 'punishment_type', 'duration', 'is_active', 'expires_at', 'created_by', 'created_at')
    list_filter = ('punishment_type', 'is_active', 'created_at')
    search_fields = ('user_id', 'reason', 'created_by')
    readonly_fields = ('id', 'created_at')
    ordering = ['-created_at']


@admin.register(SystemConfig)
class SystemConfigAdmin(admin.ModelAdmin):
    list_display = ('config_key', 'description', 'updated_at')
    search_fields = ('config_key', 'description', 'config_value')
    readonly_fields = ('updated_at',)
    ordering = ['config_key']


@admin.register(AdminLog)
class AdminLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'admin_id', 'action', 'target_type', 'target_id', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('admin_id', 'target_id', 'detail')
    readonly_fields = ('id', 'created_at')
    ordering = ['-created_at']


@admin.register(SensitiveWord)
class SensitiveWordAdmin(admin.ModelAdmin):
    list_display = ('id', 'word', 'category', 'is_active', 'created_at')
    list_filter = ('category', 'is_active', 'created_at')
    search_fields = ('word', 'category')
    readonly_fields = ('id', 'created_at')
    ordering = ['-created_at']

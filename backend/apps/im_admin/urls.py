"""管理后台路由"""
from django.urls import path
from .views import (
    DashboardView,
    AdminUserListView,
    AdminUserMuteView,
    AdminUserUnmuteView,
    AdminUserBanView,
    AdminUserUnbanView,
    AdminRoomListView,
    AdminRoomDetailView,
    AdminRoomCloseView,
    AdminRoomDissolveView,
    AdminMessageListView,
    AdminMessageDeleteView,
    AdminReportListView,
    AdminReportDetailView,
    AdminFileListView,
    AdminFileDeleteView,
    AdminConfigView,
    AdminSensitiveWordView,
    AdminSensitiveWordDetailView,
    ServiceKeyRotationView,
)

urlpatterns = [
    # 仪表盘
    path('dashboard/', DashboardView.as_view(), name='admin-dashboard'),

    # 用户管理
    path('users/', AdminUserListView.as_view(), name='admin-user-list'),
    path('users/<str:user_id>/mute/', AdminUserMuteView.as_view(), name='admin-user-mute'),
    path('users/<str:user_id>/unmute/', AdminUserUnmuteView.as_view(), name='admin-user-unmute'),
    path('users/<str:user_id>/ban/', AdminUserBanView.as_view(), name='admin-user-ban'),
    path('users/<str:user_id>/unban/', AdminUserUnbanView.as_view(), name='admin-user-unban'),

    # 会话管理
    path('rooms/', AdminRoomListView.as_view(), name='admin-room-list'),
    path('rooms/<uuid:room_id>/', AdminRoomDetailView.as_view(), name='admin-room-detail'),
    path('rooms/<uuid:room_id>/close/', AdminRoomCloseView.as_view(), name='admin-room-close'),
    path('rooms/<uuid:room_id>/dissolve/', AdminRoomDissolveView.as_view(), name='admin-room-dissolve'),

    # 消息管理
    path('messages/', AdminMessageListView.as_view(), name='admin-message-list'),
    path('messages/<uuid:message_id>/', AdminMessageDeleteView.as_view(), name='admin-message-delete'),

    # 举报处理
    path('reports/', AdminReportListView.as_view(), name='admin-report-list'),
    path('reports/<uuid:report_id>/', AdminReportDetailView.as_view(), name='admin-report-detail'),

    # 文件管理
    path('files/', AdminFileListView.as_view(), name='admin-file-list'),
    path('files/<str:file_id>/', AdminFileDeleteView.as_view(), name='admin-file-delete'),

    # 系统配置
    path('config/', AdminConfigView.as_view(), name='admin-config'),
    path('sensitive-words/', AdminSensitiveWordView.as_view(), name='admin-sensitive-word-list'),
    path('sensitive-words/<uuid:pk>/', AdminSensitiveWordDetailView.as_view(), name='admin-sensitive-word-detail'),

    # 服务密钥轮换
    path('service-key/rotate/', ServiceKeyRotationView.as_view(), name='admin-service-key-rotate'),
    path('rotate-key/', ServiceKeyRotationView.as_view(), name='admin-rotate-key'),
]

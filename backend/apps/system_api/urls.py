"""对外服务 API 路由（供主系统调用）"""
from django.urls import path
from .views import (
    SystemSendMessageView,
    SystemCreateRoomView,
    SystemBroadcastView,
    SystemAddMembersView,
    SystemUserStatusView,
    SystemNotifyView,
)

urlpatterns = [
    path('send-message/', SystemSendMessageView.as_view(), name='system-send-message'),
    path('create-room/', SystemCreateRoomView.as_view(), name='system-create-room'),
    path('broadcast/', SystemBroadcastView.as_view(), name='system-broadcast'),
    path('add-members/', SystemAddMembersView.as_view(), name='system-add-members'),
    path('user-status/', SystemUserStatusView.as_view(), name='system-user-status'),
    path('notify/', SystemNotifyView.as_view(), name='system-notify'),
]

"""聊天 REST API 路由（最小化版）"""
from django.urls import path
from .views import (
    RoomListView,
    RoomDetailView,
    MessageListView,
    RoomReadView,
    FileUploadView,
    UnreadCountView,
)

urlpatterns = [
    path('rooms/', RoomListView.as_view(), name='room-list'),
    path('rooms/<uuid:room_id>/', RoomDetailView.as_view(), name='room-detail'),
    path('rooms/<uuid:room_id>/messages/', MessageListView.as_view(), name='message-list'),
    path('rooms/<uuid:room_id>/read/', RoomReadView.as_view(), name='room-read'),
    path('upload/', FileUploadView.as_view(), name='file-upload'),
    path('unread-count/', UnreadCountView.as_view(), name='unread-count'),
]

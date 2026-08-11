from django.urls import path
from .views import NotificationViewSet

urlpatterns = [
    path('notifications/', NotificationViewSet.as_view({'get': 'list'})),
    path('notifications/<uuid:pk>/read/', NotificationViewSet.as_view({'put': 'read'})),
    path('notifications/unread-count/', NotificationViewSet.as_view({'get': 'unread_count'})),
]

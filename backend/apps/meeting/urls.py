from django.urls import path
from .views import MeetingViewSet

urlpatterns = [
    path('meetings/<uuid:appointment_id>/create/', MeetingViewSet.as_view({'post': 'create'})),
    path('meetings/<uuid:appointment_id>/info/', MeetingViewSet.as_view({'get': 'info'})),
    path('meetings/<uuid:appointment_id>/status/', MeetingViewSet.as_view({'get': 'status'})),
]

from django.urls import path
from .views import AppointmentViewSet

urlpatterns = [
    path('appointments/', AppointmentViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('appointments/calendar/', AppointmentViewSet.as_view({'get': 'calendar'}), name='appointment-calendar'),
    path('appointments/teacher_booked_slots/', AppointmentViewSet.as_view({'get': 'teacher_booked_slots'}), name='teacher-booked-slots'),
    path('appointments/<uuid:pk>/', AppointmentViewSet.as_view({'get': 'retrieve'})),
    path('appointments/<uuid:pk>/confirm/', AppointmentViewSet.as_view({'post': 'confirm'})),
    path('appointments/<uuid:pk>/cancel/', AppointmentViewSet.as_view({'post': 'cancel'})),
]

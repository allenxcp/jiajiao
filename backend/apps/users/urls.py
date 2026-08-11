from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from .views import AuthViewSet, UserViewSet, ChildViewSet, TeacherViewSet, ScheduleViewSet, StudentViewSet, FavoriteView, ShortlistView, PageContentView
from apps.admin_panel.views import FeedbackSubmitView, AccessLogSubmitView, UserActionLogSubmitView

router = DefaultRouter()
router.register('children', ChildViewSet, basename='children')
router.register('schedules', ScheduleViewSet, basename='schedules')

urlpatterns = [
    path('auth/sms-login/', AuthViewSet.as_view({'post': 'sms_login'}), name='auth-sms-login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='auth-refresh'),
    path('auth/send-sms/', AuthViewSet.as_view({'post': 'send_sms'}), name='auth-send-sms'),
    path('auth/logout/', AuthViewSet.as_view({'post': 'logout'}), name='auth-logout'),
    path('users/me/', UserViewSet.as_view({'get': 'me', 'put': 'me'}), name='user-me'),
    path('users/stats/', UserViewSet.as_view({'get': 'stats'}), name='user-stats'),
    path('users/verify-token/', UserViewSet.as_view({'get': 'verify_token'}), name='user-verify-token'),
    path('users/info/', UserViewSet.as_view({'get': 'user_info'}), name='user-info'),
    path('teachers/', TeacherViewSet.as_view({'get': 'list'}), name='teachers-list'),
    path('teachers/<uuid:pk>/', TeacherViewSet.as_view({'get': 'retrieve'}), name='teachers-detail'),
    path('teachers/<uuid:pk>/schedule/', TeacherViewSet.as_view({'get': 'schedule'}), name='teachers-schedule'),
    path('teachers/apply/', TeacherViewSet.as_view({'post': 'apply'}), name='teachers-apply'),
    path('favorites/', FavoriteView.as_view(), name='favorites'),
    path('favorites/<uuid:teacher_id>/', FavoriteView.as_view(), name='favorite-toggle'),
    path('shortlists/', ShortlistView.as_view(), name='shortlists'),
    path('shortlists/<uuid:teacher_id>/', ShortlistView.as_view(), name='shortlist-toggle'),
    path('students/profile/', StudentViewSet.as_view({'get': 'profile', 'put': 'profile'}), name='student-profile'),
    path('page-content/', PageContentView.as_view(), name='page-content'),
    path('feedback/', FeedbackSubmitView.as_view(), name='feedback-submit'),
    path('access-log/', AccessLogSubmitView.as_view(), name='access-log-submit'),
    path('action-log/', UserActionLogSubmitView.as_view(), name='action-log-submit'),
    path('', include(router.urls)),
]

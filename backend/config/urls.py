"""URL Configuration"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework import permissions
from rest_framework_simplejwt.authentication import JWTAuthentication

schema_view = get_schema_view(
    openapi.Info(
        title="家教撮合平台 API",
        default_version='v1',
        description="家教撮合平台接口文档",
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
    authentication_classes=(JWTAuthentication,),
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include('apps.users.urls')),
    path('api/v1/', include('apps.demand.urls')),
    path('api/v1/', include('apps.appointment.urls')),
    path('api/v1/', include('apps.order.urls')),
    path('api/v1/', include('apps.meeting.urls')),
    path('api/v1/', include('apps.review.urls')),
    path('api/v1/', include('apps.notification.urls')),
    path('api/v1/', include('apps.recommendation.urls')),
    path('api/v1/admin/', include('apps.admin_panel.urls')),
    # IM 系统
    path('api/im/health/', lambda r: __import__('django.http', fromlist=['JsonResponse']).JsonResponse({'status': 'healthy', 'service': 'im'}), name='im-health-check'),
    path('api/im/', include('apps.chat.urls')),
    path('api/im/system/', include('apps.system_api.urls')),
    path('api/im/ai/', include('apps.ai.urls')),
    path('api/im/admin/', include('apps.im_admin.urls')),
    path('api/docs/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('api/redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    path('api/schema/', schema_view.without_ui(cache_timeout=0), name='schema-json'),
]

if settings.DEBUG:
    urlpatterns += [
        path('api/v1/mock/', include('apps.admin_panel.mock_urls')),
    ]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

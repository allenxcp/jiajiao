"""Request logging middleware."""
import logging
import time

from apps.admin_panel.models import AccessLog

logger = logging.getLogger(__name__)


class RequestLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.time()
        response = self.get_response(request)
        duration = (time.time() - start) * 1000
        if request.path.startswith('/api/'):
            logger.info(f'{request.method} {request.path} {response.status_code} {duration:.0f}ms')
        return response


class AccessLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # 只记录页面访问，排除静态资源、API和后台管理请求
        path = request.path
        if self._should_log(request, response):
            try:
                AccessLog.objects.create(
                    url=request.build_absolute_uri()[:500],
                    path=path[:500],
                    method=request.method,
                    ip=self._get_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                    referer=request.META.get('HTTP_REFERER', '')[:500],
                    user=request.user if request.user.is_authenticated else None,
                )
            except Exception:
                pass

        return response

    def _should_log(self, request, response):
        path = request.path
        # 排除静态文件、API接口、后台路径
        if path.startswith(('/api/', '/static/', '/media/', '/admin/')):
            return False
        if path.endswith(('.js', '.css', '.png', '.jpg', '.jpeg', '.gif', '.ico', '.svg', '.woff', '.woff2', '.ttf')):
            return False
        # 只记录 GET 请求且状态码为 200 的页面访问
        if request.method != 'GET' or response.status_code != 200:
            return False
        return True

    def _get_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()[:50]
        return request.META.get('REMOTE_ADDR', '')[:50]

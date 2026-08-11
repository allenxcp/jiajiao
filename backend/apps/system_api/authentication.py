"""服务间认证 - 验证 X-IM-Service-Key header"""
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.conf import settings


def _get_active_service_keys():
    """获取所有当前生效的服务密钥列表

    同时检查 settings.SERVICE_KEY 和 SystemConfig 中的 service_key，
    支持密钥轮换期间的平滑过渡（新旧密钥均可使用）。
    """
    keys = set()

    # settings 中的密钥始终有效
    settings_key = getattr(settings, 'SERVICE_KEY', '')
    if settings_key:
        keys.add(settings_key)

    # SystemConfig 中的密钥（轮换后的新密钥）
    try:
        from apps.im_admin.models import SystemConfig
        cfg = SystemConfig.objects.filter(config_key='service_key').first()
        if cfg and cfg.config_value:
            keys.add(cfg.config_value)
    except Exception:
        pass

    return keys


class ServiceKeyAuthentication(BaseAuthentication):
    """验证主系统调用 IM API 的服务密钥

    主系统调用 IM API 时需在请求头携带 X-IM-Service-Key，
    IM 系统验证后放行。同时检查 settings.SERVICE_KEY 和
    SystemConfig 中的 service_key，支持密钥轮换过渡期。
    """

    def authenticate(self, request):
        service_key = request.META.get('HTTP_X_IM_SERVICE_KEY', '')
        if not service_key:
            return None

        valid_keys = _get_active_service_keys()
        if not valid_keys:
            return None

        if service_key not in valid_keys:
            raise AuthenticationFailed('无效的服务密钥')

        # 返回一个系统服务标识
        system_service = type('SystemService', (), {
            'id': 'system',
            'is_system': True,
            'is_authenticated': True,
        })()
        return (system_service, None)

    def authenticate_header(self, request):
        return 'ServiceKey'

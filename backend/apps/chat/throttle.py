"""聊天 REST API 限流策略"""
from rest_framework.throttling import SimpleRateThrottle


class MessageRateThrottle(SimpleRateThrottle):
    """单用户发消息限流: 10条/分钟"""
    scope = 'message'

    def get_cache_key(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return None
        # 仅对真实用户（携带 user_id）限流，服务间调用（SystemService）跳过
        ident = getattr(request.user, 'user_id', None)
        if not ident:
            return None
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident,
        }


class RoomCreationThrottle(SimpleRateThrottle):
    """单用户创建会话限流: 5个/小时"""
    scope = 'room_creation'

    def get_cache_key(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return None
        ident = getattr(request.user, 'user_id', None)
        if not ident:
            return None
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident,
        }


class ServiceAPIThrottle(SimpleRateThrottle):
    """服务API限流: 100次/分钟"""
    scope = 'service_api'

    def get_cache_key(self, request, view):
        ident = request.META.get('HTTP_X_IM_SERVICE_KEY', 'anonymous')
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident,
        }

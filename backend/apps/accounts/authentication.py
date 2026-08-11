"""认证类

合并后直接使用主系统的 JWT 认证（rest_framework_simplejwt），
从 UserCache 或 User 模型获取用户信息。

同时提供基于 X-User-Id header 的匿名认证（IM 系统内部使用）。
"""
import logging

from rest_framework.authentication import BaseAuthentication
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.accounts.models import UserCache
from apps.accounts.services import UserCacheService

logger = logging.getLogger(__name__)


class UserIdAuthentication(BaseAuthentication):
    """基于 X-User-Id header 的匿名认证

    用于 IM 系统内部，前端直接通过 header 上报当前用户 ID，
    不再使用 JWT token。
    """

    def authenticate(self, request):
        user_id = request.META.get('HTTP_X_USER_ID') or request.query_params.get('_user_id')
        if not user_id:
            return None

        user_id = str(user_id).strip()
        if not user_id:
            return None

        user_info = UserCacheService.get_user_info(user_id) or {
            'id': user_id,
            'username': '',
            'role': 'student',
            'avatar': '',
        }

        im_user = type('IMUser', (), {
            'id': user_id,
            'user_id': user_id,
            'pk': user_id,
            'role': user_info.get('role', 'student'),
            'username': user_info.get('username', ''),
            'avatar': user_info.get('avatar', ''),
            'is_authenticated': True,
        })()

        return (im_user, None)

    def authenticate_header(self, request):
        return 'X-User-Id'


class JWTViaMainSystemAuthentication(BaseAuthentication):
    """JWT 认证

    合并后直接使用 rest_framework_simplejwt 验证 token，
    从 User 模型获取用户信息并同步到 UserCache。
    """

    def authenticate(self, request):
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth_header.startswith('Bearer '):
            return None

        token = auth_header.replace('Bearer ', '').strip()
        if not token:
            return None

        # 使用 simplejwt 验证 token 并获取用户
        jwt_auth = JWTAuthentication()
        try:
            validated_token = jwt_auth.get_validated_token(token)
            user = jwt_auth.get_user(validated_token)
        except Exception:
            return None

        # 从 UserCache 或 User 模型获取用户信息
        user_id = str(user.id)
        cached = UserCache.objects.filter(user_id=user_id).first()
        if cached:
            user_info = {
                'id': str(cached.user_id),
                'username': cached.username or getattr(user, 'username', '') or '',
                'role': cached.role,
                'avatar': cached.avatar or '',
            }
        else:
            user_info = {
                'id': user_id,
                'username': getattr(user, 'username', '') or '',
                'role': getattr(user, 'role', 'student'),
                'avatar': getattr(user, 'avatar', '') or '',
            }
            UserCacheService._update_cache(user_id, user_info)

        im_user = type('IMUser', (), {
            'id': user_info['id'],
            'user_id': user_info['id'],
            'pk': user_info['id'],
            'role': user_info['role'],
            'username': user_info['username'],
            'avatar': user_info['avatar'],
            'is_authenticated': True,
        })()

        return (im_user, None)

    def authenticate_header(self, request):
        return 'Bearer'

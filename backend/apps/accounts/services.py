"""用户缓存服务"""
import logging
from django.core.cache import cache
from django.utils import timezone
from apps.accounts.models import UserCache
from apps.system_api.client import MainSystemClient

logger = logging.getLogger(__name__)


class UserCacheService:
    """用户信息缓存服务

    优先从本地缓存（Redis + DB UserCache）获取用户信息，
    未命中时调用主系统 API。
    """

    CACHE_TTL = 3600  # 用户信息缓存 1 小时

    @classmethod
    def get_user_info(cls, user_id, token=None):
        """获取用户信息，优先读缓存

        :param user_id: 主系统用户 ID
        :param token: JWT token（可选，用于通过 token 验证获取用户信息）
        :return: 用户信息字典或 None
        """
        # 1. 先查 Redis 缓存
        cache_key = f'user_info:{user_id}'
        user_info = cache.get(cache_key)
        if user_info:
            return user_info

        # 2. 查 DB UserCache
        try:
            user_cache = UserCache.objects.get(user_id=str(user_id))
            user_info = {
                'id': user_cache.user_id,
                'username': user_cache.username or '',
                'phone': user_cache.phone,
                'role': user_cache.role,
                'avatar': user_cache.avatar,
                'is_online': user_cache.is_online,
                'display_name': '',
            }
            cache.set(cache_key, user_info, cls.CACHE_TTL)
            return user_info
        except UserCache.DoesNotExist:
            pass

        # 3. 调用主系统 API
        if token:
            user_info = MainSystemClient.verify_token(token)
        else:
            user_info = MainSystemClient.get_user_info(user_id)

        if user_info:
            # 写入 DB 缓存
            cls._update_cache(user_id, user_info)
            cache.set(cache_key, user_info, cls.CACHE_TTL)

        return user_info

    @classmethod
    def _update_cache(cls, user_id, user_info):
        """更新 DB 中的用户缓存"""
        defaults = {
            'username': user_info.get('username', ''),
            'phone': user_info.get('phone', ''),
            'role': user_info.get('role', 'student'),
            'avatar': user_info.get('avatar', ''),
        }
        UserCache.objects.update_or_create(
            user_id=str(user_id),
            defaults=defaults,
        )

    @classmethod
    def update_online_status(cls, user_id, is_online):
        """更新用户在线状态

        :param user_id: 用户 ID
        :param is_online: 是否在线
        """
        updates = {'is_online': is_online}
        if not is_online:
            updates['last_seen_at'] = timezone.now()

        # 在线时若记录不存在则创建，离线时只更新已有记录
        if is_online:
            UserCache.objects.update_or_create(
                user_id=str(user_id),
                defaults=updates,
            )
        else:
            UserCache.objects.filter(user_id=str(user_id)).update(**updates)

        # 清除用户信息缓存
        cache.delete(f'user_info:{user_id}')

    @classmethod
    def get_online_admins(cls):
        """获取所有在线管理员"""
        return list(UserCache.objects.filter(
            role='admin', is_online=True
        ).values('user_id', 'username', 'avatar'))

    @classmethod
    def get_display_name(cls, user_id):
        """获取用户显示名称

        从本地 User 表读取 username，为空则回退到 "用户XXXX"。
        """
        try:
            from apps.users.models import User
            user = User.objects.get(id=user_id)
            return user.username or f'用户{str(user_id)[-4:]}'
        except User.DoesNotExist:
            return f'用户{str(user_id)[-4:]}'

    @classmethod
    def ensure_ai_user_cache(cls):
        """确保 AI 机器人的 UserCache 记录存在

        创建或获取 AI 机器人的用户缓存记录，使 AI 在消息系统中
        作为真正的用户存在（role=bot）。
        """
        UserCache.objects.get_or_create(
            user_id='ai_bot',
            defaults={
                'role': 'bot',
                'avatar': '/static/ai-avatar.png',
            },
        )

    @classmethod
    def get_avatar(cls, user_id):
        """获取用户头像
        
        优先从缓存获取，缓存未命中或为空时直接查询数据库。
        确保头像更新后能及时获取最新值。
        """
        # 先尝试从缓存获取
        user_info = cls.get_user_info(user_id)
        if user_info and user_info.get('avatar'):
            return user_info['avatar']
        
        # 缓存未命中或头像为空，直接查询数据库兜底
        try:
            from apps.users.models import User
            user = User.objects.get(id=user_id)
            if user and user.avatar:
                cls._update_cache(user_id, {
                    'id': str(user.id),
                    'phone': user.phone or '',
                    'role': user.role,
                    'avatar': user.avatar or '',
                })
                return user.avatar
        except (User.DoesNotExist, Exception):
            pass
        
        return ''

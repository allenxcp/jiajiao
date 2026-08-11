"""主系统 API 客户端

合并后不再通过 HTTP 调用主系统，改为直接查询本地数据库。
保留原有接口签名以兼容 IM 各模块中的调用。
"""
import logging

logger = logging.getLogger(__name__)


class MainSystemClient:
    """本地用户信息查询客户端

    合并后直接查询本地 User 模型，替代原有的 HTTP 调用。
    """

    @classmethod
    def verify_token(cls, token, raise_on_error=False):
        """验证 JWT token，返回用户信息

        使用 rest_framework_simplejwt 验证 token，
        返回用户信息字典或 None。教师用户附加 display_name。
        """
        try:
            from rest_framework_simplejwt.authentication import JWTAuthentication
            jwt_auth = JWTAuthentication()
            validated_token = jwt_auth.get_validated_token(token)
            user = jwt_auth.get_user(validated_token)
            info = {
                'id': str(user.id),
                'username': getattr(user, 'username', '') or '',
                'phone': getattr(user, 'phone', '') or '',
                'role': getattr(user, 'role', 'student'),
                'avatar': getattr(user, 'avatar', '') or '',
                'status': getattr(user, 'status', 'active'),
            }
            # 如果是教师，附加 display_name
            if info['role'] == 'teacher':
                try:
                    from apps.users.models import TeacherProfile
                    profile = TeacherProfile.objects.get(user=user)
                    if profile.use_teacher_title and user.username:
                        info['display_name'] = user.username[0] + '老师'
                    else:
                        info['display_name'] = user.username or ''
                except TeacherProfile.DoesNotExist:
                    pass
            return info
        except Exception as e:
            logger.warning(f'验证 token 失败: {e}')
            return None

    @classmethod
    def get_user_info(cls, user_id):
        """获取用户基本信息（查询本地 User 模型）

        如果用户是教师，返回 display_name（按 use_teacher_title 规则：姓+老师 或 完整姓名）。
        """
        try:
            from apps.users.models import User
            user = User.objects.get(id=user_id)

            if not user:
                logger.warning(f'获取用户信息失败 user_id={user_id}: 用户不存在')
                return None

            info = {
                'id': str(user.id),
                'username': user.username or '',
                'phone': user.phone or '',
                'role': user.role,
                'avatar': user.avatar or '',
                'status': user.status or 'active',
            }
            # 如果是教师，附加 display_name
            if user.role == 'teacher':
                try:
                    from apps.users.models import TeacherProfile
                    profile = TeacherProfile.objects.get(user=user)
                    if profile.use_teacher_title and user.username:
                        info['display_name'] = user.username[0] + '老师'
                    else:
                        info['display_name'] = user.username or ''
                except TeacherProfile.DoesNotExist:
                    pass
            return info
        except Exception as e:
            logger.warning(f'获取用户信息失败 user_id={user_id}: {e}')
            return None

    @classmethod
    def search_users(cls, keyword):
        """搜索用户（查询本地 User 模型）"""
        try:
            from apps.users.models import User
            qs = User.objects.filter(
                username__contains=keyword
            ) | User.objects.filter(phone__contains=keyword)
            results = []
            for user in qs[:20]:
                results.append({
                    'id': str(user.id),
                    'username': user.username or '',
                    'phone': user.phone or '',
                    'role': user.role,
                    'avatar': user.avatar or '',
                })
            return results
        except Exception as e:
            logger.warning(f'搜索用户失败 keyword={keyword}: {e}')
            return []

    @classmethod
    def webhook_notify(cls, event_type, data):
        """Webhook 回调通知

        合并后主系统与 IM 在同一进程，无需 webhook 回调。
        保留方法签名以兼容 consumers.py 中的调用。
        """
        logger.debug(f'Webhook 通知（同系统，已忽略）: event_type={event_type}')
        return True

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from django.contrib.auth import authenticate
from django.utils.timezone import now
from rest_framework_simplejwt.tokens import RefreshToken
from common.utils.response import api_response, api_error
from common.utils.permissions import IsAdmin
from apps.users.models import User
from .utils import log_action


class AdminLoginView(APIView):
    """管理员登录"""
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username', '')
        password = request.data.get('password', '')

        if not username or not password:
            return api_error('请输入用户名和密码')

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return api_error('用户名或密码错误')

        if not user.check_password(password):
            return api_error('用户名或密码错误')

        if user.role != 'admin':
            return api_error('无管理员权限')

        if user.status == 'frozen':
            return api_error('账号已被冻结')

        # 更新最后登录时间（管理员不会连 IM WebSocket，UserCache 没有 admin 记录，
        # 列表的"在线/最后登录"判断需要依赖此字段）
        user.last_login = now()
        user.save(update_fields=['last_login'])

        refresh = RefreshToken.for_user(user)
        return api_response({
            'token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'user': {
                'id': user.id,
                'username': user.username,
                'role': user.role,
            }
        })


class AdminProfileView(APIView):
    """管理员个人信息"""
    permission_classes = [IsAdmin]

    def get(self, request):
        user = request.user
        return api_response({
            'id': user.id,
            'username': user.username or '',
            'phone': user.phone or '',
            'avatar': user.avatar or '',
            'role': user.role,
            'date_joined': user.date_joined.isoformat() if user.date_joined else '',
        })


class AdminPasswordView(APIView):
    """修改管理员密码"""
    permission_classes = [IsAdmin]

    def post(self, request):
        old_password = request.data.get('old_password', '')
        new_password = request.data.get('new_password', '')

        if not old_password or not new_password:
            return api_error('请提供旧密码和新密码')
        if len(new_password) < 6:
            return api_error('新密码长度至少6位')

        user = request.user
        if not user.check_password(old_password):
            return api_error('旧密码错误')

        user.set_password(new_password)
        user.save()

        log_action(user, 'change_password', 'user', user.id, '修改密码', request)
        return api_response({'message': '密码修改成功'})

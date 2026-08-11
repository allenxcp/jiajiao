import logging
from django.utils import timezone
from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from common.utils.response import api_response, api_error
from apps.admin_panel.models import Announcement, AnnouncementReceipt

logger = logging.getLogger(__name__)


class NotificationViewSet(viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]

    def _get_real_user(self, user):
        """获取真正的 User 模型实例（兼容 IM 系统的临时用户对象）"""
        from apps.users.models import User
        try:
            if hasattr(user, 'pk') and user.pk:
                return User.objects.get(id=str(user.pk))
        except User.DoesNotExist:
            pass
        return None

    def _visible_announcements(self, user):
        """获取当前用户可见且已推送的公告"""
        qs = Announcement.objects.filter(status='pushed', is_active=True)

        role_q = Q(target_role='all')
        if user.role == 'teacher':
            role_q |= Q(target_role='teacher')
        elif user.role in ('student', 'parent'):
            role_q |= Q(target_role='student')
        role_q |= Q(target_role='specific', target_user_ids__icontains=f'"{user.id}"')

        return qs.filter(role_q).order_by('-pushed_at')

    def list(self, request):
        try:
            user = request.user
            announcements = self._visible_announcements(user)
            real_user = self._get_real_user(user)

            read_ids = set()
            if real_user:
                read_ids = set(
                    AnnouncementReceipt.objects.filter(
                        user=real_user, announcement__in=announcements, is_read=True
                    ).values_list('announcement_id', flat=True)
                )

            results = []
            for a in announcements:
                results.append({
                    'id': str(a.id),
                    'title': a.title,
                    'content': a.content,
                    'is_read': a.id in read_ids,
                    'created_at': a.pushed_at.isoformat() if a.pushed_at else a.created_at.isoformat(),
                })

            return api_response({'results': results})
        except Exception as e:
            import traceback
            logger.error(f'Notification list error: {e}\n{traceback.format_exc()}')
            return api_error('服务器内部错误', code=500, status=500)

    @action(methods=['put'], detail=True)
    def read(self, request, pk=None):
        try:
            user = request.user
            real_user = self._get_real_user(user)

            try:
                announcement = Announcement.objects.get(id=pk, status='pushed', is_active=True)
            except Announcement.DoesNotExist:
                return api_error('公告不存在', status=404)

            if not real_user:
                return api_error('无法标记已读', status=400)

            receipt, _ = AnnouncementReceipt.objects.get_or_create(
                announcement=announcement,
                user=real_user,
                defaults={'is_read': True, 'read_at': timezone.now()}
            )
            if not receipt.is_read:
                receipt.is_read = True
                receipt.read_at = timezone.now()
                receipt.save()

            return api_response({'message': '已标记为已读'})
        except Exception as e:
            import traceback
            logger.error(f'Notification read error: {e}\n{traceback.format_exc()}')
            return api_error('服务器内部错误', code=500, status=500)

    @action(methods=['get'], detail=False)
    def unread_count(self, request):
        try:
            user = request.user
            announcements = self._visible_announcements(user)
            real_user = self._get_real_user(user)

            read_count = 0
            if real_user:
                read_count = AnnouncementReceipt.objects.filter(
                    user=real_user, announcement__in=announcements, is_read=True
                ).count()

            unread_count = announcements.count() - read_count
            return api_response({'unread_count': unread_count})
        except Exception as e:
            import traceback
            logger.error(f'Notification unread_count error: {e}\n{traceback.format_exc()}')
            return api_error('服务器内部错误', code=500, status=500)

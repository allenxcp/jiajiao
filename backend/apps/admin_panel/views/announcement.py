from rest_framework.views import APIView
from django.utils import timezone
from django.core.paginator import Paginator
from common.utils.response import api_response, api_error
from common.utils.permissions import IsAdmin
from apps.users.models import User, TeacherProfile
from ..models import Announcement, AnnouncementReceipt
from .utils import log_action, mask_phone


class AdminAnnouncementView(APIView):
    """公告管理"""
    permission_classes = [IsAdmin]

    def get(self, request, pk=None):
        if pk:
            try:
                a = Announcement.objects.get(id=pk)
                return api_response({'id': a.id, 'title': a.title, 'content': a.content,
                    'target_role': a.target_role, 'target_user_ids': a.target_user_ids, 'is_active': a.is_active,
                    'status': a.status, 'pushed_at': a.pushed_at.isoformat() if a.pushed_at else None,
                    'sent_count': a.sent_count, 'failed_count': a.failed_count,
                    'created_at': a.created_at.isoformat()})
            except Announcement.DoesNotExist:
                return api_error('公告不存在', status=404)

        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        qs = Announcement.objects.all().order_by('-created_at')
        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)
        results = [{'id': a.id, 'title': a.title, 'content': a.content, 'target_role': a.target_role,
                    'target_user_ids': a.target_user_ids,
                    'is_active': a.is_active, 'status': a.status,
                    'pushed_at': a.pushed_at.isoformat() if a.pushed_at else None,
                    'sent_count': a.sent_count, 'failed_count': a.failed_count,
                    'created_at': a.created_at.isoformat()} for a in page_obj]
        return api_response({'results': results, 'total': paginator.count, 'page': page, 'page_size': page_size})

    def post(self, request):
        title = request.data.get('title', '')
        content = request.data.get('content', '')
        target_role = request.data.get('target_role', 'all')
        target_user_ids = request.data.get('target_user_ids', [])
        if not title or not content:
            return api_error('标题和内容不能为空')
        a = Announcement.objects.create(title=title, content=content,
            target_role=target_role, target_user_ids=target_user_ids or [],
            created_by=request.user)
        log_action(request.user, 'broadcast', 'announcement', str(a.id), f'发布公告: {title}', request)
        return api_response({'message': '公告已发布', 'id': a.id})

    def put(self, request, pk=None):
        try:
            a = Announcement.objects.get(id=pk)
        except Announcement.DoesNotExist:
            return api_error('公告不存在', status=404)
        for field in ['title', 'content', 'target_role', 'target_user_ids', 'is_active']:
            if field in request.data:
                setattr(a, field, request.data[field])
        a.save()
        return api_response({'message': '已更新'})

    def delete(self, request, pk=None):
        try:
            a = Announcement.objects.get(id=pk)
        except Announcement.DoesNotExist:
            return api_error('公告不存在', status=404)
        a.delete()
        log_action(request.user, 'broadcast', 'announcement', str(pk), f'删除公告: {a.title}', request)
        return api_response({'message': '已删除'})


class AdminAnnouncementPushView(APIView):
    """公告推送 — 通过 IM 系统群发"""
    permission_classes = [IsAdmin]

    def _get_target_users(self, announcement):
        """根据公告目标范围筛选目标用户"""
        target_users = User.objects.filter(status='active').exclude(role='admin')
        if announcement.target_role == 'teacher':
            target_users = target_users.filter(role='teacher')
        elif announcement.target_role == 'student':
            target_users = target_users.filter(role__in=('student', 'parent'))
        elif announcement.target_role == 'specific':
            if announcement.target_user_ids:
                target_users = target_users.filter(id__in=announcement.target_user_ids)
            else:
                target_users = target_users.none()
        return target_users

    def post(self, request, pk):
        try:
            a = Announcement.objects.get(id=pk)
        except Announcement.DoesNotExist:
            return api_error('公告不存在', status=404)

        user_ids = [u.id for u in self._get_target_users(a)]

        from apps.im_client import IMClient
        result = IMClient.broadcast(
            target_user_ids=user_ids,
            title=a.title,
            content=a.content,
        )
        data = result.get('data', {}) if isinstance(result, dict) else {}
        sent_count = data.get('sent_count', 0)
        failed_count = data.get('failed_count', 0)
        # IM 调用失败时，全部计为失败
        if isinstance(result, dict) and result.get('code') != 0:
            failed_count = len(user_ids)

        a.status = 'pushed'
        a.pushed_at = timezone.now()
        a.sent_count = sent_count
        a.failed_count = failed_count
        a.save()
        log_action(request.user, 'broadcast', 'announcement', str(pk),
                   f'推送公告(IM): {a.title}, 成功: {sent_count}, 失败: {failed_count}', request)
        return api_response({
            'message': '推送完成',
            'sent_count': sent_count,
            'failed_count': failed_count,
            'pushed_at': a.pushed_at.isoformat(),
        })

    def delete(self, request, pk):
        """撤销推送：IM 系统消息无法撤回，改为发送一条撤销通知"""
        try:
            a = Announcement.objects.get(id=pk)
        except Announcement.DoesNotExist:
            return api_error('公告不存在', status=404)
        if a.status != 'pushed':
            return api_error('该公告未推送')

        user_ids = [u.id for u in self._get_target_users(a)]
        from apps.im_client import IMClient
        IMClient.broadcast(
            target_user_ids=user_ids,
            title='公告已撤销',
            content=f'公告《{a.title}》已被管理员撤销',
        )

        a.status = 'revoked'
        a.save()
        log_action(request.user, 'broadcast', 'announcement', str(pk), f'撤销推送: {a.title}', request)
        return api_response({'message': '推送已撤销，已通过 IM 发送撤销通知'})


class AdminAnnouncementReceiptView(APIView):
    """公告阅读回执"""
    permission_classes = [IsAdmin]

    def get(self, request, pk):
        try:
            a = Announcement.objects.get(id=pk)
        except Announcement.DoesNotExist:
            return api_error('公告不存在', status=404)

        receipts = AnnouncementReceipt.objects.filter(announcement=a).select_related('user')
        read_count = receipts.filter(is_read=True).count()
        total_count = receipts.count()

        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 50))
        paginator = Paginator(receipts, page_size)
        page_obj = paginator.get_page(page)

        results = [{
            'id': r.id,
            'username': r.user.username,
            'real_name': r.user.username,
            'phone': mask_phone(r.user.phone or ''),
            'role': r.user.role,
            'is_read': r.is_read,
            'read_at': r.read_at.isoformat() if r.read_at else None,
        } for r in page_obj]

        return api_response({
            'results': results,
            'total': paginator.count,
            'read_count': read_count,
            'total_count': total_count,
            'page': page,
            'page_size': page_size,
        })

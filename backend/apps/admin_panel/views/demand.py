from rest_framework.views import APIView
from django.db.models import Q
from django.core.paginator import Paginator
from common.utils.response import api_response, api_error
from common.utils.permissions import IsAdmin
from apps.demand.models import TutorDemand, DemandResponse
from apps.notification.push import NotificationService
from .utils import log_action, mask_phone


class AdminDemandView(APIView):
    """需求管理"""
    permission_classes = [IsAdmin]

    def get(self, request, pk=None):
        if pk:
            return self._get_detail(pk)

        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        keyword = request.GET.get('keyword', '')
        status = request.GET.get('status', '')
        subject = request.GET.get('subject', '')
        grade = request.GET.get('grade', '')

        # 管理后台不展示草稿需求
        qs = TutorDemand.objects.select_related('user').exclude(status='暂存')
        if keyword:
            qs = qs.filter(Q(title__contains=keyword) | Q(description__contains=keyword))
        if status:
            qs = qs.filter(status=status)
        if subject:
            qs = qs.filter(subject=subject)
        if grade:
            qs = qs.filter(grade_level=grade)

        qs = qs.order_by('-created_at')
        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)

        results = [{
            'id': str(d.id), 'title': d.title, 'subject': d.subject,
            'grade_level': d.grade_level, 'budget_min': d.budget_min,
            'budget_max': d.budget_max, 'work_type': d.work_type,
            'gender': d.gender, 'status': d.status,
            'is_urgent': d.is_urgent, 'view_count': d.view_count,
            'user_name': (d.user.username or mask_phone(d.user.phone or '') or str(d.user.id)) if d.user else '',
            'user_phone': mask_phone(d.user.phone if d.user else ''),
            'preferred_time': d.preferred_time,
            'created_at': d.created_at.isoformat() if d.created_at else '',
        } for d in page_obj]

        return api_response({
            'results': results, 'total': paginator.count,
            'page': page, 'page_size': page_size
        })

    def delete(self, request, pk):
        try:
            demand = TutorDemand.objects.get(id=pk)
        except TutorDemand.DoesNotExist:
            return api_error('需求不存在', status=404)

        title = demand.title or str(pk)
        demand.delete()
        log_action(request.user, 'delete_demand', 'demand', str(pk),
                   f'删除需求: {title}', request)
        return api_response({'message': '需求已删除'})

    def _get_detail(self, pk):
        try:
            d = TutorDemand.objects.select_related('user').get(id=pk)
        except TutorDemand.DoesNotExist:
            return api_error('需求不存在', status=404)

        responses = DemandResponse.objects.filter(demand=d).select_related('teacher')

        data = {
            'id': str(d.id), 'title': d.title, 'subject': d.subject,
            'grade_level': d.grade_level, 'description': d.description,
            'budget_min': d.budget_min, 'budget_max': d.budget_max,
            'work_type': d.work_type, 'gender': d.gender,
            'status': d.status, 'is_urgent': d.is_urgent,
            'view_count': d.view_count, 'preferred_time': d.preferred_time,
            'user': {
                'id': d.user.id,
                'username': d.user.username or mask_phone(d.user.phone or '') or str(d.user.id),
                'phone': mask_phone(d.user.phone or '')
            } if d.user else None,
            'responses': [{
                'id': str(r.id), 'teacher_name': r.teacher.user.username if r.teacher else '',
                'message': r.message, 'status': r.status,
                'created_at': r.created_at.isoformat()
            } for r in responses],
            'created_at': d.created_at.isoformat() if d.created_at else '',
        }
        return api_response(data)


class AdminDemandBanView(APIView):
    """需求下架"""
    permission_classes = [IsAdmin]

    def post(self, request, pk):
        reason = request.data.get('reason', '管理员操作')
        try:
            demand = TutorDemand.objects.get(id=pk)
        except TutorDemand.DoesNotExist:
            return api_error('需求不存在', status=404)

        demand.status = '停止'
        demand.save()

        log_action(request.user, 'ban_demand', 'demand', str(pk),
                   f'下架原因: {reason}', request)
        return api_response({'message': '需求已下架', 'status': demand.status})


class AdminDemandAuditView(APIView):
    """需求审核"""
    permission_classes = [IsAdmin]

    def get(self, request, pk=None):
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        # 按status筛选：审核中/拒绝/寻找中
        status_filter = request.GET.get('audit_status', '审核中')
        status_map = {'pending': '审核中', 'approved': '寻找中', 'rejected': '拒绝'}
        status_filter = status_map.get(status_filter, status_filter)

        qs = TutorDemand.objects.select_related('user').filter(status=status_filter).order_by('-created_at')

        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)

        results = [{
            'id': str(d.id), 'title': d.title, 'subject': d.subject,
            'grade_level': d.grade_level, 'budget_min': d.budget_min,
            'budget_max': d.budget_max, 'status': d.status,
            'audit_status': d.audit_status, 'audit_remark': d.audit_remark,
            'description': d.description, 'preferred_time': d.preferred_time,
            'user_name': (d.user.username or mask_phone(d.user.phone or '') or str(d.user.id)) if d.user else '',
            'user_phone': mask_phone(d.user.phone if d.user else ''),
            'created_at': d.created_at.isoformat() if d.created_at else '',
        } for d in page_obj]

        return api_response({'results': results, 'total': paginator.count, 'page': page, 'page_size': page_size})

    def post(self, request, pk=None):
        action = request.data.get('action', '')
        remark = request.data.get('remark', '')

        if action not in ('approve', 'reject'):
            return api_error('无效操作')

        try:
            demand = TutorDemand.objects.get(id=pk)
        except TutorDemand.DoesNotExist:
            return api_error('需求不存在', status=404)

        if action == 'approve':
            demand.audit_status = 'approved'
            demand.status = '寻找中'
        else:
            demand.audit_status = 'rejected'
            demand.status = '拒绝'
            demand.audit_remark = remark
        demand.save()

        # 站内信通知用户审核结果
        if demand.user:
            if action == 'approve':
                NotificationService.create(
                    demand.user, 'system', '需求审核通过',
                    f'您的需求《{demand.title}》已通过审核，已在需求广场展示。'
                )
            else:
                NotificationService.create(
                    demand.user, 'system', '需求审核未通过',
                    f'您的需求《{demand.title}》未通过审核，原因：{remark or "请联系管理员"}'
                )

        log_action(request.user, 'audit_teacher', 'demand', str(pk),
                   f'审核需求: {action}, 备注: {remark}', request)
        return api_response({'message': '审核完成', 'audit_status': demand.audit_status})

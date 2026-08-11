from rest_framework.views import APIView
from django.db.models import Q
from django.core.paginator import Paginator
from common.utils.response import api_response, api_error
from common.utils.permissions import IsAdmin
from apps.users.models import User, TeacherProfile
from apps.notification.push import NotificationService
from ..models import AdminLog
from .utils import log_action, mask_phone, mask_id_number


class AdminTeacherView(APIView):
    """全量教师列表（含筛选）"""
    permission_classes = [IsAdmin]

    def get(self, request):
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        status = request.GET.get('status', 'all')
        keyword = request.GET.get('keyword', '')

        qs = TeacherProfile.objects.select_related('user').all()
        if status != 'all':
            qs = qs.filter(audit_status=status)
        if keyword:
            qs = qs.filter(Q(user__username__contains=keyword) | Q(user__phone__contains=keyword))

        qs = qs.order_by('-created_at')

        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)

        results = [{
            'id': str(t.id), 'real_name': t.user.username, 'education': t.education,
            'graduate_school': t.graduate_school, 'subjects': t.subjects,
            'audit_status': t.audit_status, 'audit_remark': t.audit_remark,
            'teaching_years': t.teaching_years, 'price_min': float(t.price_min or 0),
            'price_max': float(t.price_max or 0),
            'phone': mask_phone(t.user.phone if t.user else ''),
            'user_id': str(t.user.id) if t.user else None,
            'created_at': t.created_at.isoformat() if t.created_at else ''
        } for t in page_obj]

        return api_response({
            'results': results, 'total': paginator.count,
            'page': page, 'page_size': page_size
        })


class AdminTeacherAuditView(APIView):
    """待审核教师列表 + 审核操作"""
    permission_classes = [IsAdmin]

    def get(self, request):
        teachers = TeacherProfile.objects.filter(audit_status='pending').select_related('user')
        data = [{
            'id': str(t.id),
            'real_name': t.user.username,
            'gender': t.gender,
            'age': t.age,
            'birth_year': t.birth_year,
            'education': t.education,
            'major': t.major,
            'graduate_school': t.graduate_school,
            'graduation_year': t.graduation_year,
            'teaching_years': t.teaching_years,
            'teach_type': t.teach_type,
            'teaching_experience': t.teaching_experience,
            'teaching_cases': t.teaching_cases,
            'subjects': t.subjects,
            'grade_levels': t.grade_levels,
            'price_min': float(t.price_min or 0),
            'price_max': float(t.price_max or 0),
            'introduction': t.introduction,
            'id_type': t.id_type,
            'id_number': mask_id_number(t.id_number or ''),
            'id_card_front': '',
            'id_card_back': '',
            'certification_images': t.certification_images,
            'edu_images': t.edu_images,
            'exp_images': t.exp_images,
            'province': t.province,
            'city': t.city,
            'phone': mask_phone(t.user.phone if t.user else ''),
            'user_id': str(t.user.id) if t.user else None,
            'created_at': t.created_at.isoformat() if t.created_at else '',
        } for t in teachers]
        return api_response({'results': data})

    def post(self, request, pk=None):
        action = request.data.get('action', 'approve')
        remark = request.data.get('remark', '')
        try:
            teacher = TeacherProfile.objects.get(id=pk)
        except TeacherProfile.DoesNotExist:
            return api_error('教师不存在', status=404)

        teacher.audit_status = 'approved' if action == 'approve' else 'rejected'
        teacher.audit_remark = remark
        teacher.save()

        if action == 'approve':
            msg = '恭喜，您的教师申请已通过审核！'
        else:
            msg = f'您的教师申请未通过审核，原因：{remark}' if remark else '您的教师申请未通过审核，请补充资料后重新提交。'
        NotificationService.create(teacher.user, 'system', '教师审核结果', msg)

        log_action(request.user, 'audit_teacher', 'teacher', str(pk),
                   f'审核结果: {teacher.audit_status}, 备注: {remark}', request)

        return api_response({'message': '审核完成', 'audit_status': teacher.audit_status})


class AdminTeacherDetailView(APIView):
    """教师审核详情（完整信息）"""
    permission_classes = [IsAdmin]

    def get(self, request, pk):
        try:
            t = TeacherProfile.objects.select_related('user').get(id=pk)
        except TeacherProfile.DoesNotExist:
            return api_error('教师不存在', status=404)

        data = {
            'id': str(t.id),
            'real_name': t.user.username,
            'gender': t.gender,
            'birth_year': t.birth_year,
            'age': t.age,
            'province': t.province,
            'city': t.city,
            'education': t.education,
            'major': t.major,
            'graduate_school': t.graduate_school,
            'graduation_year': t.graduation_year,
            'teaching_years': t.teaching_years,
            'teach_type': t.teach_type,
            'teaching_experience': t.teaching_experience,
            'teaching_cases': t.teaching_cases,
            'subjects': t.subjects,
            'grade_levels': t.grade_levels,
            'available_times': t.available_times,
            'price_min': float(t.price_min or 0),
            'price_max': float(t.price_max or 0),
            'introduction': t.introduction,
            'id_type': t.id_type,
            'id_number': mask_id_number(t.id_number or ''),
            'id_card_front': t.id_card_front,
            'id_card_back': t.id_card_back,
            'certification_images': t.certification_images,
            'edu_images': t.edu_images,
            'exp_images': t.exp_images,
            'use_teacher_title': t.use_teacher_title,
            'audit_status': t.audit_status,
            'audit_remark': t.audit_remark,
            'avg_rating': float(t.avg_rating or 0),
            'review_count': t.review_count,
            'price_description': t.price_description,
            'phone': mask_phone(t.user.phone if t.user else ''),
            'user_id': str(t.user.id) if t.user else None,
            'created_at': t.created_at.isoformat() if t.created_at else '',
        }
        return api_response(data)


class AdminTeacherLogView(APIView):
    """查看某教师的审核操作日志"""
    permission_classes = [IsAdmin]

    def get(self, request, pk):
        logs = AdminLog.objects.filter(
            target_type='teacher', target_id=str(pk)
        ).select_related('admin').order_by('-created_at')[:20]
        data = [{
            'admin_name': l.admin.username if l.admin else '',
            'action': l.get_action_display(),
            'detail': l.detail,
            'time': l.created_at.isoformat()
        } for l in logs]
        return api_response({'results': data})

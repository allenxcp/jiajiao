from rest_framework.views import APIView
from django.core.paginator import Paginator
from common.utils.response import api_response, api_error
from common.utils.permissions import IsAdmin
from apps.review.models import Review
from .utils import log_action


class AdminReviewView(APIView):
    """评价管理"""
    permission_classes = [IsAdmin]

    def get(self, request, pk=None):
        if pk:
            return self._get_detail(pk)

        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        teacher_name = request.GET.get('teacher_name', '')
        rating_min = request.GET.get('rating_min', '')
        status = request.GET.get('status', '')
        date_from = request.GET.get('date_from', '')

        qs = Review.objects.select_related('teacher', 'student').all()
        if teacher_name:
            qs = qs.filter(teacher__user__username__contains=teacher_name)
        if rating_min:
            qs = qs.filter(rating__gte=int(rating_min))
        if status:
            qs = qs.filter(status=status)
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)

        qs = qs.order_by('-created_at')
        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)

        results = [{
            'id': r.id, 'rating': r.rating, 'content': r.content,
            'tags': r.tags, 'is_anonymous': r.is_anonymous,
            'status': r.status, 'reply': r.reply,
            'teacher_name': r.teacher.user.username if r.teacher else '',
            'student_name': r.student.username if r.student else '',
            'created_at': r.created_at.isoformat() if r.created_at else '',
        } for r in page_obj]

        return api_response({
            'results': results, 'total': paginator.count,
            'page': page, 'page_size': page_size
        })

    def _get_detail(self, pk):
        try:
            r = Review.objects.select_related('teacher', 'student').get(id=pk)
        except Review.DoesNotExist:
            return api_error('评价不存在', status=404)

        return api_response({
            'id': r.id, 'rating': r.rating, 'content': r.content,
            'tags': r.tags, 'is_anonymous': r.is_anonymous,
            'status': r.status, 'reply': r.reply,
            'teacher': {
                'real_name': r.teacher.user.username if r.teacher else '',
            } if r.teacher else None,
            'student': {
                'username': r.student.username if r.student else '',
            } if r.student else None,
            'created_at': r.created_at.isoformat() if r.created_at else '',
        })


class AdminReviewStatusView(APIView):
    """评价状态修改"""
    permission_classes = [IsAdmin]

    def put(self, request, pk):
        try:
            review = Review.objects.get(id=pk)
        except Review.DoesNotExist:
            return api_error('评价不存在', status=404)

        new_status = request.data.get('status', '')
        if new_status not in ('hidden', 'approved', 'rejected'):
            return api_error('无效的状态')

        review.status = new_status
        review.save()
        log_action(request.user, 'audit_teacher', 'review', str(pk),
                   f'评价状态改为: {new_status}', request)
        return api_response({'message': '操作成功'})

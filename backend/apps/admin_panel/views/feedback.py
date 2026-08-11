from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from common.utils.response import api_response
from common.utils.permissions import IsAdmin
from ..models import Feedback


class FeedbackSubmitView(APIView):
    """用户提交反馈 - 允许匿名访问"""
    permission_classes = [AllowAny]

    def post(self, request):
        content = request.data.get('content')
        contact = request.data.get('contact', '')

        if not content or len(content.strip()) < 10:
            return api_response({'error': '反馈内容至少需要10个字符'}, code=400)

        Feedback.objects.create(
            user=request.user if request.user.is_authenticated else None,
            content=content.strip(),
            contact=contact.strip() if contact else None
        )

        return api_response({'message': '反馈提交成功，我们会尽快处理'})


class AdminFeedbackView(APIView):
    """管理员查看反馈列表"""
    permission_classes = [IsAdmin]

    def get(self, request):
        status = request.query_params.get('status')
        queryset = Feedback.objects.all()

        if status:
            queryset = queryset.filter(status=status)

        paginator = PageNumberPagination()
        paginator.page_size = 20
        result = paginator.paginate_queryset(queryset, request)

        data = []
        for item in result:
            data.append({
                'id': str(item.id),
                'user_id': str(item.user.id) if item.user else '',
                'user_name': item.user.username if item.user else '匿名用户',
                'content': item.content,
                'contact': item.contact or '',
                'status': item.status,
                'status_label': item.get_status_display(),
                'reply': item.reply or '',
                'replied_by': item.replied_by.username if item.replied_by else '',
                'replied_at': item.replied_at.isoformat() if item.replied_at else '',
                'created_at': item.created_at.isoformat(),
            })

        return paginator.get_paginated_response(data)


class AdminFeedbackReplyView(APIView):
    """管理员回复反馈"""
    permission_classes = [IsAdmin]

    def put(self, request, feedback_id):
        try:
            feedback = Feedback.objects.get(id=feedback_id)
        except Feedback.DoesNotExist:
            return api_response({'error': '反馈不存在'}, code=404)

        reply = request.data.get('reply')
        status = request.data.get('status')

        if reply:
            feedback.reply = reply
            feedback.replied_by = request.user
            feedback.replied_at = request.user.last_login if request.user.last_login else None
            feedback.status = 'replied'

        if status and status in ['pending', 'replied', 'resolved']:
            feedback.status = status

        feedback.save()

        return api_response({'message': '操作成功'})

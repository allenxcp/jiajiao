from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from common.utils.response import api_response, api_error
from common.utils.permissions import IsStudentOrParent, IsTeacher
from .models import Review
from .serializers import ReviewSerializer
from apps.users.models import TeacherProfile


class ReviewViewSet(viewsets.GenericViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action == 'list':
            return []
        return [IsAuthenticated()]

    @action(methods=['get'], detail=False, permission_classes=[])
    def list(self, request):
        """教师评价列表"""
        teacher_id = request.query_params.get('teacher_id')
        if not teacher_id:
            return api_error('请指定教师ID')
        reviews = Review.objects.filter(teacher_id=teacher_id, status='approved').select_related('student').order_by('-created_at')
        return api_response({'results': ReviewSerializer(reviews, many=True).data})

    @action(methods=['post'], detail=False, permission_classes=[IsAuthenticated, IsStudentOrParent])
    def create(self, request):
        """提交评价"""
        serializer = ReviewSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error('参数错误', errors=serializer.errors)
        order_id = request.data.get('order_id')
        from apps.order.models import Order
        try:
            order = Order.objects.get(id=order_id, status='completed')
        except Order.DoesNotExist:
            return api_error('订单不存在或未完成')
        review = serializer.save(student=request.user, teacher=order.teacher, status='pending')
        return api_response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)

    @action(methods=['post'], detail=True, permission_classes=[IsAuthenticated, IsTeacher])
    def reply(self, request, pk=None):
        """教师回复"""
        review = self.get_object()
        teacher = TeacherProfile.objects.get(user=request.user)
        if review.teacher_id != teacher.id:
            return api_error('无权操作')
        review.reply = request.data.get('reply', '')
        review.save()
        return api_response(ReviewSerializer(review).data)

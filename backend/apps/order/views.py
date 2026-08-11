import logging
from django.conf import settings
from django.db import models as db_models
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from common.utils.response import api_response, api_error
from common.utils.permissions import IsTeacher
from .models import Order, Settlement
from .serializers import OrderSerializer, SettlementSerializer
from apps.users.models import TeacherProfile
from .services import generate_order_id, pay_order, withdraw_settlements, get_teacher_income

logger = logging.getLogger(__name__)

# 保持向后兼容（tasks/appointment_tasks.py 导入此函数）
__all__ = ['generate_order_id', 'OrderViewSet', 'TeacherIncomeView']


class OrderViewSet(viewsets.GenericViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role in ('student', 'parent'):
            return Order.objects.filter(
                db_models.Q(student=user) | db_models.Q(parent=user)
            ).select_related('appointment', 'teacher')
        elif user.role == 'teacher':
            try:
                teacher = TeacherProfile.objects.get(user=user)
                return Order.objects.filter(teacher=teacher).select_related('appointment')
            except TeacherProfile.DoesNotExist:
                return Order.objects.none()
        return Order.objects.none()

    @action(methods=['get'], detail=False)
    def list(self, request):
        qs = self.get_queryset().order_by('-created_at')
        return api_response({'results': OrderSerializer(qs, many=True).data})

    @action(methods=['get'], detail=True)
    def retrieve(self, request, pk=None):
        try:
            order = self.get_queryset().get(id=pk)
        except Order.DoesNotExist:
            return api_error('订单不存在', status=404)
        return api_response(OrderSerializer(order).data)

    @action(methods=['post'], detail=True, permission_classes=[IsAuthenticated])
    def pay(self, request, pk=None):
        """发起支付"""
        try:
            order = Order.objects.get(id=pk)
        except Order.DoesNotExist:
            return api_error('订单不存在')
        try:
            pay_order(order, request.data.get('method', 'wechat'))
        except ValueError as e:
            return api_error(str(e))
        return api_response({'message': '支付成功', 'transaction_id': order.transaction_id})

    @action(methods=['post'], detail=False, permission_classes=[IsAuthenticated])
    def withdraw(self, request):
        """教师提现申请"""
        try:
            amount = withdraw_settlements(request.user)
        except PermissionError as e:
            return api_error(str(e))
        except ValueError as e:
            return api_error(str(e))
        return api_response({'message': '提现申请已提交', 'amount': amount})

    @action(methods=['post'], detail=False, permission_classes=[])
    def payment_callback(self, request):
        """支付回调（签名验证）"""
        import hashlib
        sign = request.data.get('sign', '')
        order_no = request.data.get('order_no', '')
        # 验证签名：sign = md5(order_no + SECRET_KEY)
        expected_sign = hashlib.md5(f'{order_no}{settings.SECRET_KEY}'.encode()).hexdigest()
        if not sign or sign != expected_sign:
            logger.warning(f'Payment callback signature verification failed: order_no={order_no}')
            return Response({'code': 'FAIL', 'message': '签名验证失败'}, status=403)
        logger.info(f'Payment callback verified: order_no={order_no}')
        return Response({'code': 'SUCCESS', 'message': 'OK'})


class TeacherIncomeView(APIView):
    permission_classes = [IsAuthenticated, IsTeacher]

    def get(self, request):
        try:
            teacher = TeacherProfile.objects.get(user=request.user)
        except TeacherProfile.DoesNotExist:
            return api_error('教师资料不存在')
        return api_response(get_teacher_income(teacher))

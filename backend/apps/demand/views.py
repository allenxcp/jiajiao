from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.db.models import Count, Q
from common.utils.permissions import IsTeacher
from common.utils.response import api_response, api_error
from common.utils.helpers import GRADE_MAPPING
from .models import TutorDemand, DemandResponse
from .serializers import DemandSerializer, DemandResponseSerializer
from .services import respond_to_demand, save_draft


class DemandViewSet(viewsets.ModelViewSet):
    serializer_class = DemandSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_queryset(self):
        qs = TutorDemand.objects.annotate(reply_count=Count('responses'))
        user = self.request.user

        # 需求广场：所有用户（含登录用户）都可以浏览寻找中的需求
        if self.action == 'list':
            qs = qs.filter(status='寻找中').order_by('-created_at')

            # 处理筛选参数
            subject = self.request.query_params.get('subject', '')
            grade = self.request.query_params.get('grade', '')
            work_type = self.request.query_params.get('work_type', '')
            keyword = self.request.query_params.get('keyword', '')
            price_range = self.request.query_params.get('price_range', '')
            urgent = self.request.query_params.get('urgent', '')
            has_reply = self.request.query_params.get('has_reply', '')

            if subject:
                qs = qs.filter(subject=subject)
            if grade:
                qs = qs.filter(grade_level=grade)
            if work_type:
                qs = qs.filter(work_type=work_type)
            if keyword:
                qs = qs.filter(Q(title__contains=keyword) | Q(description__contains=keyword))
            if price_range:
                try:
                    parts = price_range.split('-')
                    if len(parts) == 2:
                        p_min = float(parts[0]) if parts[0] else 0
                        p_max = float(parts[1]) if parts[1] else float('inf')
                        # 价格区间重叠：需求预算范围与筛选范围有交集
                        qs = qs.filter(budget_min__lte=p_max, budget_max__gte=p_min)
                except (ValueError, IndexError):
                    pass
            if urgent == '1':
                qs = qs.filter(is_urgent=True)
            if has_reply == '1':
                qs = qs.filter(reply_count__gt=0)

            return qs

        # retrieve 和 respond 操作：允许查看/响应所有寻找中的需求
        if self.action in ('retrieve', 'respond'):
            return qs.all()

        # 其他 action 需要认证，只返回自己的需求
        if user.is_authenticated:
            return qs.filter(user=user).order_by('-created_at')
        return qs.none()

    def perform_create(self, serializer):
        """发布需求：删除已有草稿，状态设为审核中"""
        TutorDemand.objects.filter(user=self.request.user, status='暂存').delete()
        serializer.save(user=self.request.user, status='审核中', audit_status='pending')

    def perform_update(self, serializer):
        """更新需求：仅允许所有者操作"""
        demand = serializer.instance
        if demand.user != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('无权操作')
        serializer.save()

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        # 使用 F() 表达式避免并发竞态
        from django.db.models import F
        TutorDemand.objects.filter(id=instance.id).update(view_count=F('view_count') + 1)
        instance.refresh_from_db()
        return api_response(DemandSerializer(instance).data)

    @action(methods=['post'], detail=True, permission_classes=[IsAuthenticated])
    def respond(self, request, pk=None):
        demand = self.get_object()
        msg = request.data.get('message', '')
        is_public = request.data.get('is_public', True)
        try:
            resp = respond_to_demand(demand, request.user, msg, is_public=is_public)
        except ValueError as e:
            return api_error(str(e))
        return api_response(DemandResponseSerializer(resp).data, status=status.HTTP_201_CREATED)

    @action(methods=['get'], detail=False, permission_classes=[AllowAny])
    def recommendations(self, request):
        """获取需求推荐"""
        demand_id = request.query_params.get('demand_id')
        if demand_id:
            from django.core.cache import cache
            cached = cache.get(f'recommendations:demand:{demand_id}')
            if cached:
                return api_response({'results': cached})
        return api_response({'results': []})

    @action(methods=['post'], detail=False, permission_classes=[IsAuthenticated])
    def save_draft(self, request):
        """保存暂存需求"""
        try:
            data = save_draft(request.user, request.data)
        except ValueError as e:
            return api_error(e)
        return api_response(data)

    @action(methods=['get'], detail=False, permission_classes=[IsAuthenticated])
    def get_draft(self, request):
        """获取暂存需求"""
        draft = TutorDemand.objects.filter(user=request.user, status='暂存').first()
        if draft:
            return api_response(DemandSerializer(draft).data)
        return api_response(None)

    @action(methods=['get'], detail=False, permission_classes=[IsAuthenticated])
    def my_demands(self, request):
        """获取当前用户的所有需求"""
        qs = TutorDemand.objects.filter(user=request.user).annotate(
            reply_count=Count('responses')
        ).order_by('-created_at')
        data = DemandSerializer(qs, many=True).data
        return api_response({'results': data})

    @action(methods=['post'], detail=True, permission_classes=[IsAuthenticated])
    def pause(self, request, pk=None):
        """暂停需求"""
        demand = self.get_object()
        if demand.user != request.user:
            return api_error('无权操作')
        if demand.status != '寻找中':
            return api_error('仅寻找中的需求可暂停')
        demand.status = '暂存'
        demand.save()
        return api_response({'message': '需求已暂停'})

    @action(methods=['post'], detail=True, permission_classes=[IsAuthenticated])
    def stop(self, request, pk=None):
        """停止需求"""
        demand = self.get_object()
        if demand.user != request.user:
            return api_error('无权操作')
        if demand.status not in ('寻找中', '上课中'):
            return api_error('当前状态不可停止')
        demand.status = '结束'
        demand.save()
        return api_response({'message': '需求已结束'})

    @action(methods=['post'], detail=True, permission_classes=[IsAuthenticated])
    def resume(self, request, pk=None):
        """恢复需求"""
        demand = self.get_object()
        if demand.user != request.user:
            return api_error('无权操作')
        if demand.status != '暂存':
            return api_error('仅暂停的需求可恢复')
        demand.status = '寻找中'
        demand.save()
        return api_response({'message': '需求已恢复'})

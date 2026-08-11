"""AI 知识库管理 API 视图"""
import logging

from django.core.paginator import Paginator
from django.db.models import Q
from rest_framework import serializers
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.ai.models import AIKnowledgeBase
from apps.ai.service import AIChatService
from apps.accounts.authentication import JWTViaMainSystemAuthentication

logger = logging.getLogger(__name__)


def api_response(data=None, message='success', code=0, status=200):
    """统一成功响应"""
    resp = {'code': code, 'message': message}
    if data is not None:
        resp['data'] = data
    return Response(resp, status=status)


def api_error(message='error', code=400, status=400):
    """统一错误响应"""
    return Response({'code': code, 'message': message, 'data': None}, status=status)


class AIKnowledgeBaseSerializer(serializers.ModelSerializer):
    """AI 知识库序列化器"""

    class Meta:
        model = AIKnowledgeBase
        fields = '__all__'
        read_only_fields = ['id', 'created_at']


class AIKnowledgeBaseListView(APIView):
    """知识库列表 / 新增"""
    authentication_classes = [JWTViaMainSystemAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """获取知识库列表"""
        category = request.query_params.get('category', '')
        is_active = request.query_params.get('is_active', '')
        keyword = request.query_params.get('keyword', '')
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))

        qs = AIKnowledgeBase.objects.all()
        if category:
            qs = qs.filter(category=category)
        if is_active == 'true':
            qs = qs.filter(is_active=True)
        elif is_active == 'false':
            qs = qs.filter(is_active=False)

        # SQLite 不支持 JSONField 的 contains 查询，关键词在 Python 中过滤
        items = list(qs.order_by('sort_order', '-created_at'))
        if keyword:
            keyword_lower = keyword.lower()
            items = [
                item for item in items
                if keyword_lower in (item.question or '').lower()
                or any(keyword_lower in (k or '').lower() for k in (item.keywords or []))
            ]

        paginator = Paginator(items, page_size)
        page_obj = paginator.get_page(page)
        serializer = AIKnowledgeBaseSerializer(page_obj, many=True)
        return api_response({
            'results': serializer.data,
            'total': paginator.count,
            'page': page,
            'page_size': page_size,
            'has_next': page_obj.has_next(),
        })

    def post(self, request):
        """新增知识条目"""
        # 仅管理员可操作
        if request.user.role != 'admin':
            return api_error('权限不足', code=4003, status=403)

        serializer = AIKnowledgeBaseSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return api_response(serializer.data, message='创建成功')
        return api_error('参数错误', code=400, status=400)


class AIKnowledgeBaseImportView(APIView):
    """批量导入知识库条目"""
    authentication_classes = [JWTViaMainSystemAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """接收 JSON 数组批量创建知识库条目"""
        # 仅管理员可操作
        if request.user.role != 'admin':
            return api_error('权限不足', code=4003, status=403)

        items = request.data
        if not isinstance(items, list):
            return api_error('请提供 JSON 数组', code=400, status=400)

        created = []
        for index, item in enumerate(items):
            serializer = AIKnowledgeBaseSerializer(data=item)
            if serializer.is_valid():
                serializer.save()
                created.append(serializer.data)
            else:
                return api_error(
                    f'第 {index + 1} 条参数错误: {serializer.errors}',
                    code=400, status=400,
                )

        return api_response(
            {'created': len(created), 'results': created},
            message='导入成功',
        )


class AIKnowledgeBaseDetailView(APIView):
    """知识库详情 / 修改 / 删除"""
    authentication_classes = [JWTViaMainSystemAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        """获取知识条目详情"""
        try:
            kb = AIKnowledgeBase.objects.get(id=pk)
        except AIKnowledgeBase.DoesNotExist:
            return api_error('知识条目不存在', code=4004, status=404)

        serializer = AIKnowledgeBaseSerializer(kb)
        return api_response(serializer.data)

    def put(self, request, pk):
        """修改知识条目"""
        if request.user.role != 'admin':
            return api_error('权限不足', code=4003, status=403)

        try:
            kb = AIKnowledgeBase.objects.get(id=pk)
        except AIKnowledgeBase.DoesNotExist:
            return api_error('知识条目不存在', code=4004, status=404)

        serializer = AIKnowledgeBaseSerializer(kb, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return api_response(serializer.data, message='更新成功')
        return api_error('参数错误', code=400, status=400)

    def delete(self, request, pk):
        """删除知识条目"""
        if request.user.role != 'admin':
            return api_error('权限不足', code=4003, status=403)

        try:
            kb = AIKnowledgeBase.objects.get(id=pk)
        except AIKnowledgeBase.DoesNotExist:
            return api_error('知识条目不存在', code=4004, status=404)

        kb.delete()
        return api_response({'id': str(pk)}, message='删除成功')


class AIWelcomeMessageView(APIView):
    """获取 AI 欢迎语和快捷操作"""
    authentication_classes = [JWTViaMainSystemAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return api_response({
            'welcome_message': AIChatService.WELCOME_MESSAGE,
            'quick_actions': AIChatService.QUICK_ACTIONS,
        })

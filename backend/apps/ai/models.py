"""AI 助手模型"""
import uuid
from django.db import models


class AIKnowledgeBase(models.Model):
    """AI 知识库"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    keywords = models.JSONField('关键词列表', default=list)
    question = models.CharField('标准问题', max_length=200)
    answer = models.TextField('回答内容')
    quick_replies = models.JSONField('快捷回复', default=list, blank=True)
    category = models.CharField('分类', max_length=50, default='general')
    is_active = models.BooleanField('是否启用', default=True)
    sort_order = models.IntegerField('排序', default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'im_ai_knowledge_base'
        ordering = ['sort_order', '-created_at']

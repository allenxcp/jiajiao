"""AI 知识库管理 API 路由"""
from django.urls import path
from .views import (
    AIKnowledgeBaseListView,
    AIKnowledgeBaseDetailView,
    AIKnowledgeBaseImportView,
    AIWelcomeMessageView,
)

urlpatterns = [
    path('knowledge/', AIKnowledgeBaseListView.as_view(), name='ai-knowledge-list'),
    path('knowledge/import/', AIKnowledgeBaseImportView.as_view(), name='ai-knowledge-import'),
    path('knowledge/<uuid:pk>/', AIKnowledgeBaseDetailView.as_view(), name='ai-knowledge-detail'),
    path('welcome/', AIWelcomeMessageView.as_view(), name='ai-welcome'),
]

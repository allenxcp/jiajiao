"""AI 助手测试

覆盖：
- AIKnowledgeBase 模型 CRUD
- AIChatService.get_response: 知识库匹配 / 意图匹配 / 转人工 / 兜底回复 / 退款不误触发
- AIKnowledgeBaseImportView 批量导入

可独立运行：python manage.py test apps.ai
"""
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.core.cache import cache

from rest_framework.test import APIClient

from apps.ai.models import AIKnowledgeBase
from apps.ai.service import AIChatService
from apps.accounts.models import UserCache


def make_mock_user(user_id='u-admin', role='admin', username='管理员'):
    return type('MockIMUser', (), {
        'id': str(user_id),
        'user_id': str(user_id),
        'role': role,
        'username': username,
        'avatar': '/avatar/admin.png',
        'is_authenticated': True,
    })()


def create_user_cache(user_id='u-admin', role='admin', username='管理员'):
    return UserCache.objects.update_or_create(
        user_id=str(user_id),
        defaults={
            'username': username, 'phone': '13800000000',
            'role': role, 'avatar': '/avatar/admin.png', 'is_online': False,
        },
    )[0]


# ---------------------------------------------------------------------------
# 知识库模型测试
# ---------------------------------------------------------------------------

class AIKnowledgeBaseTest(TestCase):
    """AI 知识库 CRUD"""

    def test_create_knowledge(self):
        kb = AIKnowledgeBase.objects.create(
            keywords=['注册', '账号'],
            question='如何注册账号？',
            answer='点击注册按钮，输入手机号即可。',
            quick_replies=[{'label': '转人工', 'action': 'transfer'}],
            category='account',
        )
        self.assertEqual(kb.category, 'account')
        self.assertTrue(kb.is_active)
        self.assertEqual(kb.sort_order, 0)
        self.assertEqual(kb.keywords, ['注册', '账号'])
        self.assertIsNotNone(kb.id)
        self.assertIsNotNone(kb.created_at)

    def test_default_values(self):
        kb = AIKnowledgeBase.objects.create(
            question='Q', answer='A',
        )
        self.assertEqual(kb.keywords, [])
        self.assertEqual(kb.quick_replies, [])
        self.assertEqual(kb.category, 'general')
        self.assertTrue(kb.is_active)

    def test_ordering(self):
        AIKnowledgeBase.objects.create(question='Q1', answer='A1', sort_order=2)
        AIKnowledgeBase.objects.create(question='Q2', answer='A2', sort_order=1)
        ordered = list(AIKnowledgeBase.objects.all())
        self.assertEqual(ordered[0].question, 'Q2')  # sort_order 小的在前
        self.assertEqual(ordered[1].question, 'Q1')

    def test_str_representation_of_fields(self):
        kb = AIKnowledgeBase.objects.create(
            question='如何注册', answer='答案', keywords=['注册'],
        )
        self.assertEqual(kb.question, '如何注册')
        self.assertEqual(kb.answer, '答案')


# ---------------------------------------------------------------------------
# AIChatService 测试
# ---------------------------------------------------------------------------

class AIChatServiceTest(TestCase):
    """AIChatService.get_response 行为测试"""

    def setUp(self):
        cache.clear()
        # 创建一条注册相关的知识库条目
        self.kb = AIKnowledgeBase.objects.create(
            keywords=['注册', '账号', '创建账号'],
            question='如何注册账号？',
            answer='您可以通过手机号验证码快速注册账号。点击登录页面的"注册"按钮，'
                   '输入手机号并获取验证码即可完成注册。',
            quick_replies=[
                {'label': '我的课程', 'action': '/appointments', 'icon': '📚'},
                {'label': '转人工客服', 'action': 'transfer', 'icon': '👤'},
            ],
            category='account',
            sort_order=1,
        )

    def test_knowledge_base_match(self):
        """输入"怎么注册"应返回知识库中注册相关回答"""
        result = AIChatService.get_response('怎么注册账号')
        self.assertEqual(
            result['content'], self.kb.answer,
            '应命中知识库返回注册相关回答',
        )
        self.assertEqual(result['quick_replies'], self.kb.quick_replies)
        self.assertFalse(result['transfer'])

    def test_knowledge_base_match_single_keyword(self):
        """仅包含单关键词"账号"也应命中"""
        result = AIChatService.get_response('我的账号有问题')
        self.assertEqual(result['content'], self.kb.answer)

    def test_intent_match_greeting(self):
        """输入"你好"应返回问候意图"""
        result = AIChatService.get_response('你好')
        self.assertEqual(
            result['content'],
            '您好！很高兴为您服务。请问有什么可以帮您的？',
        )
        self.assertFalse(result['transfer'])
        self.assertTrue(len(result['quick_replies']) > 0)

    def test_intent_match_greeting_variants(self):
        for text in ['hi', 'hello', '嗨', '在吗']:
            result = AIChatService.get_response(text)
            self.assertIn('您好', result['content'])

    def test_transfer_to_human(self):
        """输入"转人工"应返回 transfer=True"""
        result = AIChatService.get_response('转人工')
        self.assertTrue(result['transfer'])
        self.assertIn('转接', result['content'])

    def test_transfer_keyword_variants(self):
        # 必须同时命中意图关键词与 transfer_keywords
        # transfer_keywords = ['转人工', '客服', '真人', '转接']
        for text in ['客服', '我要找真人', '转人工客服']:
            result = AIChatService.get_response(text)
            self.assertTrue(result['transfer'], f'"{text}" 应触发转接')

    def test_transfer_only_keyword_no_intent_not_trigger(self):
        """仅含 transfer 关键字但未命中任何意图 -> 兜底，不触发转接"""
        # "转接" 不在任一意图关键词中，故 _match_intent 返回 None
        result = AIChatService.get_response('帮我转接')
        self.assertEqual(result['content'], AIChatService.FALLBACK_ANSWER)
        self.assertFalse(result['transfer'])

    def test_fallback_reply(self):
        """随机文字应返回兜底回复"""
        result = AIChatService.get_response('xyzqwerty随机无关内容')
        self.assertEqual(result['content'], AIChatService.FALLBACK_ANSWER)
        self.assertEqual(result['quick_replies'], AIChatService.FALLBACK_QUICK_REPLIES)
        self.assertFalse(result['transfer'])

    def test_refund_intent_does_not_trigger_transfer(self):
        """输入"退款"意图不应误触发转接（仅返回转人工快捷回复）"""
        result = AIChatService.get_response('我要退款')
        self.assertFalse(
            result['transfer'],
            '退款意图应返回快捷回复但不自动触发转接',
        )
        # 应命中退款意图
        self.assertIn('退款', result['content'])

    def test_case_insensitive_match(self):
        """英文关键词大小写不敏感"""
        result = AIChatService.get_response('HELLO')
        self.assertIn('您好', result['content'])

    def test_empty_message_falls_back(self):
        result = AIChatService.get_response('   ')
        self.assertEqual(result['content'], AIChatService.FALLBACK_ANSWER)

    def test_return_keys_complete(self):
        """返回字典应包含 content/quick_replies/transfer 三个键"""
        result = AIChatService.get_response('你好')
        self.assertIn('content', result)
        self.assertIn('quick_replies', result)
        self.assertIn('transfer', result)

    def test_knowledge_base_takes_priority_over_intent(self):
        """知识库匹配优先于意图匹配"""
        # 创建一条与意图关键词冲突的知识库
        AIKnowledgeBase.objects.create(
            keywords=['你好'], question='自定义你好', answer='自定义你好回答',
        )
        result = AIChatService.get_response('你好')
        self.assertEqual(result['content'], '自定义你好回答')

    def test_inactive_knowledge_base_not_matched(self):
        """停用的知识库条目不应被匹配"""
        AIKnowledgeBase.objects.create(
            keywords=['特殊词xyz'], question='Q', answer='停用答案',
            is_active=False,
        )
        result = AIChatService.get_response('特殊词xyz')
        self.assertNotEqual(result['content'], '停用答案')


# ---------------------------------------------------------------------------
# 批量导入视图测试
# ---------------------------------------------------------------------------

class AIImportViewTest(TestCase):
    """AI 知识库批量导入"""

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.admin = make_mock_user(role='admin')
        create_user_cache(self.admin.id, role='admin')
        self.client.force_authenticate(user=self.admin)

    def test_import_batch_success(self):
        items = [
            {
                'keywords': ['充值', '余额'],
                'question': '如何充值？',
                'answer': '在个人中心点击充值即可。',
                'category': 'payment',
                'sort_order': 10,
            },
            {
                'keywords': ['投诉', '举报'],
                'question': '如何投诉？',
                'answer': '请转人工客服处理。',
                'category': 'complaint',
            },
        ]
        resp = self.client.post(
            reverse('ai-knowledge-import'), items, format='json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], '导入成功')
        self.assertEqual(resp.data['data']['created'], 2)
        self.assertEqual(AIKnowledgeBase.objects.count(), 2)

    def test_import_requires_admin(self):
        student = make_mock_user('u-student', role='student')
        self.client.force_authenticate(user=student)
        resp = self.client.post(
            reverse('ai-knowledge-import'), [], format='json',
        )
        self.assertEqual(resp.status_code, 403)

    def test_import_requires_list(self):
        resp = self.client.post(
            reverse('ai-knowledge-import'), {'question': 'Q'}, format='json',
        )
        self.assertEqual(resp.status_code, 400)

    def test_import_invalid_item_returns_error(self):
        """批量导入中某条参数错误应返回 400，前序已保存的条目保留"""
        items = [
            {'keywords': ['ok'], 'question': 'Q', 'answer': 'A'},
            {'keywords': ['bad']},  # 缺少 question/answer
        ]
        resp = self.client.post(
            reverse('ai-knowledge-import'), items, format='json',
        )
        self.assertEqual(resp.status_code, 400)
        # 视图逐条保存（非事务），第一条已创建
        self.assertEqual(AIKnowledgeBase.objects.count(), 1)
        self.assertEqual(AIKnowledgeBase.objects.first().question, 'Q')

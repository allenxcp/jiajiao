"""AI 聊天服务"""
import logging
from apps.ai.models import AIKnowledgeBase
from apps.accounts.models import UserCache

logger = logging.getLogger(__name__)


class AIChatService:
    """AI 智能助手聊天服务

    通过关键词匹配知识库 + 常见意图识别 + 兜底回复
    实现自动应答，并支持转接人工客服。
    """

    WELCOME_MESSAGE = '您好！我是小迪助手，有什么可以帮您的吗？'

    QUICK_ACTIONS = [
        {'label': '我的课程', 'action': '/appointments', 'icon': '📚'},
        {'label': '发布需求', 'action': '/demands/create', 'icon': '📢'},
        {'label': '找老师', 'action': '/teachers', 'icon': '🔍'},
        {'label': '转人工客服', 'action': 'transfer', 'icon': '👤'},
    ]

    # 常见意图关键词映射
    INTENT_PATTERNS = {
        '你好': {
            'keywords': ['你好', 'hello', 'hi', '嗨', '在吗', '有人吗'],
            'answer': '您好！很高兴为您服务。请问有什么可以帮您的？',
            'quick_replies': QUICK_ACTIONS,
        },
        '课程': {
            'keywords': ['课程', '上课', '预约', '试课', '课时'],
            'answer': '您可以在"我的课程"中查看和管理已预约的课程。如需预约新课程，可以在教师详情页点击"预约"按钮。',
            'quick_replies': [
                {'label': '我的课程', 'action': '/appointments', 'icon': '📚'},
                {'label': '找老师', 'action': '/teachers', 'icon': '🔍'},
            ],
        },
        '需求': {
            'keywords': ['需求', '发布', '找老师', '辅导', '家教'],
            'answer': '您可以发布需求来寻找合适的老师。点击"发布需求"，填写科目、年级、预算等信息，教师会主动响应您的需求。',
            'quick_replies': [
                {'label': '发布需求', 'action': '/demands/create', 'icon': '📢'},
                {'label': '找老师', 'action': '/teachers', 'icon': '🔍'},
            ],
        },
        '退款': {
            'keywords': ['退款', '退费', '取消', '退钱', '退还'],
            'answer': '关于退款问题，建议您联系人工客服处理。',
            'quick_replies': [
                {'label': '转人工客服', 'action': 'transfer', 'icon': '👤'},
            ],
        },
        '人工': {
            'keywords': ['人工', '客服', '转人工', '人工服务', '真人'],
            'answer': '好的，正在为您转接人工客服，请稍候...',
            'quick_replies': [],
        },
        '谢谢': {
            'keywords': ['谢谢', '感谢', 'thanks', '多谢'],
            'answer': '不客气！很高兴能帮到您。如果还有其他问题，随时找我哦！',
            'quick_replies': QUICK_ACTIONS,
        },
    }

    # 兜底回复
    FALLBACK_ANSWER = '抱歉，我暂时无法理解您的问题。您可以尝试以下操作，或转接人工客服为您服务。'
    FALLBACK_QUICK_REPLIES = QUICK_ACTIONS

    @classmethod
    def get_response(cls, user_message, user=None):
        """获取 AI 回复

        先匹配知识库，再匹配常见意图，最后兜底回复。

        :param user_message: 用户消息文本
        :param user: 用户对象（可选）
        :return: dict {
            'content': 回复内容,
            'quick_replies': 快捷回复列表,
            'transfer': 是否需要转接人工,
        }
        """
        message_lower = user_message.lower().strip()

        # 1. 匹配 AI 知识库
        kb_result = cls._match_knowledge_base(message_lower)
        if kb_result:
            return kb_result

        # 2. 匹配常见意图
        intent_result = cls._match_intent(message_lower)
        if intent_result:
            # 仅当用户明确输入转人工关键词时才触发转接，不依据 answer 内容判断
            transfer_keywords = ['转人工', '客服', '真人', '转接']
            need_transfer = any(kw in message_lower for kw in transfer_keywords)
            return {
                'content': intent_result['answer'],
                'quick_replies': intent_result.get('quick_replies', []),
                'transfer': need_transfer,
            }

        # 3. 兜底回复
        return {
            'content': cls.FALLBACK_ANSWER,
            'quick_replies': cls.FALLBACK_QUICK_REPLIES,
            'transfer': False,
        }

    @classmethod
    def _match_knowledge_base(cls, message):
        """匹配 AI 知识库"""
        try:
            kb_entries = AIKnowledgeBase.objects.filter(is_active=True)
            for entry in kb_entries:
                keywords = entry.keywords or []
                for keyword in keywords:
                    if keyword.lower() in message:
                        return {
                            'content': entry.answer,
                            'quick_replies': entry.quick_replies or [],
                            'transfer': False,
                        }
        except Exception as e:
            logger.warning(f'知识库匹配异常: {e}')
        return None

    @classmethod
    def _match_intent(cls, message):
        """匹配常见意图"""
        for intent_name, pattern in cls.INTENT_PATTERNS.items():
            for keyword in pattern['keywords']:
                if keyword in message:
                    return {
                        'answer': pattern['answer'],
                        'quick_replies': pattern.get('quick_replies', []),
                    }
        return None

    @classmethod
    def transfer_to_human(cls, user=None):
        """转接人工客服

        查找在线管理员，返回转接信息。

        :param user: 需要转接的用户对象（可选）
        :return: dict {
            'success': 是否成功找到在线管理员,
            'admin_id': 管理员用户ID,
            'admin_name': 管理员名称,
            'message': 提示消息,
        }
        """
        try:
            admin = UserCache.objects.filter(
                role='admin', is_online=True
            ).first()

            if admin:
                return {
                    'success': True,
                    'admin_id': admin.user_id,
                    'admin_name': admin.username or f'客服{admin.user_id[-4:]}',
                    'message': f'已为您转接客服 {admin.username or admin.user_id[-4:]}',
                }

            return {
                'success': False,
                'admin_id': None,
                'admin_name': None,
                'message': '当前没有在线客服，请留言，我们会尽快回复您。',
            }
        except Exception as e:
            logger.error(f'转接人工客服异常: {e}')
            return {
                'success': False,
                'admin_id': None,
                'admin_name': None,
                'message': '转接服务暂时不可用，请稍后重试。',
            }

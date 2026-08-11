"""初始化 AI 知识库数据管理命令"""
from django.core.management.base import BaseCommand

from apps.ai.models import AIKnowledgeBase
from apps.ai.initial_data import KNOWLEDGE_BASE_INIT


class Command(BaseCommand):
    help = '将 initial_data.py 中的知识库数据写入数据库'

    def handle(self, *args, **options):
        created_count = 0
        skipped_count = 0

        for item in KNOWLEDGE_BASE_INIT:
            obj, created = AIKnowledgeBase.objects.get_or_create(
                question=item['question'],
                defaults={
                    'keywords': item.get('keywords', []),
                    'answer': item.get('answer', ''),
                    'quick_replies': item.get('quick_replies', []),
                    'category': item.get('category', 'general'),
                    'is_active': True,
                    'sort_order': item.get('sort_order', 0),
                },
            )
            if created:
                created_count += 1
            else:
                skipped_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'初始化完成：新增 {created_count} 条，跳过 {skipped_count} 条已存在记录'
        ))

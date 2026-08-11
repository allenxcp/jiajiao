"""初始化 AI 机器人用户缓存记录"""
from django.core.management.base import BaseCommand

from apps.accounts.models import UserCache


class Command(BaseCommand):
    help = '创建或更新 AI 机器人（小迪助手）的 UserCache 记录，使其作为真正的系统用户存在'

    def handle(self, *args, **options):
        obj, created = UserCache.objects.update_or_create(
            user_id='ai_bot',
            defaults={
                'username': '小迪助手',
                'avatar': '/static/ai-avatar.png',
                'role': 'bot',
                'is_online': True,
            },
        )

        action = '创建' if created else '更新'
        self.stdout.write(self.style.SUCCESS(
            f'AI 机器人用户记录已{action}: user_id={obj.user_id}, username={obj.username}, role={obj.role}'
        ))

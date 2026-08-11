from django.core.management.base import BaseCommand
from apps.users.models import User


class Command(BaseCommand):
    help = '创建默认管理员账号'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            default='admin',
            help='管理员用户名（默认: admin）',
        )
        parser.add_argument(
            '--password',
            default='admin123456',
            help='管理员密码（默认: admin123456）',
        )
        parser.add_argument(
            '--phone',
            default='13800000000',
            help='管理员手机号（默认: 13800000000）',
        )

    def handle(self, *args, **options):
        username = options['username']
        password = options['password']
        phone = options['phone']

        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'phone': phone,
                'role': 'admin',
                'status': 'active',
            }
        )

        if not created:
            user.phone = phone
            user.role = 'admin'
            user.status = 'active'

        user.set_password(password)
        user.save()

        action = '创建' if created else '更新'
        self.stdout.write(self.style.SUCCESS(
            f'{action}管理员成功: 用户名={username}, 密码={password}'
        ))

import shutil
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = '清空除管理员外的测试业务数据，保留 admin 用户和基础配置'

    def add_arguments(self, parser):
        parser.add_argument(
            '--no-backup',
            action='store_true',
            help='跳过自动备份',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='只打印将要删除的数据量，不实际删除',
        )

    def handle(self, *args, **options):
        db_path = Path(settings.BASE_DIR) / 'db.sqlite3'
        backup_dir = Path(settings.BASE_DIR) / 'backups'

        # 1. 自动备份
        if not options['no_backup']:
            backup_dir.mkdir(parents=True, exist_ok=True)
            backup_name = f"db_before_clear_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sqlite3"
            backup_path = backup_dir / backup_name
            try:
                connection.close()
                shutil.copy2(db_path, backup_path)
                self.stdout.write(self.style.SUCCESS(f'已自动备份数据库到: {backup_path}'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'备份失败: {e}'))
                return

        # 2. 将要清理的模型（按依赖顺序，子表在前）
        models_to_clear = [
            # IM / 聊天
            'chat.Message',
            'chat.ChatMember',
            'chat.ChatRoom',
            'chat.Contact',
            'chat.FriendRequest',
            # AI
            'ai.AIKnowledgeBase',
            # 业务
            'review.Review',
            'appointment.Appointment',
            'order.Settlement',
            'order.Order',
            'demand.DemandResponse',
            'demand.TutorDemand',
            # 用户资料与收藏
            'users.Favorite',
            'users.Shortlist',
            'users.TeacherSchedule',
            'users.TeacherProfile',
            'users.StudentProfile',
            'users.Child',
            # 通知
            'notification.Notification',
            # 用户缓存/账户
            'accounts.UserCache',
            # IM 管理日志/报告
            'im_admin.MessageReport',
            'im_admin.UserPunishment',
            'im_admin.AdminLog',
            # 后台操作日志（可选，需要保留审计时注释掉）
            'admin_panel.UserActionLog',
            'admin_panel.AccessLog',
            'admin_panel.Feedback',
            # 非管理员用户（最后删除，保留 admin）
        ]

        # 3. 统计并删除
        total_deleted = 0
        for model_label in models_to_clear:
            try:
                model = self._get_model(model_label)
                count = model.objects.all().count()
                if options['dry_run']:
                    self.stdout.write(f'[dry-run] 将删除 {model_label}: {count} 条')
                elif count > 0:
                    deleted, _ = model.objects.all().delete()
                    total_deleted += deleted
                    self.stdout.write(self.style.SUCCESS(f'已清空 {model_label}: {deleted} 条'))
                else:
                    self.stdout.write(f'跳过 {model_label}: 0 条')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'清理 {model_label} 失败: {e}'))

        # 4. 删除非管理员用户
        try:
            from apps.users.models import User
            non_admin_count = User.objects.exclude(role='admin').count()
            if options['dry_run']:
                self.stdout.write(f'[dry-run] 将删除非管理员用户: {non_admin_count} 条')
            elif non_admin_count > 0:
                deleted, _ = User.objects.exclude(role='admin').delete()
                total_deleted += deleted
                self.stdout.write(self.style.SUCCESS(f'已删除非管理员用户: {deleted} 条'))
            else:
                self.stdout.write('跳过非管理员用户: 0 条')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'删除非管理员用户失败: {e}'))

        if not options['dry_run']:
            self.stdout.write(self.style.SUCCESS(f'清理完成，共删除 {total_deleted} 条记录'))
            self.stdout.write(self.style.WARNING('注意：数据库文件已修改，请刷新页面或重启服务。'))

    def _get_model(self, label):
        from django.apps import apps
        return apps.get_model(label)

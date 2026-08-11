"""Notification service."""
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    @staticmethod
    def create(user_id, notification_type, title, content, related_id=None, source_announcement_id=None):
        """发送通知（通过 IM 系统推送）

        新通知不再写入本地 Notification 表，而是调用 IM 系统发送系统消息。
        本地 Notification/Announcement 模型保留用于历史数据查询。
        """
        from apps.im_client import IMClient
        # 兼容调用方传入 User 对象或 user_id
        if hasattr(user_id, 'id'):
            user_id = user_id.id
        try:
            IMClient.send_system_message(
                user_id=str(user_id),
                title=title,
                content=content,
                msg_type='card',
                card_data={
                    'card_type': notification_type,
                    'title': title,
                    'url': str(related_id) if related_id else '',
                }
            )
        except Exception as e:
            logger.warning(f'IM 推送失败，通知已跳过: {e}')

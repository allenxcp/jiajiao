"""
IM 系统服务客户端

合并后不再通过 HTTP 调用 IM 系统，改为直接调用 ChatService。
供主系统各模块（NotificationService 等）发送 IM 消息。
"""
import logging

logger = logging.getLogger(__name__)


class IMClient:
    """IM 系统服务客户端（直接调用）"""

    @classmethod
    def send_system_message(cls, user_id, title, content, msg_type='system', card_data=None):
        """发送系统消息给指定用户"""
        try:
            from apps.chat.services import ChatService
            return ChatService.send_system_message(
                target_user_id=user_id,
                title=title,
                content=content,
                msg_type=msg_type,
                card_data=card_data,
            )
        except Exception as e:
            logger.error(f'IM send_system_message failed: {e}')
            return {'code': -1, 'message': str(e)}

    @classmethod
    def create_room(cls, name, related_type='', related_id='', member_ids=None):
        """创建业务群组"""
        try:
            from apps.chat.services import ChatService
            return ChatService.create_room(
                name=name,
                related_type=related_type,
                related_id=related_id,
                member_ids=member_ids,
            )
        except Exception as e:
            logger.error(f'IM create_room failed: {e}')
            return {'code': -1, 'message': str(e)}

    @classmethod
    def create_course_group(cls, course_id, course_name, member_ids):
        """创建课程群组（便捷方法）"""
        return cls.create_room(
            name=f'课程群：{course_name}',
            related_type='course',
            related_id=course_id,
            member_ids=member_ids,
        )

    @classmethod
    def broadcast(cls, target_user_ids, title, content):
        """群发消息"""
        sent_count = 0
        failed_count = 0
        for uid in target_user_ids:
            result = cls.send_system_message(uid, title, content, msg_type='system')
            if isinstance(result, dict) and result.get('code') == 0:
                sent_count += 1
            else:
                failed_count += 1
        return {
            'code': 0,
            'message': '群发完成',
            'data': {
                'sent_count': sent_count,
                'failed_count': failed_count,
            }
        }

    @classmethod
    def add_members(cls, room_id, member_ids):
        """向群组添加成员"""
        try:
            from apps.chat.services import ChatService
            return ChatService.add_members(
                room_id=room_id,
                member_ids=member_ids,
            )
        except Exception as e:
            logger.error(f'IM add_members failed: {e}')
            return {'code': -1, 'message': str(e)}

    @classmethod
    def get_user_status(cls, user_ids):
        """查询用户在线状态"""
        try:
            from apps.chat.services import ChatService
            status = ChatService.get_user_status(user_ids)
            return {'code': 0, 'message': 'success', 'data': status}
        except Exception as e:
            logger.error(f'IM get_user_status failed: {e}')
            return {'code': -1, 'message': str(e)}

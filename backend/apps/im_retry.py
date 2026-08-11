"""IM 消息重试服务

当 IMClient 调用 IM 系统失败时，将失败消息暂存到 Django cache，
由 Celery beat 定时任务调用 retry_failed_messages 重新投递，
成功则移除，失败则保留等待下次重试。
"""
import uuid
import logging

from django.core.cache import cache

logger = logging.getLogger(__name__)

# 失败消息队列在 cache 中的 key
CACHE_KEY = 'im_failed_messages'
# 失败消息保留时长（7 天），超时后自动清除避免无限堆积
CACHE_TIMEOUT = 7 * 24 * 3600


class IMRetryService:
    """IM 失败消息重试服务"""

    @classmethod
    def save_failed_message(cls, user_id, title, content, msg_type='system', card_data=None):
        """保存一条发送失败的 IM 消息，等待后续重试

        :param user_id: 目标用户 ID
        :param title: 消息标题
        :param content: 消息内容
        :param msg_type: 消息类型（默认 system）
        :param card_data: 卡片消息数据（可选）
        """
        messages = cache.get(CACHE_KEY, [])
        messages.append({
            'id': uuid.uuid4().hex,
            'user_id': str(user_id),
            'title': title,
            'content': content,
            'msg_type': msg_type,
            'card_data': card_data,
        })
        cache.set(CACHE_KEY, messages, CACHE_TIMEOUT)
        logger.warning(
            f'IM 消息保存至重试队列 user_id={user_id} title={title}'
        )

    @classmethod
    def retry_failed_messages(cls):
        """遍历所有失败的 IM 消息并重新投递

        成功投递的消息从队列中移除，失败的消息保留等待下次重试。
        :return: dict 统计信息 {total, success, failed}
        """
        # 延迟导入避免与 im_client 产生循环依赖
        from apps.im_client import IMClient

        messages = cache.get(CACHE_KEY, [])
        if not messages:
            logger.info('IM 重试队列为空，无需处理')
            return {'total': 0, 'success': 0, 'failed': 0}

        remaining = []
        success = 0
        failed = 0

        for msg in messages:
            result = IMClient.send_system_message(
                msg['user_id'],
                msg['title'],
                msg['content'],
                msg_type=msg['msg_type'],
                card_data=msg['card_data'],
            )
            # send_system_message 失败时返回 {'code': -1, ...}，成功时 code == 0
            if isinstance(result, dict) and result.get('code') == 0:
                success += 1
                logger.info(f'IM 重试成功 user_id={msg["user_id"]} title={msg["title"]}')
            else:
                failed += 1
                remaining.append(msg)

        # 回写剩余的失败消息；全部成功则清除 key
        if remaining:
            cache.set(CACHE_KEY, remaining, CACHE_TIMEOUT)
        else:
            cache.delete(CACHE_KEY)

        logger.info(
            f'IM 重试完成 总数={len(messages)} 成功={success} 失败={failed}'
        )
        return {
            'total': len(messages),
            'success': success,
            'failed': failed,
        }

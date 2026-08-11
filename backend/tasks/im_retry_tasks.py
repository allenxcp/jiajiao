"""IM 失败消息重试定时任务"""
from celery import shared_task
import logging

logger = logging.getLogger(__name__)


@shared_task
def retry_im_failed_messages():
    """定时重试 IM 发送失败的消息（每5分钟由 Celery beat 触发）"""
    from apps.im_retry import IMRetryService
    try:
        result = IMRetryService.retry_failed_messages()
        logger.info(f'IM 重试任务执行完成: {result}')
        return result
    except Exception as e:
        logger.error(f'IM 重试任务执行异常: {e}')
        return {'total': 0, 'success': 0, 'failed': 0, 'error': str(e)}

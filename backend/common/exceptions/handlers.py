"""Exception handler."""
import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        errors = None
        if isinstance(response.data, dict):
            errors = {k: v if isinstance(v, list) else [v] for k, v in response.data.items()}
        return Response({
            'code': response.status_code,
            'message': '请求参数错误' if response.status_code == 400 else str(exc),
            'errors': errors,
        }, status=response.status_code)

    logger.error(f'Unhandled exception: {exc}', exc_info=True)
    return Response({
        'code': 500,
        'message': '服务器内部错误',
    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

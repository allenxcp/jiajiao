"""Unified API response format."""
from rest_framework.response import Response


def api_response(data=None, message='success', code=200, status=200, **kwargs):
    """Standard success response."""
    resp = {'code': code, 'message': message}
    if data is not None:
        resp['data'] = data
    resp.update(kwargs)
    return Response(resp, status=status)


def api_error(message='error', code=400, errors=None, status=400):
    """Standard error response."""
    resp = {'code': code, 'message': message}
    if errors:
        resp['errors'] = errors
    return Response(resp, status=status)


def paginated_response(queryset, serializer_class, request, **extra_context):
    """Paginated response helper."""
    from rest_framework.pagination import PageNumberPagination
    paginator = PageNumberPagination()
    page = paginator.paginate_queryset(queryset, request)
    if page is not None:
        data = serializer_class(page, many=True, context={'request': request, **extra_context}).data
        return paginator.get_paginated_response(data)
    data = serializer_class(queryset, many=True, context={'request': request, **extra_context}).data
    return api_response(data={'results': data, 'total': len(data)})

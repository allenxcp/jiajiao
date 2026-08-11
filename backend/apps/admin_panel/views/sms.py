from datetime import datetime, timedelta
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.views import APIView
from common.utils.response import api_response
from common.utils.permissions import IsAdmin
from ..models import SmsLog


class SmsStatsView(APIView):
    """短信发送统计"""
    permission_classes = [IsAdmin]

    def get(self, request):
        days = int(request.query_params.get('days', 7))
        start_date = timezone.now() - timedelta(days=days)

        total = SmsLog.objects.filter(created_at__gte=start_date).count()
        success = SmsLog.objects.filter(created_at__gte=start_date, status='success').count()
        failed = SmsLog.objects.filter(created_at__gte=start_date, status='failed').count()

        # 按日期统计
        daily_stats = []
        for i in range(days):
            date = (timezone.now() - timedelta(days=days - 1 - i)).date()
            day_start = datetime.combine(date, datetime.min.time())
            day_end = datetime.combine(date, datetime.max.time())
            day_total = SmsLog.objects.filter(
                created_at__gte=day_start,
                created_at__lte=day_end
            ).count()
            day_success = SmsLog.objects.filter(
                created_at__gte=day_start,
                created_at__lte=day_end,
                status='success'
            ).count()
            daily_stats.append({
                'date': date.strftime('%Y-%m-%d'),
                'total': day_total,
                'success': day_success,
                'failed': day_total - day_success,
            })

        return api_response({
            'total': total,
            'success': success,
            'failed': failed,
            'daily_stats': daily_stats,
        })


class SmsLogListView(APIView):
    """短信发送记录列表"""
    permission_classes = [IsAdmin]

    def get(self, request):
        phone = request.query_params.get('phone', '')
        status = request.query_params.get('status', '')
        days = int(request.query_params.get('days', 7))
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))

        start_date = timezone.now() - timedelta(days=days)
        queryset = SmsLog.objects.filter(created_at__gte=start_date)

        if phone:
            queryset = queryset.filter(phone__contains=phone)
        if status:
            queryset = queryset.filter(status=status)

        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        logs = queryset.order_by('-created_at')[start:end]

        return api_response({
            'total': total,
            'page': page,
            'page_size': page_size,
            'results': [
                {
                    'id': str(log.id),
                    'phone': log.phone,
                    'code': log.code,
                    'status': log.status,
                    'error_msg': log.error_msg,
                    'ip': log.ip,
                    'expire_at': log.expire_at.strftime('%Y-%m-%d %H:%M:%S') if log.expire_at else '',
                    'verified_at': log.verified_at.strftime('%Y-%m-%d %H:%M:%S') if log.verified_at else '',
                    'created_at': log.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                }
                for log in logs
            ],
        })

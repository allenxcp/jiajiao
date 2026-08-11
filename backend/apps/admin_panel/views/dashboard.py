from rest_framework.views import APIView
from django.utils import timezone
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate, TruncMonth
from datetime import timedelta
from common.utils.response import api_response
from common.utils.permissions import IsAdmin
from apps.users.models import User, TeacherProfile
from apps.appointment.models import Appointment
from apps.order.models import Order
from apps.demand.models import TutorDemand
from apps.admin_panel.models import AccessLog


class DashboardView(APIView):
    """仪表盘统计"""
    permission_classes = [IsAdmin]

    def get(self, request):
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)

        total_users = User.objects.count()
        new_users = User.objects.filter(created_at__date__gte=week_ago).count()
        teacher_pending = TeacherProfile.objects.filter(audit_status='pending').count()
        teacher_approved = TeacherProfile.objects.filter(audit_status='approved').count()

        orders = Order.objects.filter(status__in=['payed', 'completed'])
        total_revenue = orders.aggregate(total=Sum('amount'))['total'] or 0
        total_commission = orders.aggregate(total=Sum('commission'))['total'] or 0

        completed = Appointment.objects.filter(status='completed')
        total_courses = completed.count()
        total_demands = TutorDemand.objects.count()
        matched = TutorDemand.objects.filter(status='寻找中').count()

        return api_response({
            'user_stats': {
                'total': total_users, 'new_this_week': new_users,
                'teacher_pending': teacher_pending, 'teacher_approved': teacher_approved
            },
            'order_stats': {
                'total_revenue': round(float(total_revenue), 2),
                'total_commission': round(float(total_commission), 2),
                'total_orders': orders.count()
            },
            'course_stats': {'total': total_courses},
            'demand_stats': {'total': total_demands, 'matched': matched},
        })


class GrowthDataView(APIView):
    """用户增长趋势数据"""
    permission_classes = [IsAdmin]

    def get(self, request):
        period = request.GET.get('period', 'day')
        days = int(request.GET.get('days', 30))
        role = request.GET.get('role', '')
        start_date = timezone.now().date() - timedelta(days=days)

        qs = User.objects.filter(created_at__date__gte=start_date)
        if role == 'teacher':
            qs = qs.filter(role='teacher')
        elif role == 'student':
            qs = qs.filter(role__in=('student', 'parent'))

        if period == 'month':
            qs = qs.annotate(d=TruncMonth('created_at')).values('d').annotate(c=Count('id'))
        else:
            qs = qs.annotate(d=TruncDate('created_at')).values('d').annotate(c=Count('id'))

        data = [{'date': str(item['d'])[:10], 'count': item['c']} for item in qs.order_by('d')]
        return api_response({'period': period, 'data': data})


class OrderGrowthView(APIView):
    """订单数量趋势数据"""
    permission_classes = [IsAdmin]

    def get(self, request):
        period = request.GET.get('period', 'day')
        days = int(request.GET.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)

        qs = Order.objects.filter(created_at__date__gte=start_date)
        if period == 'month':
            qs = qs.annotate(d=TruncMonth('created_at')).values('d').annotate(c=Count('id'))
        else:
            qs = qs.annotate(d=TruncDate('created_at')).values('d').annotate(c=Count('id'))

        data = [{'date': str(item['d'])[:10], 'count': item['c']} for item in qs.order_by('d')]
        return api_response({'period': period, 'data': data})


class RevenueDataView(APIView):
    """订单营收趋势数据"""
    permission_classes = [IsAdmin]

    def get(self, request):
        period = request.GET.get('period', 'day')
        days = int(request.GET.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)

        qs = Order.objects.filter(
            status__in=['payed', 'completed'],
            created_at__date__gte=start_date
        )
        if period == 'month':
            qs = qs.annotate(d=TruncMonth('created_at')).values('d').annotate(
                amount_sum=Sum('amount'), commission_sum=Sum('commission')
            )
        else:
            qs = qs.annotate(d=TruncDate('created_at')).values('d').annotate(
                amount_sum=Sum('amount'), commission_sum=Sum('commission')
            )

        data = [{
            'date': str(item['d'])[:10],
            'amount': round(float(item['amount_sum'] or 0), 2),
            'commission': round(float(item['commission_sum'] or 0), 2)
        } for item in qs.order_by('d')]
        return api_response({'period': period, 'data': data})


class TopTeachersView(APIView):
    """活跃教师排行"""
    permission_classes = [IsAdmin]

    def get(self, request):
        days = int(request.GET.get('days', 30))
        limit = int(request.GET.get('limit', 10))
        start_date = timezone.now() - timedelta(days=days)

        top = Appointment.objects.filter(
            status__in=['confirmed', 'completed'], start_time__gte=start_date
        ).values('teacher_id').annotate(
            count=Count('id')
        ).order_by('-count')[:limit]

        teacher_ids = [t['teacher_id'] for t in top]
        teachers = TeacherProfile.objects.filter(id__in=teacher_ids).select_related('user')

        count_map = {t['teacher_id']: t['count'] for t in top}
        data = [{
            'id': str(t.id),
            'real_name': t.user.username,
            'avatar': t.user.avatar if t.user else '',
            'course_count': count_map.get(t.id, 0),
            'avg_rating': float(t.avg_rating or 0)
        } for t in sorted(teachers, key=lambda x: count_map.get(x.id, 0), reverse=True)]

        return api_response({'data': data})


class SubjectStatsView(APIView):
    """热门科目统计"""
    permission_classes = [IsAdmin]

    def get(self, request):
        demands = TutorDemand.objects.values_list('subject', flat=True)
        demand_map = {}
        for s in demands:
            if s:
                demand_map[s] = demand_map.get(s, 0) + 1

        teachers = TeacherProfile.objects.values_list('subjects', flat=True)
        supply_map = {}
        for subs in teachers:
            if subs:
                for s in subs:
                    supply_map[s] = supply_map.get(s, 0) + 1

        demand_data = [{'subject': k, 'count': v} for k, v in
                       sorted(demand_map.items(), key=lambda x: -x[1])[:10]]
        supply_data = [{'subject': k, 'count': v} for k, v in
                       sorted(supply_map.items(), key=lambda x: -x[1])[:10]]

        return api_response({'demand': demand_data, 'supply': supply_data})


class AccessLogGrowthView(APIView):
    """网站访问量趋势"""
    permission_classes = [IsAdmin]

    def get(self, request):
        period = request.GET.get('period', 'day')
        days = int(request.GET.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)

        qs = AccessLog.objects.filter(created_at__date__gte=start_date)
        if period == 'month':
            qs = qs.annotate(d=TruncMonth('created_at')).values('d').annotate(c=Count('id'))
        else:
            qs = qs.annotate(d=TruncDate('created_at')).values('d').annotate(c=Count('id'))

        data = [{'date': str(item['d'])[:10], 'count': item['c']} for item in qs.order_by('d')]
        return api_response({'period': period, 'data': data})

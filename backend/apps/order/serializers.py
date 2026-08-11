from rest_framework import serializers
from .models import Order, Settlement
from common.utils.helpers import get_teacher_display_name


class OrderSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source='teacher.user.username', read_only=True)
    teacher_display_name = serializers.SerializerMethodField()
    teacher_id = serializers.UUIDField(source='teacher.id', read_only=True)
    course_name = serializers.SerializerMethodField()
    appointment_time = serializers.DateTimeField(source='appointment.start_time', read_only=True)

    def get_teacher_display_name(self, obj):
        return get_teacher_display_name(obj.teacher)

    def get_course_name(self, obj):
        if obj.appointment:
            return getattr(obj.appointment, 'course_name', '') or ''
        return ''

    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ['id', 'commission', 'teacher_income', 'transaction_id', 'created_at']


class SettlementSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source='teacher.user.username', read_only=True)
    teacher_display_name = serializers.SerializerMethodField()

    def get_teacher_display_name(self, obj):
        return get_teacher_display_name(obj.teacher)

    class Meta:
        model = Settlement
        fields = '__all__'
        read_only_fields = ['id', 'created_at']

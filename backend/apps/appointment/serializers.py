from rest_framework import serializers
from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source='teacher.user.username', read_only=True)
    teacher_display_name = serializers.SerializerMethodField()
    student_name = serializers.CharField(source='student.username', read_only=True)
    subject = serializers.SerializerMethodField()
    created_at_fmt = serializers.SerializerMethodField()
    start_time = serializers.DateTimeField(required=False, allow_null=True)
    end_time = serializers.DateTimeField(required=False, allow_null=True)

    def get_teacher_display_name(self, obj):
        from common.utils.helpers import get_teacher_display_name
        return get_teacher_display_name(obj.teacher)

    def get_subject(self, obj):
        subjects = obj.teacher.subjects
        if isinstance(subjects, list) and subjects:
            return '、'.join(subjects)
        return '-'

    def get_created_at_fmt(self, obj):
        return obj.created_at.strftime('%m月%d日%H时%M分%S秒')

    class Meta:
        model = Appointment
        fields = '__all__'
        read_only_fields = [
            'id', 'status', 'meeting_id', 'meeting_password', 'meeting_url',
            'actual_duration', 'created_at', 'updated_at',
            'teacher', 'student', 'parent', 'child',
        ]

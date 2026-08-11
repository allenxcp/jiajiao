from rest_framework import serializers
from .models import TutorDemand, DemandResponse


class DemandResponseSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source='teacher.user.username', read_only=True)
    teacher_display_name = serializers.SerializerMethodField()

    def get_teacher_display_name(self, obj):
        from common.utils.helpers import get_teacher_display_name
        return get_teacher_display_name(obj.teacher)

    class Meta:
        model = DemandResponse
        fields = '__all__'
        read_only_fields = ['id', 'created_at']


class DemandSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    user_uuid = serializers.UUIDField(source='user.id', read_only=True)
    grade = serializers.CharField(source='grade_level', read_only=True)
    subjects = serializers.SerializerMethodField()
    reply_count = serializers.SerializerMethodField()
    budget = serializers.SerializerMethodField()
    responses = serializers.SerializerMethodField()

    def get_subjects(self, obj):
        return [obj.subject] if obj.subject else []

    def get_reply_count(self, obj):
        # 优先读取预聚合的 reply_count 字段，避免 N+1 查询
        return getattr(obj, 'reply_count', None) or obj.responses.count()

    def get_budget(self, obj):
        if obj.budget_min or obj.budget_max:
            lo = obj.budget_min or 0
            hi = obj.budget_max or '不限'
            return f'{lo}-{hi}'
        return ''

    def get_responses(self, obj):
        """只返回公开的响应"""
        public_responses = obj.responses.filter(is_public=True).order_by('-created_at')
        return DemandResponseSerializer(public_responses, many=True).data

    class Meta:
        model = TutorDemand
        fields = ['id', 'user', 'user_uuid', 'title', 'subject', 'subjects', 'grade_level', 'grade',
                  'description', 'budget', 'budget_min', 'budget_max', 'work_type', 'gender', 'preferred_time',
                  'images', 'is_urgent', 'status', 'audit_status', 'reply_count', 'view_count',
                  'created_at', 'updated_at', 'username', 'responses']
        read_only_fields = ['id', 'user', 'user_uuid', 'created_at', 'updated_at', 'username', 'subjects', 'grade', 'reply_count', 'view_count', 'budget', 'responses']

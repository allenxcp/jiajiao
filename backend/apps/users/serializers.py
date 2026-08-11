from rest_framework import serializers
from .models import User, Child, TeacherProfile, TeacherSchedule, StudentProfile
from common.utils.privacy import mask_phone, mask_email
from common.utils.helpers import get_teacher_display_name

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'phone', 'email', 'role', 'avatar', 'status', 'created_at']
        read_only_fields = ['id', 'role', 'status', 'created_at']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if data.get('phone'):
            data['phone'] = mask_phone(data['phone'])
        if data.get('email'):
            data['email'] = mask_email(data['email'])
        return data


class ChildSerializer(serializers.ModelSerializer):
    class Meta:
        model = Child
        fields = ['id', 'parent', 'name', 'age', 'grade', 'school', 'avatar', 'created_at']
        read_only_fields = ['id', 'parent', 'created_at']


class TeacherProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    avatar = serializers.CharField(source='user.avatar', read_only=True)

    class Meta:
        model = TeacherProfile
        fields = '__all__'
        read_only_fields = ['id', 'user', 'avg_rating', 'review_count', 'audit_status', 'audit_remark', 'created_at']


class TeacherPublicSerializer(serializers.ModelSerializer):
    """公开的教师信息序列化器"""
    username = serializers.CharField(source='user.username', read_only=True)
    avatar = serializers.SerializerMethodField()
    display_name = serializers.SerializerMethodField()

    def get_avatar(self, obj):
        # 列表接口不返回 base64 大图，避免响应体过大
        value = obj.user.avatar if obj.user else ''
        if value and isinstance(value, str) and value.startswith('data:'):
            return ''
        return value

    def get_display_name(self, obj):
        if obj.use_teacher_title and obj.user.username:
            return obj.user.username[0] + '老师'
        return obj.user.username

    class Meta:
        model = TeacherProfile
        fields = ['id', 'username', 'avatar', 'display_name', 'education', 'graduate_school',
                  'major', 'graduation_year', 'teaching_experience', 'subjects', 'grade_levels',
                  'price_min', 'price_max', 'introduction', 'avg_rating', 'review_count',
                  'province', 'city', 'teach_type', 'teaching_years', 'use_teacher_title',
                  'gender', 'teaching_cases', 'exp_images', 'available_times']


class TeacherScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherSchedule
        fields = '__all__'
        read_only_fields = ['id']


class StudentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProfile
        fields = ['id', 'user', 'province', 'city', 'grade', 'subjects', 'preferred_time', 'created_at', 'updated_at']
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']

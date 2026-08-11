from rest_framework import serializers
from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.username', read_only=True)

    class Meta:
        model = Review
        fields = '__all__'
        read_only_fields = ['id', 'status', 'reply', 'created_at']


class ReviewReplySerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ['reply']

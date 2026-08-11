from django.db import models
import uuid


class Review(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    STATUS_CHOICES = [('pending', '待审核'), ('approved', '已通过'), ('rejected', '已拒绝')]

    order = models.OneToOneField('order.Order', on_delete=models.CASCADE, related_name='review', verbose_name='订单')
    student = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='reviews', verbose_name='学生')
    parent = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='parent_reviews', verbose_name='家长')
    teacher = models.ForeignKey('users.TeacherProfile', on_delete=models.CASCADE, related_name='reviews', verbose_name='教师')
    rating = models.IntegerField('评分', choices=[(i, str(i)) for i in range(1, 6)])
    content = models.TextField('评价内容', blank=True, null=True)
    tags = models.JSONField('评价标签', default=list, blank=True, null=True)
    is_anonymous = models.BooleanField('是否匿名', default=False)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default='pending')
    reply = models.TextField('教师回复', blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'reviews'
        verbose_name = '评价'
        verbose_name_plural = verbose_name

from django.contrib.auth.models import AbstractUser
from django.db import models
import uuid


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField('用户名', max_length=150, blank=True, null=True, unique=True)

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

    ROLE_CHOICES = [
        ('student', '学生'),
        ('parent', '家长'),
        ('teacher', '教师'),
        ('admin', '管理员'),
    ]
    STATUS_CHOICES = [
        ('active', '正常'),
        ('inactive', '未激活'),
        ('frozen', '已冻结'),
    ]

    phone = models.CharField('手机号', max_length=20, unique=True, blank=True, null=True)
    email = models.EmailField('邮箱', unique=True, blank=True, null=True)
    role = models.CharField('用户角色', max_length=10, choices=ROLE_CHOICES, default='student')
    avatar = models.TextField('头像URL', blank=True, null=True)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default='active')

    created_at = models.DateTimeField('注册时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'users'
        verbose_name = '用户'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.username


class Child(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parent = models.ForeignKey(User, on_delete=models.CASCADE, related_name='children', verbose_name='家长')
    name = models.CharField('孩子姓名', max_length=50)
    age = models.IntegerField('年龄', blank=True, null=True)
    grade = models.CharField('年级', max_length=20, blank=True, null=True)
    school = models.CharField('学校', max_length=100, blank=True, null=True)
    avatar = models.TextField('头像URL', blank=True, null=True)

    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'children'
        verbose_name = '孩子信息'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.name}({self.grade})'


class TeacherProfile(models.Model):
    GENDER_CHOICES = [('male', '男'), ('female', '女'), ('other', '其他')]
    AUDIT_STATUS = [('pending', '待审核'), ('approved', '已通过'), ('rejected', '已拒绝')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile', verbose_name='用户')
    gender = models.CharField('性别', max_length=10, choices=GENDER_CHOICES, default='other')
    birth_year = models.CharField('出生年份', max_length=4, blank=True, null=True)
    province = models.CharField('省份', max_length=50, blank=True, null=True)
    city = models.CharField('城市', max_length=50, blank=True, null=True)
    age = models.IntegerField('年龄', blank=True, null=True)
    education = models.CharField('学历', max_length=50, blank=True, null=True)
    major = models.CharField('专业', max_length=100, blank=True, null=True)
    graduate_school = models.CharField('毕业院校', max_length=100, blank=True, null=True)
    graduation_year = models.CharField('毕业年份', max_length=4, blank=True, null=True)
    teaching_experience = models.TextField('教学经验', blank=True, null=True)
    teaching_years = models.CharField('教龄', max_length=10, blank=True, null=True)
    teach_type = models.CharField('授课方式', max_length=20, blank=True, null=True)
    subjects = models.JSONField('擅长科目', default=list)
    grade_levels = models.JSONField('适合年级', default=list)
    available_times = models.JSONField('可排课时间段', default=list)
    price_min = models.DecimalField('最低价格', max_digits=10, decimal_places=2, default=0)
    price_max = models.DecimalField('最高价格', max_digits=10, decimal_places=2, default=0)
    price_description = models.TextField('价格说明', blank=True, null=True)
    certification_images = models.JSONField('资质证书图片', default=list)
    edu_images = models.JSONField('学历证书图片', default=list)
    exp_images = models.JSONField('教学成果图片', default=list)
    id_type = models.CharField('证件类型', max_length=20, blank=True, null=True)
    id_number = models.CharField('证件号码', max_length=50, blank=True, null=True)
    id_card_front = models.TextField('身份证正面', blank=True, null=True)
    id_card_back = models.TextField('身份证背面', blank=True, null=True)
    audit_status = models.CharField('审核状态', max_length=10, choices=AUDIT_STATUS, default='pending')
    audit_remark = models.TextField('审核备注', blank=True, null=True)
    introduction = models.TextField('个人简介', blank=True, null=True)
    teaching_cases = models.TextField('教学案例', blank=True, null=True)
    use_teacher_title = models.BooleanField('显示为X老师', default=False)
    avg_rating = models.DecimalField('平均评分', max_digits=2, decimal_places=1, default=0.0)
    review_count = models.IntegerField('评价数量', default=0)

    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'teacher_profiles'
        verbose_name = '教师信息'
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=['audit_status']),
        ]

    def __str__(self):
        return self.user.username or ''


class Favorite(models.Model):
    """用户收藏的教师"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites', verbose_name='用户')
    teacher = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name='favorited_by', verbose_name='教师')
    created_at = models.DateTimeField('收藏时间', auto_now_add=True)

    class Meta:
        db_table = 'favorites'
        unique_together = ('user', 'teacher')
        ordering = ['-created_at']


class Shortlist(models.Model):
    """用户备选的教师"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='shortlists', verbose_name='用户')
    teacher = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name='shortlisted_by', verbose_name='教师')
    created_at = models.DateTimeField('添加时间', auto_now_add=True)

    class Meta:
        db_table = 'shortlists'
        unique_together = ('user', 'teacher')
        ordering = ['-created_at']


class TeacherSchedule(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    teacher = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name='schedules', verbose_name='教师')
    week_day = models.IntegerField('星期', choices=[(i, f'星期{i}') for i in range(1, 8)])
    start_time = models.TimeField('开始时间')
    end_time = models.TimeField('结束时间')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'teacher_schedules'
        verbose_name = '教师时间表'
        verbose_name_plural = verbose_name
        indexes = [models.Index(fields=['teacher', 'week_day'])]

    def __str__(self):
        return f'{self.teacher.user.username or ""} 周{self.week_day} {self.start_time}-{self.end_time}'


class StudentProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile', verbose_name='用户')
    province = models.CharField('省份', max_length=50, blank=True, null=True)
    city = models.CharField('城市', max_length=50, blank=True, null=True)
    grade = models.CharField('年级', max_length=20, blank=True, null=True)
    subjects = models.JSONField('感兴趣的科目', default=list, blank=True, null=True)
    preferred_time = models.JSONField('偏好时间', default=list, blank=True, null=True)

    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'student_profiles'
        verbose_name = '学生资料'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.user.username}({self.grade})'

"""公共工具函数 — 消除跨模块重复代码"""
import json


# 年级映射（users/views.py 和 demand/views.py 共用）
GRADE_MAPPING = {
    '小学': ['一年级', '二年级', '三年级', '四年级', '五年级', '六年级'],
    '初中': ['初一', '初二', '初三'],
    '高中': ['高一', '高二', '高三'],
}

# 科目中英文映射（StudentProfile/TeacherProfile/DemandCreate 共用）
SUBJECT_CN_TO_EN = {
    '数学': 'math', '语文': 'chinese', '英语': 'english',
    '物理': 'physics', '化学': 'chemistry', '生物': 'biology',
    '历史': 'history', '地理': 'geography', '政治': 'politics',
}
SUBJECT_EN_TO_CN = {v: k for k, v in SUBJECT_CN_TO_EN.items()}


def safe_json_parse(value, default=None):
    """安全解析JSON字符串，失败返回默认值"""
    if default is None:
        default = []
    if value is None:
        return default
    if isinstance(value, (list, dict)):
        return value
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, ValueError):
            return default
    return default


def get_teacher_display_name(teacher_profile):
    """获取教师显示名称 — 替代4个serializer中的重复方法"""
    if teacher_profile.use_teacher_title and teacher_profile.user.username:
        return teacher_profile.user.username[0] + '老师'
    return teacher_profile.user.username or ''

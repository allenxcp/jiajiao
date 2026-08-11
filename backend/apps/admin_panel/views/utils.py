from ..models import AdminLog


def log_action(admin_user, action, target_type, target_id, detail='', request=None):
    """记录管理员操作日志"""
    ip = request.META.get('REMOTE_ADDR', '') if request else ''
    AdminLog.objects.create(
        admin=admin_user, action=action, target_type=target_type,
        target_id=str(target_id), detail=detail, ip=ip
    )


def mask_phone(phone: str) -> str:
    """手机号脱敏：13812345678 -> 138****5678"""
    if not phone or len(phone) < 7:
        return phone
    return phone[:3] + '****' + phone[-4:]


def mask_id_number(id_number: str) -> str:
    """身份证号脱敏：保留前3位和后4位"""
    if not id_number or len(id_number) < 8:
        return id_number
    return id_number[:3] + '*' * (len(id_number) - 7) + id_number[-4:]

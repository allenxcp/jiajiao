from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser
from common.utils.response import api_response
from common.utils.permissions import IsAdmin
from ..models import get_config, set_config
from .utils import log_action
import os
import uuid

PAGE_CONTENT_KEYS = {
    'guide': '使用指南',
    'faq': '常见问题',
    'contact': '联系客服',
    'feedback': '意见反馈',
    'about': '平台介绍',
    'teacher_join': '教师入驻',
    'partner': '合作伙伴',
    'careers': '加入我们',
}

SMS_CONFIG_KEYS = {
    'sms_access_key_id': '阿里云 AccessKey ID',
    'sms_access_key_secret': '阿里云 AccessKey Secret',
    'sms_sign_name': '短信签名',
    'sms_template_code': '短信模板 Code',
    'sms_endpoint': '短信服务 Endpoint',
}


class AdminConfigView(APIView):
    """系统配置"""
    permission_classes = [IsAdmin]

    def get(self, request):
        config = {
            'commission_rate': int(get_config('commission_rate', '20')),
            'min_price': int(get_config('min_price', '50')),
            'site_name': get_config('site_name', '家教撮合平台'),
            'contact_phone': get_config('contact_phone', ''),
            'contact_email': get_config('contact_email', ''),
        }
        for key, label in PAGE_CONTENT_KEYS.items():
            config[f'page_{key}_title'] = get_config(f'page_{key}_title', '')
            config[f'page_{key}_content'] = get_config(f'page_{key}_content', '')
        for key, label in SMS_CONFIG_KEYS.items():
            config[key] = get_config(key, '')
        return api_response(config)

    def put(self, request):
        data = request.data
        updates = []
        biz_keys = ['commission_rate', 'min_price', 'site_name', 'contact_phone', 'contact_email']
        for key in biz_keys:
            if key in data:
                set_config(key, data[key])
                updates.append(f'{key}={data[key]}')

        for key in PAGE_CONTENT_KEYS:
            title_key = f'page_{key}_title'
            content_key = f'page_{key}_content'
            if title_key in data:
                set_config(title_key, data[title_key], PAGE_CONTENT_KEYS[key] + '标题')
                updates.append(f'{title_key}={data[title_key]}')
            if content_key in data:
                set_config(content_key, data[content_key], PAGE_CONTENT_KEYS[key] + '内容')
                updates.append(f'{content_key}=updated')

        for key, label in SMS_CONFIG_KEYS.items():
            if key in data:
                set_config(key, data[key], label)
                updates.append(f'{key}=updated')

        log_action(request.user, 'update_config', 'config', '0',
                   ', '.join(updates), request)

        return api_response({'message': '配置已保存'})


class AdminImageUploadView(APIView):
    """图片上传"""
    permission_classes = [IsAdmin]
    parser_classes = [MultiPartParser]

    def post(self, request):
        image = request.data.get('image')
        if not image:
            return api_response({'error': '请选择图片'}, code=400)

        allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
        ext = os.path.splitext(image.name)[1].lower()
        if ext not in allowed_extensions:
            return api_response({'error': '不支持的图片格式'}, code=400)

        filename = f'{uuid.uuid4().hex}{ext}'
        upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), 'media', 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, filename)

        with open(file_path, 'wb') as f:
            f.write(image.read())

        url = f'/media/uploads/{filename}'
        return api_response({'url': url})

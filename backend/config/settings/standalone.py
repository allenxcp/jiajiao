"""Standalone Production Settings

适用于单台轻量服务器（阿里云 ECS/裸金属）的 Docker 部署。
特点：
- 使用 SQLite 代替 MySQL，降低资源占用
- 使用容器内 Redis 作为缓存 / Celery Broker / Channel Layer
- 数据与文件通过 Docker Volume 持久化
- Nginx 处理 HTTPS，Django 不强制 SSL 重定向
"""
from .base import *

DEBUG = False

# 通过 Nginx 反向代理，Django 识别真实请求协议
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True

# 单服务器使用 SQLite，数据库文件挂载到 /data
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': Path('/data/db.sqlite3'),
    }
}

# 不强制 Django 层 SSL 重定向，由 Nginx 统一处理
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000

# 日志目录确保可写
LOGGING['handlers']['file']['filename'] = '/data/logs/jiajiao.log'

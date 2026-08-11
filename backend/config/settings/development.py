"""Development Settings"""
from .base import *

DEBUG = True
ALLOWED_HOSTS = ['*']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

CORS_ALLOW_ALL_ORIGINS = True

# 开发环境：Celery 任务同步执行，无需启动 Redis/Celery Worker
CELERY_TASK_ALWAYS_EAGER = True

# 开发环境：使用内存 channel layer，无需 Redis
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels.layers.InMemoryChannelLayer',
    },
}

LOGGING['root']['handlers'] = ['console']
LOGGING['root']['level'] = 'DEBUG'
# 关闭daphne/channels的DEBUG日志（WS收发帧等噪音）
LOGGING['loggers']['daphne'] = {'handlers': ['console'], 'level': 'WARNING', 'propagate': False}
LOGGING['loggers']['daphne.ws_protocol'] = {'handlers': ['console'], 'level': 'WARNING', 'propagate': False}
LOGGING['loggers']['daphne.http_protocol'] = {'handlers': ['console'], 'level': 'WARNING', 'propagate': False}
LOGGING['loggers']['daphne.server'] = {'handlers': ['console'], 'level': 'WARNING', 'propagate': False}
LOGGING['loggers']['daphne.cli'] = {'handlers': ['console'], 'level': 'INFO', 'propagate': False}
LOGGING['loggers']['channels'] = {'handlers': ['console'], 'level': 'WARNING', 'propagate': False}

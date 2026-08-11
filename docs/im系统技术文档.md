# IM 系统完整技术文档

> 版本：v1.0
> 日期：2026-07-04
> 项目：jiajiao-im 即时通讯系统

---

## 目录

1. [系统概述](#一系统概述)
2. [数据库 ER 文档](#二数据库-er-文档)
3. [REST API 接口文档](#三rest-api-接口文档)
4. [WebSocket 协议文档](#四websocket-协议文档)
5. [部署文档](#五部署文档)
6. [配置文档](#六配置文档)

---

## 一、系统概述

IM 系统是独立部署的即时通讯微服务，通过 REST API 与业务系统交互。

```
业务系统 (port 8000)  ←─ REST API ─→  IM 系统 (port 8001)
                        ←─ WebSocket ─→
```

- 基础端口：8001（HTTP + WebSocket）
- WebSocket：`ws://host:8001/ws/chat/?token=<JWT>`
- 认证：JWT（业务系统签发，IM 验证）+ ServiceKey（服务间）

---

## 二、数据库 ER 文档

### 2.1 ER 关系图

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  ChatRoom   │1───*│ ChatMember  │     │  UserCache  │
│─────────────│     │─────────────│     │─────────────│
│ id (PK)     │     │ id (PK)     │     │ user_id (PK)│
│ type        │     │ room_id(FK) │     │ username    │
│ name        │     │ user_id     │←──→ │ role        │
│ related_type│     │ role        │     │ is_online   │
│ related_id  │     │ unread_count│     │ avatar      │
│ is_active   │     │ is_muted    │     └─────────────┘
│ assigned_   │     │ is_pinned   │
│   admin_id  │     └─────────────┘
└──────┬──────┘
       │1
       │
       │*
┌──────┴──────┐     ┌─────────────┐     ┌─────────────┐
│  Message    │     │  Contact    │     │FriendRequest│
│─────────────│     │─────────────│     │─────────────│
│ id (PK)     │     │ id (PK)     │     │ id (PK)     │
│ room_id(FK) │     │ user_id     │     │ from_user_id│
│ sender_id   │     │ target_     │     │ to_user_id  │
│ sender_type │     │   user_id   │     │ message     │
│ msg_type    │     │ relation_   │     │ status      │
│ content     │     │   type      │     │ handled_at  │
│ reply_to(FK)│     │ remark      │     └─────────────┘
│ seq         │     │ allow_      │
│ client_     │     │   temporary │     ┌─────────────┐
│   msg_id    │     └─────────────┘     │ AIKnowledge │
│ is_deleted  │                         │   Base      │
└─────────────┘                         │─────────────│
                                        │ keywords    │
┌─────────────┐  ┌─────────────┐       │ question    │
│MessageReport│  │UserPunishmt │       │ answer      │
│─────────────│  │─────────────│       │ quick_      │
│ message_id  │  │ user_id     │       │   replies   │
│ reporter_id │  │ punishment_ │       │ category    │
│ reason      │  │   type      │       └─────────────┘
│ status      │  │ duration    │
│ handled_by  │  │ is_active   │       ┌─────────────┐
└─────────────┘  └─────────────┘       │ SystemConfig│
                                        │─────────────│
┌─────────────┐  ┌─────────────┐       │ config_key  │
│  AdminLog   │  │SensitiveWord│       │ config_value│
│─────────────│  │─────────────│       └─────────────┘
│ admin_id    │  │ word (uniq) │
│ action      │  │ category    │
│ target_id   │  │ is_active   │
│ detail      │  └─────────────┘
└─────────────┘
```

### 2.2 表清单

| 表名 | 模型 | 所属应用 | 说明 |
|------|------|---------|------|
| im_chat_rooms | ChatRoom | chat | 聊天会话 |
| im_chat_members | ChatMember | chat | 会话成员 |
| im_messages | Message | chat | 消息记录 |
| im_contacts | Contact | chat | 联系人关系 |
| im_friend_requests | FriendRequest | chat | 好友请求 |
| im_user_cache | UserCache | accounts | 用户信息缓存 |
| im_ai_knowledge_base | AIKnowledgeBase | ai | AI知识库 |
| im_message_reports | MessageReport | admin_panel | 消息举报 |
| im_user_punishments | UserPunishment | admin_panel | 用户处罚 |
| im_system_configs | SystemConfig | admin_panel | 系统配置 |
| im_admin_logs | AdminLog | admin_panel | 管理操作日志 |
| im_sensitive_words | SensitiveWord | admin_panel | 敏感词 |

### 2.3 核心表字段详情

#### im_chat_rooms

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| type | VARCHAR(10) | NOT NULL | private/group/system/ai |
| name | VARCHAR(100) | NULL | 群组名称 |
| related_type | VARCHAR(20) | NULL | 关联业务类型 |
| related_id | VARCHAR(64) | NULL | 关联业务ID |
| is_active | BOOLEAN | DEFAULT TRUE | 是否活跃 |
| assigned_admin_id | VARCHAR(64) | NULL | 转接管理员ID |
| last_message_at | DATETIME | auto | 最后消息时间 |
| created_at | DATETIME | auto | 创建时间 |

#### im_messages

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| room_id | UUID | FK→ChatRoom | 会话外键 |
| sender_id | VARCHAR(64) | NULL | 发送者ID（AI为NULL） |
| sender_type | VARCHAR(10) | DEFAULT 'user' | user/ai/system |
| msg_type | VARCHAR(15) | DEFAULT 'text' | text/image/video/file/audio/card/system/quick_reply/transfer |
| content | TEXT | NOT NULL | 消息内容 |
| reply_to | UUID | FK→Message, NULL | 回复引用 |
| seq | INTEGER | DEFAULT 0 | 消息序号 |
| client_msg_id | VARCHAR(64) | INDEX, NULL | 客户端消息ID（去重） |
| is_deleted | BOOLEAN | DEFAULT FALSE | 是否撤回 |
| created_at | DATETIME | auto | 创建时间 |

#### im_contacts

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| user_id | VARCHAR(64) | NOT NULL | 用户ID |
| target_user_id | VARCHAR(64) | NOT NULL | 对方用户ID |
| relation_type | VARCHAR(10) | DEFAULT 'stranger' | stranger/temporary/friend/blocked |
| remark | VARCHAR(50) | NULL | 备注名 |
| allow_temporary | BOOLEAN | DEFAULT TRUE | 允许临时会话 |
| UNIQUE | (user_id, target_user_id) | | 唯一约束 |

---

## 三、REST API 接口文档

### 3.1 统一响应格式

```json
// 成功
{"code": 0, "message": "success", "data": {...}}

// 错误
{"code": 4001, "message": "认证失败", "data": null}
```

| 错误码 | 含义 |
|--------|------|
| 0 | 成功 |
| 4001 | 认证失败 |
| 4003 | 权限不足 |
| 4004 | 资源不存在 |
| 4291 | 频率超限 |
| 5000 | 服务器内部错误 |
| 5031 | 认证服务不可用 |

### 3.2 认证方式

| 方式 | Header | 适用 |
|------|--------|------|
| JWT | `Authorization: Bearer <token>` | 用户端 API |
| ServiceKey | `X-IM-Service-Key: <key>` | 对外服务 API |

### 3.3 用户端 API（前缀 `/api/im/`）

#### 会话管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/rooms/` | 会话列表（支持 keyword 搜索） |
| POST | `/rooms/` | 创建会话（private/group/ai） |
| GET | `/rooms/<id>/` | 会话详情 |
| DELETE | `/rooms/<id>/` | 删除会话（移除自己的成员记录） |
| PUT | `/rooms/<id>/read/` | 标记已读 |
| PUT | `/rooms/<id>/mute/` | 设置免打扰 |
| PUT | `/rooms/<id>/pin/` | 设置置顶 |

**POST /rooms/ 请求示例：**
```json
// 创建私聊
{"type": "private", "target_user_id": "user-uuid"}

// 创建群组
{"type": "group", "name": "数学学习群", "member_ids": ["uid1", "uid2"]}

// 创建AI会话
{"type": "ai"}
```

#### 消息管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/rooms/<id>/messages/?page=1&page_size=20` | 历史消息（分页） |
| POST | `/rooms/<id>/messages/` | 发送消息 |
| DELETE | `/messages/<id>/` | 撤回消息 |
| POST | `/messages/<id>/forward/` | 转发消息 |
| POST | `/messages/<id>/report/` | 举报消息 |

**POST /rooms/<id>/messages/ 请求示例：**
```json
{
  "content": "你好老师",
  "msg_type": "text",
  "reply_to": "msg-uuid(可选)",
  "client_msg_id": "client-uuid(可选,去重)"
}
```

**消息列表响应：**
```json
{
  "code": 0,
  "data": {
    "results": [{
      "id": "msg-uuid",
      "sender_id": "user-uuid",
      "sender_name": "张三",
      "sender_avatar": "https://...",
      "sender_type": "user",
      "msg_type": "text",
      "content": "你好老师",
      "reply_to_id": null,
      "is_deleted": false,
      "seq": 1,
      "created_at": "2026-07-04T10:00:00Z"
    }],
    "total": 50,
    "page": 1,
    "page_size": 20,
    "has_next": true
  }
}
```

#### 联系人与好友

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/contacts/?type=friend&keyword=王` | 联系人列表 |
| GET | `/contacts/me/` | 获取自己的偏好设置 |
| PUT | `/contacts/me/` | 设置 allow_temporary |
| PUT | `/contacts/<target_user_id>/` | 设置备注名/置顶 |
| POST | `/contacts/<target_user_id>/block/` | 拉黑用户 |
| DELETE | `/contacts/<target_user_id>/block/` | 取消拉黑 |
| GET | `/friends/requests/?status=pending` | 好友请求列表 |
| POST | `/friends/requests/` | 发送好友请求 |
| PUT | `/friends/requests/<id>/` | 接受/拒绝好友请求 |
| DELETE | `/friends/<target_user_id>/` | 删除好友 |
| GET | `/users/search/?keyword=138` | 搜索用户 |

#### 文件与未读

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/upload/` | 上传文件（multipart/form-data） |
| GET | `/unread-count/` | 获取总未读数 |

**POST /upload/ 限制：**
| 类型 | 格式 | 最大 |
|------|------|------|
| image | jpg/png/gif/webp | 5MB |
| video | mp4/mov/avi | 50MB |
| file | pdf/doc/ppt/xls/zip/txt | 20MB |
| audio | amr/mp3/aac/m4a | 5MB |

### 3.4 对外服务 API（前缀 `/api/im/system/`，需 ServiceKey）

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/send-message/` | 发送系统消息 |
| POST | `/create-room/` | 创建业务群组 |
| POST | `/broadcast/` | 群发消息 |
| POST | `/add-members/` | 添加群组成员 |
| POST | `/user-status/` | 查询在线状态 |
| POST | `/notify/` | 批量发送通知 |

**POST /system/send-message/ 示例：**
```json
{
  "target_user_id": "user-uuid",
  "title": "审核通过",
  "content": "您的教师申请已通过！",
  "msg_type": "card",
  "card_data": {
    "card_type": "teacher_audit",
    "title": "审核通过",
    "url": "/profile/teacher"
  }
}
```

### 3.5 AI 知识库 API（前缀 `/api/im/ai/`）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/knowledge/` | 知识库列表 |
| POST | `/knowledge/` | 新增条目（admin） |
| POST | `/knowledge/import/` | 批量导入（admin） |
| GET | `/knowledge/<id>/` | 条目详情 |
| PUT | `/knowledge/<id>/` | 修改条目（admin） |
| DELETE | `/knowledge/<id>/` | 删除条目（admin） |
| GET | `/welcome/` | 获取AI欢迎语 |

### 3.6 管理后台 API（前缀 `/api/im/admin/`，需 admin 角色）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/dashboard/` | 仪表盘数据 |
| GET | `/users/` | 用户列表 |
| POST | `/users/<id>/mute/` | 禁言用户 |
| DELETE | `/users/<id>/unmute/` | 解除禁言 |
| POST | `/users/<id>/ban/` | 封禁用户 |
| DELETE | `/users/<id>/unban/` | 解封 |
| GET | `/rooms/` | 会话列表 |
| GET | `/rooms/<id>/` | 会话详情 |
| POST | `/rooms/<id>/close/` | 关闭会话 |
| DELETE | `/rooms/<id>/dissolve/` | 解散群组 |
| GET | `/messages/` | 消息搜索 |
| DELETE | `/messages/<id>/` | 删除消息 |
| GET | `/reports/` | 举报列表 |
| PUT | `/reports/<id>/` | 处理举报 |
| GET, POST | `/broadcast/` | 群发消息 |
| GET | `/files/` | 文件列表 |
| DELETE | `/files/<id>/` | 删除文件 |
| GET, PUT | `/config/` | 系统配置 |
| GET, POST | `/sensitive-words/` | 敏感词管理 |
| DELETE | `/sensitive-words/<id>/` | 删除敏感词 |
| GET | `/logs/` | 操作日志 |

### 3.7 健康检查

| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| GET | `/api/im/health/` | 无 | 健康检查 |

**响应：**
```json
{
  "status": "healthy",
  "checks": {
    "database": "ok",
    "redis": "ok",
    "main_system": "ok",
    "websocket_connections": 42
  },
  "version": "1.0.0",
  "uptime": "3d 2h 15m"
}
```

### 3.8 限流策略

| 限流项 | 速率 | 说明 |
|--------|------|------|
| 消息发送 | 10次/分钟 | 单用户 |
| 会话创建 | 5次/小时 | 单用户 |
| 服务API | 100次/分钟 | 按 ServiceKey |

---

## 四、WebSocket 协议文档

### 4.1 连接

```
ws://im-server:8001/ws/chat/?token=<JWT>
```

连接成功后服务端依次推送：
1. `{"type":"unread_count","data":{"total":5}}`
2. `{"type":"heartbeat_config","data":{"interval":30,"timeout":60}}`

关闭码：4001（认证失败）、5031（主系统不可用）

### 4.2 客户端 → 服务端

| type | 必填字段 | 说明 |
|------|----------|------|
| `ping` | - | 心跳 |
| `message` | room_id, content, msg_type | 发送消息 |
| `typing` | room_id, is_typing | 输入状态 |
| `read` | room_id | 标记已读 |
| `recall` | message_id | 撤回消息 |
| `quick_reply` | action, room_id | 快捷回复(action=transfer转人工) |
| `sync` | room_id, last_msg_id | 断线补发 |

**发送消息示例：**
```json
{
  "type": "message",
  "room_id": "room-uuid",
  "content": "你好老师",
  "msg_type": "text",
  "client_msg_id": "uuid-for-dedup",
  "reply_to": "msg-uuid-optional"
}
```

### 4.3 服务端 → 客户端

| type | data 字段 | 说明 |
|------|-----------|------|
| `pong` | timestamp | 心跳响应 |
| `message` | MessageData | 新消息 |
| `typing` | user_id, username, is_typing | 输入状态 |
| `recall` | message_id, room_id | 撤回通知 |
| `transfer` | room_id, from, to_admin_id, admin_name, message | 转接通知 |
| `unread_count` | total | 未读数更新 |
| `heartbeat_config` | interval, timeout | 心跳配置 |
| `error` | message, code | 错误提示 |

**MessageData 结构：**
```json
{
  "id": "msg-uuid",
  "room_id": "room-uuid",
  "sender_id": "user-uuid",
  "sender_name": "张三",
  "sender_avatar": "https://...",
  "sender_type": "user",
  "msg_type": "text",
  "content": "你好老师",
  "seq": 1,
  "created_at": "2026-07-04T10:00:00Z"
}
```

**AI 消息示例（含快捷回复）：**
```json
{
  "type": "message",
  "data": {
    "sender_name": "小迪助手",
    "sender_type": "ai",
    "msg_type": "quick_reply",
    "content": "您好！有什么可以帮您？",
    "quick_replies": [
      {"label": "我的课程", "action": "/appointments", "icon": "📚"},
      {"label": "转人工客服", "action": "transfer", "icon": "👤"}
    ]
  }
}
```

---

## 五、部署文档

### 5.1 系统架构与端口

| 服务 | 端口 | 说明 |
|------|------|------|
| 主系统后端 | 8000 | Django + DRF |
| 主系统前端 | 5173 | Vue3 |
| **IM 后端** | **8001** | **Django + Channels (ASGI)** |
| **IM 管理前端** | **5176** | **Vue3 + Element Plus** |
| Redis | 6379 | Channel Layer（DB 3） |

### 5.2 标准部署步骤

#### 步骤 1: 启动 Redis
```bash
redis-server
```

#### 步骤 2: 启动主系统后端（端口 8000）
```bash
cd e:\workspace\python-prj\jiajiao\backend
pip install -r requirements.txt        # 首次
python manage.py migrate               # 首次
python manage.py runserver 0.0.0.0:8000
```

#### 步骤 3: 部署 IM 后端（端口 8001）
```bash
cd e:\workspace\python-prj\jiajiao\jiajiao-im
pip install -r requirements.txt        # 首次
pip install daphne PyJWT               # 确保 ASGI 和 JWT 解码
python manage.py makemigrations
python manage.py migrate               # 首次
python manage.py init_knowledge        # 首次：初始化AI知识库
python manage.py createsuperuser       # 首次：Django Admin 账号
python manage.py runserver 0.0.0.0:8001
# 生产: python -m daphne -b 0.0.0.0 -p 8001 config.asgi:application
```

#### 步骤 4: 部署 IM 管理前端（端口 5176）
```bash
cd e:\workspace\python-prj\jiajiao\im-admin
npm install                            # 首次
npm run dev                            # → http://localhost:5176/
```

#### 步骤 5: 登录
1. 打开 http://localhost:5176/
2. 选择"账号密码"模式
3. 输入 `admin` / `admin123` → 登录

> 也支持"Token 登录"模式：粘贴主系统 JWT Token（主系统运行时可用）

### 5.3 默认值速查

| 配置项 | 默认值 |
|--------|--------|
| **IM 管理后台账号** | **admin / admin123** |
| IM SECRET_KEY | `im-system-secret-key-change-in-production` |
| 主系统 SECRET_KEY | `django-insecure-dev-key-change-in-production` |
| MAIN_SYSTEM_SECRET_KEY | `django-insecure-dev-key-change-in-production`（必须与主系统一致） |
| SERVICE_KEY | `im-service-secret-key` |
| REDIS_URL | `redis://127.0.0.1:6379/3` |

### 5.4 登录方式

| 方式 | 适用场景 | 操作 |
|------|----------|------|
| 账号密码 | **推荐**，不依赖主系统 | 输入 admin / admin123 |
| Token 登录 | 主系统运行时 | 粘贴主系统 JWT Token |

### 5.5 常见问题

**Q: 登录提示 "Request failed with status code 500"**
- 检查 IM 后端是否运行在 8001 端口
- 推荐使用"账号密码"模式登录（admin / admin123），不依赖主系统

**Q: 健康检查显示 redis: error**
- Redis 未启动，执行 `redis-server`

**Q: Token 登录失败**
- 主系统需运行在 8000 端口
- 或检查 `.env` 中 `MAIN_SYSTEM_SECRET_KEY` 是否与主系统一致

**Q: WebSocket 连接失败**
- 开发环境用 `python manage.py runserver`（支持 WebSocket）
- 生产环境用 `daphne`

python -m daphne -p 8000 config.asgi:application

### 5.2 生产环境部署

#### Docker 部署

```dockerfile
# Dockerfile
FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN python manage.py collectstatic --noinput
RUN python manage.py migrate

EXPOSE 8001
CMD ["daphne", "-b", "0.0.0.0", "-p", "8001", "config.asgi:application"]
```

```yaml
# docker-compose.yml
version: '3.8'
services:
  im-server:
    build: .
    ports:
      - "8001:8001"
    environment:
      - DEBUG=False
      - SECRET_KEY=${SECRET_KEY}
      - DATABASE_URL=postgres://im:im@im-db:5432/jiajiao_im
      - REDIS_URL=redis://im-redis:6379/0
      - MAIN_SYSTEM_URL=http://main-server:8000
      - SERVICE_KEY=${SERVICE_KEY}
      - MAIN_SYSTEM_API_KEY=${MAIN_SYSTEM_API_KEY}
      - CORS_ORIGINS=https://jiajiao.example.com
    depends_on:
      - im-db
      - im-redis
    restart: always

  im-db:
    image: postgres:15
    environment:
      POSTGRES_DB: jiajiao_im
      POSTGRES_USER: im
      POSTGRES_PASSWORD: im
    volumes:
      - im-db-data:/var/lib/postgresql/data

  im-redis:
    image: redis:7-alpine
    restart: always

volumes:
  im-db-data:
```

#### Nginx 配置

```nginx
upstream im_backend {
    server 127.0.0.1:8001;
}

server {
    listen 80;

    # IM REST API
    location /api/im/ {
        proxy_pass http://im_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # IM WebSocket
    location /ws/ {
        proxy_pass http://im_backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 86400;
    }

    # 静态文件
    location /static/ {
        alias /app/static/;
    }
    location /media/ {
        alias /app/media/;
    }
}
```

### 5.3 部署检查清单

| 项目 | 命令 | 说明 |
|------|------|------|
| 系统检查 | `python manage.py check` | 确认无错误 |
| 数据库迁移 | `python manage.py migrate` | 创建表结构 |
| 初始化知识库 | `python manage.py init_knowledge` | 加载AI知识库 |
| 健康检查 | `curl http://localhost:8001/api/im/health/` | 验证服务正常 |
| 测试 | `python manage.py test` | 120个测试 |

---

## 六、配置文档

### 6.1 环境变量（.env）

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| DEBUG | 否 | False | 调试模式 |
| SECRET_KEY | 是 | - | Django 密钥 |
| DATABASE_URL | 否 | SQLite | 数据库连接串 |
| REDIS_URL | 是 | - | Redis 地址 |
| MAIN_SYSTEM_URL | 是 | - | 主系统地址 |
| SERVICE_KEY | 是 | - | 服务间密钥（主系统→IM） |
| MAIN_SYSTEM_API_KEY | 是 | - | 主系统API密钥（IM→主系统） |
| ALLOWED_HOSTS | 否 | * | 允许的Host |
| CORS_ORIGINS | 否 | - | 额外CORS来源（逗号分隔） |

### 6.2 主系统侧配置

主系统（jiajiao backend）需添加以下配置：

```python
# backend/config/settings/development.py
IM_SYSTEM_URL = 'http://localhost:8001'
IM_SERVICE_KEY = 'im-service-secret-key'
```

主系统新增 API 端点（供 IM 调用）：

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/users/verify-token/` | 验证 JWT |
| GET | `/api/v1/users/info/?user_id=xxx` | 获取用户信息 |

### 6.3 主系统使用 IMClient

```python
from apps.im_client import IMClient

# 发送系统消息
IMClient.send_system_message(
    user_id='user-uuid',
    title='审核通过',
    content='恭喜通过审核！',
    msg_type='card',
    card_data={'card_type': 'audit', 'url': '/profile/teacher'}
)

# 创建课程群
IMClient.create_course_group(
    course_id='course-uuid',
    course_name='高一数学',
    member_ids=['student-id', 'teacher-id']
)

# 群发消息
IMClient.broadcast(
    target_user_ids=['uid1', 'uid2'],
    title='系统公告',
    content='维护通知'
)
```

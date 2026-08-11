# 在线1对1家教撮合平台 - Bug 汇总报告

> 生成时间：2026-08-04  
> 审查方式：基于当前代码库静态分析，聚焦功能正确性、安全性与业务闭环  
> 覆盖范围：后端（Django REST Framework / Channels）、前端（Vue 3 + TypeScript）、容器部署配置

---

## 1. 总体概况

本次审查共发现 **后端 54 个问题 + 前端 42 个问题**，按严重级别分布如下：

| 范围 | Critical | Major | Minor | 合计 |
| :--- | :---: | :---: | :---: | :---: |
| 后端 | 14 | 26 | 16 | 56 |
| 前端 | 4 | 23 | 15 | 42 |
| **合计** | **18** | **49** | **31** | **98** |

> 注：部分问题同时涉及前后端，已在后端或前端中归入主要责任方，实际独立问题约 90 个。

**最紧迫的 5 类风险**：
1. **认证与越权**：IM 接口可被 X-User-Id 冒用、短信登录可创建 admin、管理员权限校验不足
2. **资金安全**：订单可被他人支付、支付回调不更新状态、结算单从未生成
3. **数据安全**：备份接口路径遍历 / Zip Slip、SHA256 校验可被绕过
4. **业务闭环**：课程/订单无法完成、评价系统无法提交、推荐缓存从未触发
5. **前端安全与可用性**：路由启动崩溃、多处 `v-html` XSS、管理后台无权限隔离

---

# 第一部分：后端 Bug

> 覆盖 `backend/apps/*`、`backend/config/*`、`backend/common/*`、`docker/*`

---

## 2. Critical 级别 Bug（14 个）

| 序号 | 问题 | 文件位置 | 影响 |
| :--- | :--- | :--- | :--- |
| C01 | X-User-Id 头部被无条件信任，可冒充任意用户调用 IM 接口 | [accounts/authentication.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/accounts/authentication.py#L26-L52) | IM 认证完全绕过，水平/垂直越权 |
| C02 | 短信登录允许客户端指定 `role='admin'` | [users/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/users/views.py#L39-L56) | 普通用户可直接注册为管理员 |
| C03 | IM `handle_message` 未校验 `sender_id` 与当前用户一致 | [chat/consumers.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/chat/consumers.py#L432-L488) | 可伪造身份发送消息 |
| C04 | 私聊中可任意将非成员添加为接收方并加入会话 | [chat/consumers.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/chat/consumers.py#L496-L515) | 会话成员被非法注入，隐私泄露 |
| C05 | 离线消息 fallback API 端点不存在（POST 405） | [chat/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/chat/views.py#L141-L164) | WebSocket 断开时消息全部丢失 |
| C06 | 备份下载/删除/恢复存在路径遍历 | [admin_panel/views/backup.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/admin_panel/views/backup.py#L132-L182) | 任意文件读取/删除/覆盖 |
| C07 | 上传备份包存在 Zip Slip / 任意文件覆盖 | [admin_panel/views/backup.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/admin_panel/views/backup.py#L221-L298) | 上传恶意 zip 可覆盖数据库/配置文件 |
| C08 | 生产环境（MySQL）下备份/恢复功能完全不可用 | [admin_panel/views/backup.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/admin_panel/views/backup.py#L26-L27) | 生产容器备份模块失效 |
| C09 | 订单支付接口未校验订单归属 | [order/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/order/views.py#L53-L64) | 可为他人订单越权支付 |
| C10 | 支付回调仅验签，不更新订单状态 | [order/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/order/views.py#L77-L89) | 用户已扣款但系统不发货 |
| C11 | Settlement 结算单从未生成，教师无法提现 | [order/services.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/order/services.py#L56-L74) | 教师收入无法结算提现 |
| C12 | 预约/订单完成流程缺失，评价入口永远不可达 | [appointment/models.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/appointment/models.py#L7-L12)、[review/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/review/views.py#L35-L41) | 课程无法闭环、评价系统不可用 |
| C13 | 评价提交未校验订单归属，且序列化器字段不一致 | [review/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/review/views.py#L35-L41) | 可伪造评价、接口可能校验失败 |
| C14 | 教师回复评价接口缺少 `queryset`，调用即 500 | [review/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/review/views.py#L11-L13) | 教师回复功能完全不可用 |

---

## 3. Major 级别 Bug（26 个）

### 3.1 认证/权限/配置

| 序号 | 问题 | 文件位置 | 影响 |
| :--- | :--- | :--- | :--- |
| M01 | SECRET_KEY 使用硬编码默认值 | [config/settings/base.py](file:///e:/workspace/python-prj/jiajiao/backend/config/settings/base.py#L10) | 可伪造 JWT |
| M02 | 服务间密钥硬编码且配置项不一致（SERVICE_KEY vs IM_SERVICE_KEY） | [config/settings/base.py](file:///e:/workspace/python-prj/jiajiao/backend/config/settings/base.py#L189)、[users/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/users/views.py#L194-L195) | 服务间接口可被冒用 |
| M03 | verify-token 接口未实际校验服务密钥 | [users/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/users/views.py#L157-L189) | 泄露用户手机号等 PII |
| M04 | teachers/apply/ URL 被动态路由覆盖导致 404 | [users/urls.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/users/urls.py#L20-L23) | 教师入驻接口不可用 |
| M05 | refresh token 轮换后未加入黑名单 | [config/settings/base.py](file:///e:/workspace/python-prj/jiajiao/backend/config/settings/base.py#L129-L134) | 退出登录后旧 token 仍可续签 |
| M06 | CORS 默认允许所有来源 | [config/settings/base.py](file:///e:/workspace/python-prj/jiajiao/backend/config/settings/base.py#L137) | 生产环境跨域风险 |
| M07 | ALLOWED_HOSTS 默认允许所有主机 | [config/settings/base.py](file:///e:/workspace/python-prj/jiajiao/backend/config/settings/base.py#L12) | Host 头攻击风险 |
| M08 | IsAdmin 仅校验 role，未校验 Django staff/superuser | [common/utils/permissions.py](file:///e:/workspace/python-prj/jiajiao/backend/common/utils/permissions.py#L20-L22) | 角色伪造即可获得后台权限 |

### 3.2 IM / 消息

| 序号 | 问题 | 文件位置 | 影响 |
| :--- | :--- | :--- | :--- |
| M09 | 消息序号 `seq` 非原子生成，并发重复 | [chat/consumers.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/chat/consumers.py#L1044-L1061) | 消息乱序/覆盖 |
| M10 | 用户 channel 集合缓存非原子读写 | [chat/consumers.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/chat/consumers.py#L222-L252) | 在线状态/踢下线错误 |
| M11 | 免打扰房间错误过滤对方历史消息 | [chat/services.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/chat/services.py#L138-L140) | 免打扰会话只能看到自己消息 |
| M12 | 敏感词过滤可被 card/转发消息绕过 | [chat/consumers.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/chat/consumers.py#L466-L474) | 内容审核失效 |
| M13 | 转发消息未处理接收方免打扰及私聊差异推送 | [chat/consumers.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/chat/consumers.py#L655-L674) | 免打扰失效、多端展示不一致 |
| M14 | 文件上传仅校验扩展名，存在内容欺骗 | [chat/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/chat/views.py#L219-L265) | 可上传恶意文件 |

### 3.3 备份/恢复/部署

| 序号 | 问题 | 文件位置 | 影响 |
| :--- | :--- | :--- | :--- |
| M15 | SHA256 校验值来自上传 zip 内部，可被任意篡改 | [admin_panel/views/backup.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/admin_panel/views/backup.py#L247-L269) | 恶意数据库可通过校验 |
| M16 | 恢复流程非原子替换，存在数据损坏风险 | [admin_panel/views/backup.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/admin_panel/views/backup.py#L311-L319) | 中断后数据库损坏 |
| M17 | 并发备份/恢复文件名冲突导致覆盖 | [admin_panel/views/backup.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/admin_panel/views/backup.py#L42-L43) | 备份被覆盖、无法回滚 |
| M18 | 自动重启脚本与生产部署不匹配 | [admin_panel/views/backup.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/admin_panel/views/backup.py#L327-L335)、[restart_service.py](file:///e:/workspace/python-prj/jiajiao/backend/restart_service.py#L1-L32) | 恢复后重启失败 |

### 3.4 核心业务

| 序号 | 问题 | 文件位置 | 影响 |
| :--- | :--- | :--- | :--- |
| M19 | 订单金额只取 `price_min`，忽略时长与多时段 | [order/services.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/order/services.py#L18-L31) | 金额、佣金、收入计算错误 |
| M20 | 需求详情接口可访问非公开需求 | [demand/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/demand/views.py#L62-L64) | 草稿/下架需求信息泄露 |
| M21 | 教师响应需求未校验需求状态 | [demand/services.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/demand/services.py#L10-L28) | 可对草稿/已结束需求响应 |
| M22 | 预约取消后未联动取消/退款关联订单 | [appointment/services.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/appointment/services.py#L43-L50) | 财务数据混乱、重复扣款 |
| M23 | 多时段预约的会议与订单只按第一个时段处理 | [appointment/services.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/appointment/services.py#L63-L76) | 会议时间错误、订单金额少算 |
| M24 | 通知服务异常即丢弃，且通知列表只展示公告 | [notification/push.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/notification/push.py#L9-L32)、[notification/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/notification/views.py#L39-L67) | 业务通知不可见/丢失 |
| M25 | 教师平均评分与评价数量从不更新 | [review/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/review/views.py#L41) | 评分系统失效 |
| M26 | 前端错误事件无法精确匹配失败消息 | [Messages.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/message/Messages.vue#L1858-L1869) | 消息状态错误标记 |

---

## 4. Minor 级别 Bug（16 个）

| 序号 | 问题 | 文件位置 | 影响 |
| :--- | :--- | :--- | :--- |
| N01 | JWTViaMainSystemAuthentication 吞掉所有异常 | [accounts/authentication.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/accounts/authentication.py#L76-L80) | 安全事件排查困难 |
| N02 | 短信验证码使用非加密安全随机数 | [users/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/users/views.py#L87) | 验证码可预测性风险 |
| N03 | 短信验证码校验缺少请求频率限制 | [users/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/users/views.py#L39-L74) | 可被暴力尝试 |
| N04 | 管理后台禁言/封禁 duration 非法输入抛 500 | [im_admin/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/im_admin/views.py#L351) | 体验差 |
| N05 | `recallMessageViaApi` 名不副实，仍走 WebSocket | [Messages.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/message/Messages.vue#L1533-L1538) | 离线时撤回失败 |
| N06 | 数据库升级调用硬编码 `python` 解释器 | [admin_panel/views/backup.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/admin_panel/views/backup.py#L353-L388) | 某些 Linux 环境无 python 命令 |
| N07 | 前端下载未校验响应 Content-Type | [Backup.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/system/Backup.vue#L181-L200) | 下载失败时得到无效文件 |
| N08 | 前端上传组件 token 为 setup 时一次性获取 | [Backup.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/system/Backup.vue#L127-L130) | token 刷新后上传 401 |
| N09 | 备份下载将整个 zip 读入内存 | [admin_panel/views/backup.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/admin_panel/views/backup.py#L150-L157) | 大库 OOM 风险 |
| N10 | 管理后台下架需求写入非法状态“停止” | [admin_panel/views/demand.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/admin_panel/views/demand.py#L99-L100) | 状态机不一致 |
| N11 | 创建预约冲突返回 HTTP 200 | [appointment/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/appointment/views.py#L33-L49) | 前端可能误判成功 |
| N12 | 管理后台修改评价状态允许非法值“hidden” | [admin_panel/views/review.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/admin_panel/views/review.py#L82-L87) | 评价状态不合法 |
| N13 | 推荐缓存任务从未被触发 | [demand/views.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/demand/views.py#L104-L113) | 推荐接口常返回空 |
| N14 | 推荐引擎时间匹配为固定占位分 | [recommendation/engine.py](file:///e:/workspace/python-prj/jiajiao/backend/apps/recommendation/engine.py#L45-L71) | 时间维度无效 |
| N15 | Celery Beat 未在 docker-compose 中配置 | [docker/docker-compose.yml](file:///e:/workspace/python-prj/jiajiao/docker/docker-compose.yml) | 定时任务无法调度 |
| N16 | 生产后端使用 Gunicorn（WSGI），不支持 WebSocket | [docker/Dockerfile.backend](file:///e:/workspace/python-prj/jiajiao/docker/Dockerfile.backend)、[docker-compose.yml](file:///e:/workspace/python-prj/jiajiao/docker/docker-compose.yml) | IM 实时消息生产不可用 |

---

## 5. 后端详细问题说明与修复建议

### 5.1 认证与权限

#### C01 / C02：IM X-User-Id 认证绕过 + 短信登录可创建 admin

**问题描述**：
- `UserIdAuthentication` 直接读取 `X-User-Id` header 构造 `is_authenticated=True` 的用户，无签名/Token 校验。
- `sms_login` 将客户端传入的 `role` 直接写入 `User` 默认值。

**修复建议**：
1. `UserIdAuthentication` 仅用于受信内网，必须校验服务间密钥；公开 IM 接口改用 `JWTViaMainSystemAuthentication`。
2. `sms_login` 固定默认角色为 `student`，禁止客户端传入 `role`；管理员角色通过后台命令或受控流程授权。
3. `IsAdmin` 同时校验 `request.user.is_staff` 或 `is_superuser`。

### 5.2 资金安全

#### C09 / C10 / C11：支付与结算链路断裂

**问题描述**：
- `OrderViewSet.pay()` 使用 `Order.objects.get(id=pk)`，未限制当前用户只能操作自己的订单。
- `payment_callback` 验签通过后只返回 `SUCCESS`，不更新订单状态。
- `Settlement` 模型从未被创建，提现接口查询结果恒为空。

**修复建议**：
1. 支付前校验 `order.student == request.user or order.parent == request.user`。
2. 回调中校验金额与订单号，原子更新 `Order.status='payed'` 并记录 `transaction_id`，增加幂等控制。
3. 在订单完成/支付时按规则生成 `Settlement` 记录，提现成功后更新状态。

### 5.3 数据安全

#### C06 / C07 / M15：备份功能安全缺陷

**问题描述**：
- 备份下载/删除/恢复/重命名直接拼接 `BACKUP_DIR / filename`，存在路径遍历。
- `zipfile.extractall` 未校验条目路径，存在 Zip Slip。
- SHA256 校验值来自上传 zip 内部的 `*.sha256.json`，可被攻击者同步篡改。

**修复建议**：
1. 对 `filename` 严格白名单校验，仅允许 `^[\w\-_]+\.sqlite3$`。
2. 解压前逐条检查 zip 条目，拒绝包含路径分隔符或 `..` 的条目。
3. SHA256 应在系统侧独立记录（如数据库或对象存储元数据），不依赖上传包内的 manifest。
4. 使用 `FileResponse` 流式返回下载内容。

### 5.4 业务闭环

#### C12 / C13 / C14 / M19 / M22 / M23：预约/订单/评价流程缺陷

**问题描述**：
- 没有任何代码将 `Appointment` / `Order` 置为 `completed`。
- `ReviewViewSet` 未设置 `queryset`，`reply()` 调用 500；`create()` 未校验订单归属。
- 订单金额只取 `price_min`；多时段预约只处理第一节；取消预约不联动订单。

**修复建议**：
1. 增加课程完成确认机制（教师/家长确认或定时任务），完成后同步更新 `Appointment` 与 `Order` 状态。
2. 为 `ReviewViewSet` 设置 `queryset` 并限制操作范围；`create()` 中传入 `order` 并校验归属。
3. 根据实际时长/`slots` 数量计算金额；取消预约时同步处理关联订单状态。

### 5.5 IM 消息一致性

#### C03 / C04 / C05 / M09 / M11 / M12 / M13 / M14 / M26

**问题描述**：
- `handle_message` 未覆盖/校验 `sender_id`。
- 私聊可自动注入第三方为接收方。
- WebSocket 断开期间前端 fallback 到不存在的 POST 端点。
- `seq` 通过 `Max('seq') + 1` 生成，非原子。
- 免打扰错误过滤消息；敏感词对 `card`/转发绕过；转发不处理免打扰。

**修复建议**：
1. 强制 `sender_id = self.user_id`。
2. 私聊接收方只能从现有另一成员确定，禁止自动添加。
3. 在 `MessageListView` 补充 `post` 方法实现离线消息保存。
4. 使用 `select_for_update()` 或数据库约束保证 `seq` 唯一。
5. 移除免打扰对消息查询的过滤；统一敏感词检查入口；转发复用私聊分发逻辑。

### 5.6 配置与部署

#### M01 / M02 / M05 / M06 / M07 / M18 / N15 / N16

**问题描述**：
- SECRET_KEY、服务密钥、CORS、ALLOWED_HOSTS 默认配置不安全。
- refresh token 轮换后未黑名单。
- 恢复后自动重启脚本与生产部署不匹配。
- docker-compose 缺少 Celery Beat 且使用 WSGI，WebSocket 不可用。

**修复建议**：
1. 移除所有硬编码密钥默认值，强制从环境变量读取并校验。
2. 启用 `rest_framework_simplejwt.token_blacklist`。
3. 生产关闭 `CORS_ALLOW_ALL_ORIGINS`，显式配置域名白名单；`ALLOWED_HOSTS` 非空校验。
4. 移除服务内手动重启，改为容器编排/服务管理器重启。
5. 增加 `celery-beat` 服务；生产使用 Daphne 替代 Gunicorn 或单独部署 Daphne。

---

## 6. 后端修复优先级建议

### P0（立即修复，阻塞上线）
- C01 / C02 / C08 / C09 / C10 / C11 / C12 / C13 / C14
- C06 / C07

### P1（上线前必须修复）
- C03 / C04 / C05
- M01 / M02 / M05 / M06 / M07 / M08
- M09 / M11 / M14 / M19 / M22 / M23
- M15 / M16 / M17 / M18

### P2（尽快修复）
- M03 / M04 / M10 / M12 / M13 / M26
- M20 / M21 / M24 / M25
- N01 - N16 中影响体验与安全监控的问题

---

# 第二部分：前端 Bug

> 覆盖 `frontend/src`（用户端）、`admin/src`（管理后台）

---

## 7. 用户端前端（frontend/src）

### FE-C01 路由守卫在模块顶层调用 `useLoginModal()`（已修复）

- **文件位置**：[frontend/src/router/index.ts](file:///e:/workspace/python-prj/jiajiao/frontend/src/router/index.ts#L1-L5)
- **严重级别**：critical
- **问题简述**：`ref()` 在 setup 作用域外调用，应用启动可能崩溃，登录弹窗拦截失效。
- **解决方式**：将 `useLoginModal()` 调用移到 `router.beforeEach` 内部；已修改 `router.beforeEach` 在需要时动态调用。

### FE-C02 静态页面 `PageContent.vue` 直接 `v-html` 渲染后端 HTML（已修复）

- **文件位置**：[frontend/src/views/static/PageContent.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/static/PageContent.vue#L6)
- **严重级别**：critical
- **问题简述**：后端返回的 HTML 直接插入 DOM，存在存储型 XSS。
- **解决方式**：已安装 `dompurify` 并在 `formattedContent` 中对允许标签/属性做白名单清洗。

### FE-C03 表单组件 `Input.vue` / `Select.vue` / `Tag.vue` 的 `label` 使用 `v-html`（已修复）

- **文件位置**：[frontend/src/components/shared/Input.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/components/shared/Input.vue#L50)、[Select.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/components/shared/Select.vue#L95)、[Tag.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/components/shared/Tag.vue#L38)
- **严重级别**：critical
- **问题简述**：`label` prop 可被动态注入 HTML/JS。
- **解决方式**：已移除 `v-html`，改为文本插值；新增 `required` / `hint` prop 渲染必填标记与提示；同步更新了所有调用处。

### FE-M01 Token 刷新未校验新 token 是否存在（已修复）

- **文件位置**：[frontend/src/api/request.ts](file:///e:/workspace/python-prj/jiajiao/frontend/src/api/request.ts#L66-L70)
- **严重级别**：major
- **问题简述**：可能将 `undefined` 写入 localStorage，后续请求带 `Bearer undefined`。
- **解决方式**：已在写入前校验 `newToken` 是否存在，无效时抛出异常并执行登出清理。

### FE-M02 `TeacherDetail.vue` 局部 `handleError` 覆盖全局错误处理（已修复）

- **文件位置**：[frontend/src/views/teacher/TeacherDetail.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/teacher/TeacherDetail.vue#L291)
- **严重级别**：major
- **问题简述**：局部函数遮蔽全局导入，非 401 错误无提示。
- **解决方式**：已将局部函数重命名为 `handleAuthError`，全局导入的 `handleError` 恢复正常调用。

### FE-M03 预约提交未校验 `teacher.value.id`（已修复）

- **文件位置**：[frontend/src/views/teacher/TeacherDetail.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/teacher/TeacherDetail.vue#L519-L555)
- **严重级别**：major
- **问题简述**：教师数据未加载完成时可能提交 `undefined`。
- **解决方式**：已在 `makeAppointment` 开头增加 `teacher.value?.id` 校验，未加载时提示并返回。

### FE-M04 `StudentProfile.vue` 直接修改 Pinia store 的 `user`

- **文件位置**：[frontend/src/views/profile/StudentProfile.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/profile/StudentProfile.vue#L786-L788)
- **严重级别**：major
- **问题简述**：直接赋值破坏响应式追踪，Header/Sidebar 等组件可能不更新。
- **解决方式**：在 `stores/user.ts` 提供 `updateUser(partial)` action，所有页面统一调用。

### FE-M05 `isLoadingDraft` 是普通变量而非响应式

- **文件位置**：[frontend/src/views/profile/StudentProfile.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/profile/StudentProfile.vue#L721)
- **严重级别**：major
- **问题简述**：watch 无法追踪其变化，自动填充默认时段逻辑不可靠。
- **解决方式**：改为 `const isLoadingDraft = ref(false)`，所有读写同步改为 `.value`。

### FE-M06 `TeacherFavorites.vue` 读取 localStorage 而非后端真实收藏接口（已修复）

- **文件位置**：[frontend/src/views/teacher/TeacherFavorites.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/teacher/TeacherFavorites.vue#L25-L27)
- **严重级别**：major
- **问题简述**：localStorage 无写入逻辑且不同步，收藏列表为空或陈旧。
- **解决方式**：已改为调用后端 `favoriteApi.list()` 获取真实收藏列表。

### FE-M07 头像/证件图片直接以 base64 data URL 提交

- **文件位置**：[frontend/src/views/profile/StudentProfile.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/profile/StudentProfile.vue#L850)、[TeacherProfile.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/profile/TeacherProfile.vue#L1004-L1048)
- **严重级别**：major
- **问题简述**：请求体巨大，易超时或被 413 拒绝。
- **解决方式**：增加独立图片上传接口（如 `POST /upload/`），先上传获取 URL，资料表单提交 URL。

### FE-M08 `Messages.vue` 直接 `window.open(msg.content)` 打开文件/图片 URL（已修复）

- **文件位置**：[frontend/src/views/message/Messages.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/message/Messages.vue#L1487-L1491)
- **严重级别**：major
- **问题简述**：`msg.content` 可被伪造为钓鱼或恶意链接。
- **解决方式**：已增加 `isSafeFileUrl` 校验，仅允许相对路径、同源或 http(s) 链接；使用带 `noopener noreferrer` 的 `<a download>` 打开，复制文件消息也复用同一函数。

### FE-M09 IM 相关 API 使用独立 `fetch` 与 token

- **文件位置**：[frontend/src/api/order.ts](file:///e:/workspace/python-prj/jiajiao/frontend/src/api/order.ts#L9-L22)
- **严重级别**：major
- **问题简述**：未复用统一 Axios 的 token 刷新、401 跳转、错误拦截。
- **解决方式**：创建 `imRequest` Axios 实例复用统一拦截器，所有 IM 请求统一走该实例。

### FE-M10 `saveAllInfo` / `saveAllProfile` 一次性全量提交

- **文件位置**：[frontend/src/views/profile/StudentProfile.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/profile/StudentProfile.vue#L831-L844)
- **严重级别**：major
- **问题简述**：多表单字段冲突，空值可能覆盖后端已有数据。
- **解决方式**：分模块保存；提交前过滤未修改或空值字段；建立前后端字段映射表避免同名冲突。

### FE-N01 `TeacherProfile.vue` 教龄字段类型与赋值不匹配

- **文件位置**：[frontend/src/views/profile/TeacherProfile.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/profile/TeacherProfile.vue#L719)
- **严重级别**：minor
- **问题简述**：声明为 `number | null`，实际被赋空字符串。
- **解决方式**：统一字段类型为 `string`；或在提交前 `parseInt` 转换为 `number | null`。

### FE-N02 身份证号校验可能越界访问（已修复）

- **文件位置**：[frontend/src/views/profile/TeacherProfile.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/profile/TeacherProfile.vue#L741-L747)
- **严重级别**：minor
- **问题简述**：直接访问 `num[17]`，后续正则放宽可能抛异常。
- **解决方式**：已在正则校验后增加 `num.length !== 18` 长度检查。

### FE-N03 `Messages.vue` 刷新最新消息缺少请求过期丢弃机制

- **文件位置**：[frontend/src/views/message/Messages.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/message/Messages.vue#L472-L512)
- **严重级别**：minor
- **问题简述**：快速切换会话时旧请求结果可能覆盖当前会话。
- **解决方式**：引入 `latestLoadRequestId`，响应回来时校验是否已过期，过期则丢弃。

### FE-N04 `Home.vue` 关键接口异常被静默吞掉

- **文件位置**：[frontend/src/views/home/Home.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/home/Home.vue#L172-L177)
- **严重级别**：minor
- **问题简述**：推荐教师加载失败无用户提示。
- **解决方式**：catch 中调用 `handleError` 或展示占位/重试 UI。

### FE-N05 多处使用原生 `alert()` 暴露后端错误信息

- **文件位置**：多个页面
- **严重级别**：minor
- **问题简述**：体验差，可能暴露内部错误信息。
- **解决方式**：统一封装 Toast/Modal 错误提示组件，过滤敏感堆栈与对象类型错误。

### FE-N06 `Messages.vue` base64 图片/视频预加载长期占用内存

- **文件位置**：[frontend/src/views/message/Messages.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/message/Messages.vue#L1375-L1405)
- **严重级别**：minor
- **问题简述**：大文件 base64 预览长期占用内存。
- **解决方式**：预览改用 `URL.createObjectURL(file)`，文件发送/移除后调用 `URL.revokeObjectURL` 释放。

### FE-N07 教师详情页预约弹窗 Element Plus 日期选择器移动端适配差

- **文件位置**：[frontend/src/views/teacher/TeacherDetail.vue](file:///e:/workspace/python-prj/jiajiao/frontend/src/views/teacher/TeacherDetail.vue#L229-L238)
- **严重级别**：minor
- **问题简述**：桌面端日期选择器在小屏触控体验差。
- **解决方式**：移动端条件渲染 Vant 日历组件，或降级为原生日期输入框。

---

## 8. 管理后台前端（admin/src）

### AD-C01 系统配置页图片上传 URL 重复 baseURL（已修复）

- **文件位置**：[admin/src/views/system/Config.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/system/Config.vue#L121)
- **严重级别**：critical
- **问题简述**：请求变成 `/api/v1/api/v1/admin/upload/image/`，必然 404。
- **解决方式**：已去掉重复前缀，改为 `request.post('/admin/upload/image/', ...)`。

### AD-M01 主请求实例 401 未清除 token，且无统一错误提示（已修复）

- **文件位置**：[admin/src/api/request.ts](file:///e:/workspace/python-prj/jiajiao/admin/src/api/request.ts#L11-L17)
- **严重级别**：major
- **问题简述**：token 过期后残留旧 token；非 401 错误被静默吞掉。
- **解决方式**：已在响应拦截器中 401 时清除 `admin_token`/`admin_user` 并跳转登录；其他 >=400 错误统一 `ElMessage.error` 提示。

### AD-M02 备份上传组件 token 为 setup 时一次性获取

- **文件位置**：[admin/src/views/system/Backup.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/system/Backup.vue#L127-L130)
- **严重级别**：major
- **问题简述**：token 刷新或过期后上传仍使用旧 token。
- **解决方式**：`uploadHeaders` 改为函数返回，或在 `before-upload` 钩子中动态读取 token；更优方案是统一由 Axios 拦截器注入 token。

### AD-M03 路由仅校验登录态，无角色/权限隔离（已部分修复）

- **文件位置**：[admin/src/router/index.ts](file:///e:/workspace/python-prj/jiajiao/admin/src/router/index.ts#L35-L39)
- **严重级别**：major
- **问题简述**：任何登录用户都能访问备份、资金、配置等高危页面。
- **解决方式**：已登录时存储 `admin_user` 到 localStorage；为 `/config`、`/backup` 添加 `meta.requiresAdmin`；路由守卫校验 `admin_user.role === 'admin'`。当前后端仅区分 admin/非 admin，完整 RBAC 需后端扩展角色体系后同步调整。

### AD-M04 大量空 `catch {}` 导致请求失败无感知

- **文件位置**：分布于 Dashboard、UserList、OrderList、DemandList 等
- **严重级别**：major
- **问题简述**：接口异常时用户看到空数据或旧数据，无法感知失败。
- **解决方式**：统一在 catch 中给出 `ElMessage.error(err?.response?.data?.message || '请求失败')`；列表失败显示占位或重试按钮。

### AD-M05 用户冻结/解冻无二次确认（已修复）

- **文件位置**：[admin/src/views/user/UserList.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/user/UserList.vue#L135-L148)
- **严重级别**：major
- **问题简述**：误点击会立即改变用户状态。
- **解决方式**：已为 `freeze`/`unfreeze` 增加 `ElMessageBox.confirm`；操作成功后重新加载列表，失败时给出错误提示。

### AD-M06 订单退款无二次确认

- **文件位置**：[admin/src/views/order/OrderList.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/order/OrderList.vue#L153-L166)
- **严重级别**：major
- **问题简述**：资金操作误点即触发退款。
- **解决方式**：在 `doRefund` 中增加 `ElMessageBox.confirm`，明确提示“将原路退回 ¥xxx”。

### AD-M07 需求审核通过/下架无二次确认

- **文件位置**：[admin/src/views/demand/DemandList.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/demand/DemandList.vue#L172-L199)
- **严重级别**：major
- **问题简述**：误点会通过或下架需求。
- **解决方式**：通过、下架、拒绝均增加 `ElMessageBox.confirm`；拒绝必须填写原因。

### AD-M08 教师审核通过无二次确认

- **文件位置**：[admin/src/views/teacher/TeacherAudit.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/teacher/TeacherAudit.vue#L110-L116)、[TeacherDetail.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/teacher/TeacherDetail.vue#L174-L185)
- **严重级别**：major
- **问题简述**：未核验资质即可通过，存在合规风险。
- **解决方式**：通过/拒绝均增加确认弹窗，拒绝必须填写原因。

### AD-M09 结算状态切换无二次确认

- **文件位置**：[admin/src/views/settlement/SettlementList.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/settlement/SettlementList.vue#L77-L87)
- **严重级别**：major
- **问题简述**：资金结算状态被误改，可能导致重复打款或对账错误。
- **解决方式**：提交前 `ElMessageBox.confirm`，提示当前操作不可逆转。

### AD-M10 用户状态变更后未刷新列表，仅修改本地数据

- **文件位置**：[admin/src/views/user/UserList.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/user/UserList.vue#L135-L187)
- **严重级别**：major
- **问题简述**：后端失败时前端仍显示已变更状态。
- **解决方式**：操作成功后调用 `loadPage(page.value)` 重新拉取当前页数据。

### AD-M11 系统配置页 Quill 富文本保存 HTML，存在存储型 XSS 风险

- **文件位置**：[admin/src/views/system/Config.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/system/Config.vue#L43-L49)
- **严重级别**：major
- **问题简述**：后台保存的原始 HTML 若在 C 端 `v-html` 渲染会执行脚本。
- **解决方式**：后端对 HTML 进行白名单过滤（如 bleach、DOMPurify）；或改用 Delta/JSON 格式存储。

### AD-M12 IM 仪表盘快捷入口指向不存在的路由

- **文件位置**：[admin/src/views/im/Dashboard.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/im/Dashboard.vue#L74-L82)
- **严重级别**：major
- **问题简述**：`/im/users`、`/im/logs` 未在路由中定义，点击 404。
- **解决方式**：补充对应页面与路由；或从快捷入口移除这两个链接。

### AD-N01 访问日志在登录页也被记录

- **文件位置**：[admin/src/router/index.ts](file:///e:/workspace/python-prj/jiajiao/admin/src/router/index.ts#L41-L47)
- **严重级别**：minor
- **问题简述**：未登录用户的 `/login` 访问也被记录。
- **解决方式**：先判断 `to.path !== '/login'`，再调用 `logAccess`。

### AD-N02 评价隐藏/恢复无二次确认

- **文件位置**：[admin/src/views/review/ReviewList.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/review/ReviewList.vue#L79-L84)
- **严重级别**：minor
- **问题简述**：误操作影响评价展示状态。
- **解决方式**：增加 `ElMessageBox.confirm`。

### AD-N03 预约介入无二次确认

- **文件位置**：[admin/src/views/appointment/AppointmentList.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/appointment/AppointmentList.vue#L91-L97)
- **严重级别**：minor
- **问题简述**：误点会取消用户预约。
- **解决方式**：增加确认弹窗。

### AD-N04 反馈标记已解决无二次确认

- **文件位置**：[admin/src/views/feedback/FeedbackList.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/feedback/FeedbackList.vue#L146-L152)
- **严重级别**：minor
- **问题简述**：未回复就误标记为已解决。
- **解决方式**：增加确认弹窗。

### AD-N05 教师审核列表通过后未刷新，仅从本地过滤

- **文件位置**：[admin/src/views/teacher/TeacherAudit.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/teacher/TeacherAudit.vue#L110-L116)
- **严重级别**：minor
- **问题简述**：列表状态可能与后端不一致。
- **解决方式**：成功后调用 `loadData()` 重新请求后端。

### AD-N06 意见反馈状态筛选未触发加载

- **文件位置**：[admin/src/views/feedback/FeedbackList.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/feedback/FeedbackList.vue#L5)
- **严重级别**：minor
- **问题简述**：切换状态筛选后列表不自动刷新。
- **解决方式**：`el-select` 添加 `@change="load"`。

### AD-N07 订单/评价/预约详情弹窗关闭后未清空数据

- **文件位置**：多个页面
- **严重级别**：minor
- **问题简述**：再次打开时先闪烁旧数据。
- **解决方式**：打开新详情前或抽屉/弹窗关闭事件中清空 `detail`。

### AD-N08 仪表盘 radio 按钮 `value` 属性不兼容 Element Plus 2.3

- **文件位置**：[admin/src/views/dashboard/Dashboard.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/dashboard/Dashboard.vue#L21-L23)
- **严重级别**：minor
- **问题简述**：切换周期按钮可能不生效，请求参数为空。
- **解决方式**：统一改为 `label="day"` / `label="month"`。

### AD-N09 教师审核待审核列表无分页

- **文件位置**：[admin/src/views/teacher/TeacherAudit.vue](file:///e:/workspace/python-prj/jiajiao/admin/src/views/teacher/TeacherAudit.vue#L50-L58)
- **严重级别**：minor
- **问题简述**：待审核数量大时页面卡顿且无法翻页。
- **解决方式**：待审核接口支持分页，并展示分页组件。

### AD-N10 `src/stores/` 为空，全局状态管理缺失

- **文件位置**：[admin/src/stores/](file:///e:/workspace/python-prj/jiajiao/admin/src/stores/)
- **严重级别**：minor
- **问题简述**：权限、用户信息在各组件重复读取 localStorage。
- **解决方式**：建立 Pinia store 管理 `user`、`permissions`、`appConfig` 等全局状态。

---

## 9. 前端修复优先级建议

### P0（立即修复）
- FE-C01：路由守卫顶层调用组合式函数
- FE-C02 / FE-C03：多处 `v-html` XSS
- AD-C01：系统配置图片上传 URL 错误

### P1（上线前修复）
- FE-M01：token 刷新未校验
- FE-M02 / FE-M03：教师详情页错误处理与预约校验
- FE-M06 / FE-M07：收藏接口与图片上传
- FE-M08 / FE-M09：IM 文件安全与请求统一
- FE-M10：资料保存字段覆盖
- AD-M03：路由权限隔离
- AD-M04：空 catch 统一错误提示
- AD-M05 至 AD-M09：危险操作二次确认
- AD-M10：操作后刷新列表
- AD-M11：富文本 XSS 后端清洗
- AD-M12：IM 仪表盘死链

### P2（尽快修复）
- FE-N01 - FE-N07
- AD-N01 - AD-N10

---

## 10. 后续建议

1. **补充自动化测试**：为支付回调、IM 消息、备份恢复、权限控制增加单元/集成测试。
2. **引入安全扫描**：定期运行 `bandit`、`safety`、`django-security-check` 等后端工具；前端运行 `eslint-plugin-security`、`dompurify` 校验。
3. **代码审计流程**：关键接口（支付、提现、备份、IM）在合并前强制双人 review。
4. **配置管理**：生产环境所有密钥、域名、白名单必须走环境变量/秘密管理工具，禁止默认值。
5. **日志与监控**：对认证失败、越权访问、支付异常、IM 异常增加结构化日志与告警。
6. **前端安全基线**：统一禁用 `v-html` 渲染用户/后端 HTML；建立前端错误提示与权限控制规范。

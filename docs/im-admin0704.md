# IM-Admin 前端项目 Bug 分析报告

> 分析日期：2026-07-04
> 项目：im-admin（IM 管理后台前端）
> 分析方法：逐文件代码审查 + 后端 API 契约交叉验证

---

## Bug 统计

| 严重程度 | 数量 | 影响范围 |
|---------|------|---------|
| 高 | 18 | 10 个页面功能完全不可用 |
| 中 | 9 | 6 个页面部分功能受损 |
| 低 | 4 | 3 个页面 UX 或安全问题 |
| **合计** | **31** | **覆盖全部 13 个页面** |

| 文件 | 高 | 中 | 低 | 小计 |
|------|---|---|---|------|
| Dashboard.vue | 1 | 0 | 1 | 2 |
| Login.vue | 0 | 1 | 0 | 1 |
| UserList.vue | 0 | 1 | 0 | 1 |
| RoomList.vue | 1 | 0 | 0 | 1 |
| MessageList.vue | 1 | 1 | 0 | 2 |
| ReportList.vue | 3 | 2 | 1 | 6 |
| KnowledgeBase.vue | 4 | 0 | 0 | 4 |
| Broadcast.vue | 4 | 0 | 0 | 4 |
| FileList.vue | 0 | 2 | 0 | 2 |
| Config.vue | 2 | 0 | 0 | 2 |
| SensitiveWords.vue | 2 | 1 | 1 | 4 |
| LogList.vue | 0 | 3 | 0 | 3 |
| Router/index.ts | 0 | 1 | 0 | 1 |

---

## 高严重度 Bug（18个）

### #1 Dashboard 仪表盘数据字段名全部不匹配
- **文件**: `src/views/Dashboard.vue` L96-103
- **问题**: 后端返回 `today_message_count`/`active_room_count`/`ai_serve_count`/`pending_report_count`/`system_health`，前端读取 `today_messages`/`active_rooms`/`ai_sessions`/`pending_reports`/`health`。5 个统计卡片始终为 0。
- **修复**: 前端字段名改为与后端一致。

### #2 ReportList 举报状态枚举与后端不匹配
- **文件**: `src/views/report/ReportList.vue` L6-11
- **问题**: 前端用 `processing`/`resolved`，后端合法值是 `pending`/`ignored`/`warned`/`muted`/`banned`/`deleted`。筛选无效。
- **修复**: 前端选项改为后端枚举值。

### #3 ReportList 提交处理发送无效 status 值
- **文件**: `src/views/report/ReportList.vue` L136-152
- **问题**: 除 ignore 外所有操作发送 `status: 'resolved'`，后端校验不通过返回 400。
- **修复**: `warn→warned, mute→muted, ban→banned, delete→deleted`。

### #4 ReportList 表格引用后端不存在的字段
- **文件**: `src/views/report/ReportList.vue` L17-30
- **问题**: 读取 `message_content`/`reported_name` 后端不返回；`reason` 显示英文而非 `reason_display`。
- **修复**: 用 `reason_display`；后端需补充消息内容和被举报人字段。

### #5 KnowledgeBase 批量导入请求格式错误
- **文件**: `src/views/ai/KnowledgeBase.vue` L222
- **问题**: 发送 `{ items: [...] }`，后端期望直接是 JSON 数组。返回 400。
- **修复**: `request.post(url, data)` 直接发数组。

### #6 KnowledgeBase 批量导入响应字段不匹配
- **文件**: `src/views/ai/KnowledgeBase.vue` L223
- **问题**: 读取 `res.success_count`，后端返回 `res.created`。显示 "成功 undefined 条"。
- **修复**: `res.created ?? data.length`。

### #7 KnowledgeBase 列表查询参数后端不支持
- **文件**: `src/views/ai/KnowledgeBase.vue` L140-141
- **问题**: 发送 `keyword`/`page`/`page_size`，后端只支持 `category`/`is_active`。搜索和分页无效。
- **修复**: 后端增加 keyword 搜索和分页支持。

### #8 KnowledgeBase keywords/quick_replies 以字符串而非数组提交
- **文件**: `src/views/ai/KnowledgeBase.vue` L174-181
- **问题**: 后端 JSONField 期望数组，前端发字符串 `"关键词1,关键词2"`。AI 遍历时类型错误。
- **修复**: 保存前 `split(/[,，]/).map(s => s.trim()).filter(Boolean)`。

### #9 Broadcast "全部用户"和"按角色"模式不可用
- **文件**: `src/views/broadcast/Broadcast.vue` L142-161
- **问题**: 后端要求 `target_user_ids` 非空，但 all/role 模式不发送该字段。两种模式返回 400。
- **修复**: 后端支持按角色和全部用户群发。

### #10 Broadcast POST 响应字段不匹配
- **文件**: `src/views/broadcast/Broadcast.vue` L154
- **问题**: 读取 `res.success_count`，后端返回 `res.sent_count`。显示 "成功 0 条"。
- **修复**: `res.sent_count ?? 0`。

### #11 Broadcast 群发记录列表字段完全不匹配
- **文件**: `src/views/broadcast/Broadcast.vue` L18-35
- **问题**: 前端期望 `title`/`content`/`success_count`/`status`，后端返回 AdminLog 的 `detail`/`admin_id`/`created_at`。列表数据全部为空。
- **修复**: 后端返回结构化群发记录。

### #12 Broadcast 状态筛选后端不支持
- **文件**: `src/views/broadcast/Broadcast.vue` L11-15
- **问题**: 发送 `status` 参数，后端不接受。筛选无效。
- **修复**: 后端增加 status 筛选。

### #13 Config GET 接口数据结构完全不匹配
- **文件**: `src/views/system/Config.vue` L67-80
- **问题**: 前端期望扁平对象，后端返回 `{ results: [{ config_key, config_value }] }`。配置无法加载。
- **修复**: 前端将列表转为扁平对象。

### #14 Config PUT 接口数据结构不匹配
- **文件**: `src/views/system/Config.vue` L82-91
- **问题**: 前端发扁平对象，后端期望 `{ configs: [...] }` 或单条。保存返回 400。
- **修复**: 前端转为 `{ configs: [{ config_key, config_value }] }`。

### #15 SensitiveWords 切换状态用 PUT 但后端只有 DELETE
- **文件**: `src/views/system/SensitiveWords.vue` L144-150
- **问题**: `request.put(.../sensitive-words/<id>/)`，后端无 put 方法。返回 405。
- **修复**: 后端增加 put 方法，或前端先删再建。

### #16 SensitiveWords 批量新增 API 格式不匹配
- **文件**: `src/views/system/SensitiveWords.vue` L124-142
- **问题**: 发送 `{ words: [...] }`，后端期望 `{ word: "词1\n词2" }`。返回 "敏感词不能为空"。
- **修复**: 前端用 `word: list.join('\n')`。

### #17 MessageList 日期范围参数名不匹配
- **文件**: `src/views/message/MessageList.vue` L119-122
- **问题**: 发送 `date_from`/`date_to`，后端期望 `start_date`/`end_date`。日期筛选无效。
- **修复**: 前端改参数名。

### #18 RoomList 会话详情"最近消息"永远为空
- **文件**: `src/views/room/RoomList.vue` L92-103
- **问题**: 读取 `detail.recent_messages`，后端只返回 `last_message`。标签页显示 "暂无消息"。
- **修复**: 后端增加 recent_messages，或前端用 last_message。

---

## 中严重度 Bug（9个）

### #19 FileList 文件名搜索后端不支持
- **文件**: `src/views/file/FileList.vue` L105-106
- **问题**: 发送 `keyword`，后端不支持。搜索无效。
- **修复**: 后端增加 keyword 过滤。

### #20 LogList 日期范围筛选后端不支持
- **文件**: `src/views/log/LogList.vue` L22, L90-94
- **问题**: 发送 `date_from`/`date_to`，后端不接受。筛选无效。
- **修复**: 后端增加日期筛选。

### #21 LogList 操作类型选项与后端不匹配
- **文件**: `src/views/log/LogList.vue` L6-20
- **问题**: 前端有 `sensitive_word`/`knowledge`（后端不存在），缺 `rotate_key`。
- **修复**: 移除不存在的选项，增加 `rotate_key: '密钥轮换'`。

### #22 LogList IP 字段后端不返回
- **文件**: `src/views/log/LogList.vue` L42
- **问题**: 表格有 IP 列，后端 AdminLog 无 ip 字段。始终为空。
- **修复**: 后端增加 ip 字段，或前端移除该列。

### #23 多个文件 catch 块为空，错误被静默吞没
- **文件**: UserList/RoomList/MessageList/FileList/SensitiveWords/LogList
- **问题**: 大量 `catch { }` 空块，API 失败时用户无反馈。
- **修复**: catch 中增加 `ElMessage.error(e?.response?.data?.message || '操作失败')`。

### #24 Login 响应缺少 token 时无反馈
- **文件**: `src/views/auth/Login.vue` L86-91
- **问题**: 后端返回成功但无 token 时，if 条件不成立，无任何提示。
- **修复**: 增加 else 分支显示错误。

### #25 Router 缺少 404 兜底路由
- **文件**: `src/router/index.ts` L3-24
- **问题**: 无 `/:pathMatch(.*)*` 路由，访问不存在路径显示空白。
- **修复**: 增加兜底路由重定向到 /dashboard。

### #26 ReportList 举报原因列显示英文
- **文件**: `src/views/report/ReportList.vue` L31
- **问题**: 用 `prop="reason"` 显示 `spam`，应用 `reason_display` 显示 `垃圾信息`。
- **修复**: `{{ row.reason_display || row.reason }}`。

### #27 ReportList 弹窗消息内容后端不返回
- **文件**: `src/views/report/ReportList.vue` L63-65
- **问题**: 读取 `message_content`，后端不返回。始终显示 "-"。
- **修复**: 后端增加消息内容字段。

---

## 低严重度 Bug（4个）

### #28 Dashboard uptime 显示原始秒数
- **文件**: `src/views/Dashboard.vue` L33
- **问题**: 显示 `3600` 而非 `1小时`。
- **修复**: 增加格式化函数。

### #29 ReportList 后端不执行实际处罚操作
- **文件**: `src/views/report/ReportList.vue` L67-75
- **问题**: 选择"禁言/封禁"后后端只更新 status，不执行实际处罚。UI 误导用户。
- **修复**: 后端根据 action 调用 mute/ban/delete API。

### #30 SensitiveWords 新增时 is_active 被后端忽略
- **文件**: `src/views/system/SensitiveWords.vue` L70-72
- **问题**: 前端发 is_active=false，后端始终设 True。
- **修复**: 后端读取并使用 is_active 参数。

### #31 Token 存储在 localStorage（安全）
- **文件**: `src/api/request.ts` L9
- **问题**: JWT 存 localStorage 可被 XSS 读取。
- **修复**: 高安全要求时改用 httpOnly cookie。

---

## 修复优先级建议

### 第一优先级（核心功能不可用）
1. #1 Dashboard 字段名
2. #2-#4 ReportList 状态枚举和字段
3. #5-#8 KnowledgeBase 导入和格式
4. #9-#12 Broadcast 全部功能
5. #13-#14 Config 数据结构
6. #15-#16 SensitiveWords API 格式
7. #17 MessageList 日期参数
8. #18 RoomList 最近消息

### 第二优先级（体验问题）
9. #19-#22 搜索/筛选后端支持
10. #23 catch 错误提示
11. #25 404 路由
12. #26 原因显示中文

### 第三优先级（优化）
13. #28 uptime 格式化
14. #29-#30 后端逻辑完善
15. #31 安全优化

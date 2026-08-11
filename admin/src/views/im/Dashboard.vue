<template>
  <div>
    <h2 class="page-title">数据仪表盘</h2>

    <el-row :gutter="20" class="stat-card-row">
      <el-col :xs="12" :sm="8" :md="6" :lg="4" v-for="card in cards" :key="card.key" class="stat-card-col">
        <el-card shadow="hover" class="stat-card" :body-style="{ padding: '20px' }">
          <el-statistic :title="card.label" :value="card.value">
            <template #prefix>
              <el-icon :size="22" :color="card.color"><component :is="card.icon" /></el-icon>
            </template>
          </el-statistic>
          <div class="stat-extra" v-if="card.suffix">{{ card.suffix }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top:20px;">
      <el-col :xs="24" :md="12">
        <el-card shadow="never">
          <template #header><span class="card-title">系统健康状态</span></template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="服务状态">
              <el-tag :type="health.status === 'healthy' ? 'success' : 'danger'" size="small">
                {{ health.status === 'healthy' ? '健康' : (health.status || '-') }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="数据库">{{ healthCheck('database') }}</el-descriptions-item>
            <el-descriptions-item label="Redis">{{ healthCheck('redis') }}</el-descriptions-item>
            <el-descriptions-item label="主业务系统">{{ healthCheck('main_system') }}</el-descriptions-item>
            <el-descriptions-item label="WebSocket 连接数">{{ health.checks?.websocket_connections ?? '-' }}</el-descriptions-item>
            <el-descriptions-item label="版本">{{ health.version || '-' }}</el-descriptions-item>
            <el-descriptions-item label="运行时长">{{ health.uptime ? formatUptime(health.uptime) : '-' }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>

      <el-col :xs="24" :md="12">
        <el-card shadow="never">
          <template #header>
            <div class="card-header-row">
              <span class="card-title">快捷入口</span>
            </div>
          </template>
          <div class="quick-grid">
            <div class="quick-item" v-for="q in quickLinks" :key="q.path" @click="router.push(q.path)">
              <el-icon :size="26" :color="q.color"><component :is="q.icon" /></el-icon>
              <span class="quick-label">{{ q.label }}</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import request from '@/api/im'

const router = useRouter()

const cards = ref([
  { key: 'online', label: '在线用户', value: 0, icon: 'User', color: '#67C23A' },
  { key: 'today_msgs', label: '今日消息量', value: 0, icon: 'ChatDotSquare', color: '#409EFF' },
  { key: 'active_rooms', label: '活跃会话', value: 0, icon: 'ChatLineRound', color: '#FF6B35' },
  { key: 'ai_sessions', label: 'AI 接待量', value: 0, icon: 'MagicStick', color: '#9C27B0' },
  { key: 'pending_reports', label: '举报待处理', value: 0, icon: 'Warning', color: '#F56C6C', suffix: '待处理' },
])

const health = reactive<any>({ status: '', checks: {}, version: '', uptime: '' })

const quickLinks = [
  { path: '/im/users', label: '用户管理', icon: 'User', color: '#409EFF' },
  { path: '/im/rooms', label: '会话管理', icon: 'ChatLineRound', color: '#FF6B35' },
  { path: '/im/messages', label: '消息管理', icon: 'ChatDotSquare', color: '#67C23A' },
  { path: '/im/reports', label: '举报处理', icon: 'Warning', color: '#F56C6C' },
  { path: '/im/knowledge', label: 'AI 知识库', icon: 'MagicStick', color: '#9C27B0' },
  { path: '/im/sensitive-words', label: '敏感词', icon: 'Filter', color: '#909399' },
  { path: '/im/logs', label: '操作日志', icon: 'List', color: '#009688' },
]

function healthCheck(key: string) {
  const v = health.checks?.[key]
  if (v === 'ok' || v === true) return '正常'
  if (v === 'error' || v === false) return '异常'
  return v ?? '-'
}
function formatUptime(seconds: any) {
  const s = Number(seconds)
  if (!s || isNaN(s)) return '-'
  const hours = Math.floor(s / 3600)
  const minutes = Math.floor((s % 3600) / 60)
  return `${hours}小时${minutes}分钟`
}

onMounted(async () => {
  try {
    const res: any = await request.get('/api/im/admin/dashboard/')
    const d = res || {}
    cards.value = [
      { key: 'online', label: '在线用户', value: d.online_count ?? 0, icon: 'User', color: '#67C23A' },
      { key: 'today_msgs', label: '今日消息量', value: d.today_message_count ?? 0, icon: 'ChatDotSquare', color: '#409EFF' },
      { key: 'active_rooms', label: '活跃会话', value: d.active_room_count ?? 0, icon: 'ChatLineRound', color: '#FF6B35' },
      { key: 'ai_sessions', label: 'AI 接待量', value: d.ai_serve_count ?? 0, icon: 'MagicStick', color: '#9C27B0' },
      { key: 'pending_reports', label: '举报待处理', value: d.pending_report_count ?? 0, icon: 'Warning', color: '#F56C6C', suffix: '待处理' },
    ]
    if (d.system_health) Object.assign(health, d.system_health)
  } catch { /* 接口未就绪时展示默认值 */ }

  // 单独拉取健康检查
  try {
    const h: any = await request.get('/api/im/health/')
    Object.assign(health, h)
  } catch { /* ignore */ }
})
</script>

<style scoped>
.page-title { font-size: 20px; font-weight: 600; color: #1A1A2E; margin-bottom: 18px; }
.stat-card-row { display: flex; flex-wrap: wrap; }
.stat-card-col { display: flex; }
.stat-card {
  flex: 1;
  margin-bottom: 16px;
  border-radius: 10px;
}
.stat-extra { margin-top: 6px; font-size: 12px; color: #F56C6C; }
.card-title { font-weight: 600; color: #1A1A2E; }
.card-header-row { display: flex; justify-content: space-between; align-items: center; }
.quick-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
.quick-item {
  display: flex; flex-direction: column; align-items: center; gap: 8px;
  padding: 18px 8px; border-radius: 10px; cursor: pointer;
  transition: background 0.2s; background: #F7F8FA;
}
.quick-item:hover { background: #EEF2FF; }
.quick-label { font-size: 13px; color: #555; }
</style>

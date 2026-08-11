<template>
  <div>
    <h2 class="page-title">会话管理</h2>

    <div class="search-bar">
      <el-input v-model="keyword" placeholder="搜索会话名称" style="width:220px;" clearable @clear="loadPage(1)" @keyup.enter="loadPage(1)" />
      <el-select v-model="type" placeholder="会话类型" style="width:140px;" clearable @change="loadPage(1)">
        <el-option label="单聊" value="private" />
        <el-option label="群聊" value="group" />
        <el-option label="系统" value="system" />
        <el-option label="AI" value="ai" />
      </el-select>
      <el-select v-model="isActive" placeholder="状态" style="width:130px;" clearable @change="loadPage(1)">
        <el-option label="活跃" :value="true" />
        <el-option label="已关闭" :value="false" />
      </el-select>
      <el-button type="primary" @click="loadPage(1)">搜索</el-button>
    </div>

    <el-table :data="rooms" border stripe v-loading="loading">
      <el-table-column prop="id" label="会话ID" width="120" show-overflow-tooltip  resizable/>
      <el-table-column label="名称" resizable>
        <template #default="{ row }">{{ row.name || typeLabel(row.type) }}</template>
      </el-table-column>
      <el-table-column prop="type" label="类型" width="90" resizable>
        <template #default="{ row }">
          <el-tag :type="typeTagType(row.type)" size="small">{{ typeLabel(row.type) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="成员数" width="80" resizable>
        <template #default="{ row }">{{ row.member_count ?? '-' }}</template>
      </el-table-column>
      <el-table-column label="关联业务" width="140" resizable>
        <template #default="{ row }">{{ row.related_type ? `${row.related_type} #${row.related_id}` : '-' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="90" resizable>
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '活跃' : '已关闭' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="170" resizable>
        <template #default="{ row }">{{ fmt(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="240" fixed="right" resizable>
        <template #default="{ row }">
          <el-button size="small" @click="viewDetail(row)">详情</el-button>
          <el-button size="small" type="warning" v-if="row.is_active" @click="closeRoom(row)">关闭</el-button>
          <el-button size="small" type="danger" v-if="row.type === 'group'" @click="dissolveRoom(row)">解散</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        layout="total, prev, pager, next, sizes"
        :page-sizes="[10, 20, 50]"
        @current-change="loadPage"
        @size-change="() => loadPage(1)"
      />
    </div>

    <!-- 详情抽屉 -->
    <el-drawer v-model="drawerVisible" title="会话详情" size="520px">
      <template v-if="detail">
        <el-descriptions :column="1" border size="small" style="margin-bottom:16px;">
          <el-descriptions-item label="会话ID">{{ detail.id }}</el-descriptions-item>
          <el-descriptions-item label="名称">{{ detail.name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="类型">{{ typeLabel(detail.type) }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ detail.is_active ? '活跃' : '已关闭' }}</el-descriptions-item>
          <el-descriptions-item label="关联业务">{{ detail.related_type ? `${detail.related_type} #${detail.related_id}` : '-' }}</el-descriptions-item>
        </el-descriptions>

        <el-tabs v-model="detailTab">
          <el-tab-pane label="成员列表" name="members">
            <el-table :data="detail.members || []" border size="small" max-height="360">
              <el-table-column prop="user_id" label="用户ID" width="120"  resizable/>
              <el-table-column prop="username" label="用户名"  resizable/>
              <el-table-column prop="role" label="角色" width="90" resizable>
                <template #default="{ row }">{{ roleLabel(row.role) }}</template>
              </el-table-column>
              <el-table-column label="禁言" width="70" resizable>
                <template #default="{ row }">{{ row.is_muted ? '是' : '否' }}</template>
              </el-table-column>
              <el-table-column label="未读" width="70" resizable>
                <template #default="{ row }">{{ row.unread_count ?? 0 }}</template>
              </el-table-column>
            </el-table>
          </el-tab-pane>
          <el-tab-pane label="最近消息" name="messages">
            <div class="msg-list">
              <div v-for="m in displayMessages" :key="m.id" class="msg-item">
                <div class="msg-meta">
                  <span class="msg-sender">{{ m.sender_name || m.sender_id }}</span>
                  <span class="msg-time">{{ fmt(m.created_at) }}</span>
                </div>
                <div class="msg-content">{{ msgPreview(m) }}</div>
              </div>
              <el-empty v-if="!displayMessages.length" description="暂无消息" />
            </div>
          </el-tab-pane>
        </el-tabs>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import request from '@/api/im'
import { ElMessage, ElMessageBox } from 'element-plus'

const rooms = ref<any[]>([])
const loading = ref(false)
const keyword = ref('')
const type = ref('')
const isActive = ref<boolean | ''>('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const drawerVisible = ref(false)
const detail = ref<any>(null)
const detailTab = ref('members')

function typeLabel(t: string) {
  return ({ private: '单聊', group: '群聊', system: '系统', ai: 'AI' } as any)[t] || t
}
function typeTagType(t: string) {
  return ({ private: '', group: 'success', system: 'info', ai: 'warning' } as any)[t] || ''
}
function roleLabel(r: string) {
  return ({ student: '学员', parent: '家长', teacher: '教师', admin: '管理员' } as any)[r] || r
}
function fmt(t: string) {
  return t ? t.replace('T', ' ').substring(0, 19) : '-'
}
function msgPreview(m: any) {
  if (m.msg_type === 'text' || m.type === 'text') return m.content
  if (m.msg_type === 'image' || m.type === 'image') return '[图片]'
  if (m.msg_type === 'file' || m.type === 'file') return '[文件]'
  if (m.msg_type === 'voice' || m.type === 'voice') return '[语音]'
  return m.content || `[${m.msg_type || m.type || '消息'}]`
}
const displayMessages = computed(() => {
  const d = detail.value
  if (d?.recent_messages?.length) return d.recent_messages
  if (d?.last_message) return [d.last_message]
  return []
})

async function loadPage(p: number) {
  page.value = p
  loading.value = true
  try {
    const res: any = await request.get('/api/im/admin/rooms/', {
      params: { page: p, page_size: pageSize.value, keyword: keyword.value, type: type.value, is_active: isActive.value },
    })
    rooms.value = res.results || res.items || []
    total.value = res.total || res.count || 0
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') {
      ElMessage.error(e?.response?.data?.message || '操作失败')
    }
  }
  loading.value = false
}

async function viewDetail(row: any) {
  drawerVisible.value = true
  detail.value = null
  try {
    const res: any = await request.get(`/api/im/admin/rooms/${row.id}/`)
    detail.value = res
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') {
      ElMessage.error(e?.response?.data?.message || '操作失败')
    }
  }
}

async function closeRoom(row: any) {
  try {
    await ElMessageBox.confirm(`确认关闭会话「${row.name || row.id}」？`, '关闭会话', { type: 'warning' })
    await request.post(`/api/im/admin/rooms/${row.id}/close/`)
    row.is_active = false
    ElMessage.success('会话已关闭')
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') {
      ElMessage.error(e?.response?.data?.message || '操作失败')
    }
  }
}
async function dissolveRoom(row: any) {
  try {
    await ElMessageBox.confirm(`确认解散群组「${row.name || row.id}」？此操作不可恢复`, '解散群组', { type: 'error' })
    await request.delete(`/api/im/admin/rooms/${row.id}/dissolve/`)
    ElMessage.success('群组已解散')
    loadPage(page.value)
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') {
      ElMessage.error(e?.response?.data?.message || '操作失败')
    }
  }
}

onMounted(() => loadPage(1))
</script>

<style scoped>
.page-title { font-size: 20px; font-weight: 600; color: #1A1A2E; margin-bottom: 16px; }
.search-bar { display: flex; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.pagination { display: flex; justify-content: flex-end; margin-top: 16px; }
.msg-list { display: flex; flex-direction: column; gap: 12px; }
.msg-item { padding: 10px 12px; background: #F7F8FA; border-radius: 8px; }
.msg-meta { display: flex; justify-content: space-between; margin-bottom: 6px; }
.msg-sender { font-weight: 600; color: #1A1A2E; font-size: 13px; }
.msg-time { color: #999; font-size: 12px; }
.msg-content { font-size: 14px; color: #333; word-break: break-all; }
</style>

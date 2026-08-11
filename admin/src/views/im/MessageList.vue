<template>
  <div>
    <h2 class="page-title">消息管理</h2>

    <!-- 会话列表 -->
    <div v-if="!selectedRoom">
      <div class="search-bar">
        <el-input v-model="keyword" placeholder="搜索消息内容" style="width:200px;" clearable @clear="loadRooms(1)" @keyup.enter="loadRooms(1)" />
        <el-input v-model="userId" placeholder="用户ID" style="width:160px;" clearable @clear="loadRooms(1)" @keyup.enter="loadRooms(1)" />
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          style="width:260px;"
          @change="loadRooms(1)"
        />
        <el-button type="primary" @click="loadRooms(1)">搜索</el-button>
      </div>

      <el-table :data="rooms" border stripe v-loading="loading">
        <el-table-column label="会话成员" min-width="240" resizable>
          <template #default="{ row }">
            <div class="room-members">
              <div v-for="m in row.members" :key="m.user_id" class="member-item">
                <el-avatar :size="32" :src="m.avatar || ''">{{ m.username?.[0] || '?' }}</el-avatar>
                <div class="member-info">
                  <div class="member-name">{{ m.username || m.user_id }}</div>
                  <el-tag v-if="m.role" size="small" :type="roleTagType(m.role)">{{ roleLabel(m.role) }}</el-tag>
                </div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="msg_count" label="消息数" width="90"  resizable/>
        <el-table-column label="最后消息" min-width="200" show-overflow-tooltip resizable>
          <template #default="{ row }">
            <div v-if="row.last_message">
              <el-tag size="small" :type="msgTagType(row.last_message.msg_type)">{{ msgTypeLabel(row.last_message.msg_type) }}</el-tag>
              <span style="margin-left:8px;">{{ contentPreview(row.last_message) }}</span>
            </div>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="最后发送时间" width="170" resizable>
          <template #default="{ row }">{{ fmt(row.last_message_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right" resizable>
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="viewRoom(row)">查看</el-button>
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
          @current-change="loadRooms"
          @size-change="() => loadRooms(1)"
        />
      </div>
    </div>

    <!-- 会话详情 -->
    <div v-else>
      <div class="detail-header">
        <el-button @click="selectedRoom = null">← 返回会话列表</el-button>
        <h3 class="detail-title">{{ roomTitle }}</h3>
      </div>

      <div class="search-bar">
        <el-input v-model="msgKeyword" placeholder="搜索消息内容" style="width:200px;" clearable @clear="loadMessages(1)" @keyup.enter="loadMessages(1)" />
        <el-button type="primary" @click="loadMessages(1)">搜索</el-button>
      </div>

      <el-table :data="messages" border stripe v-loading="msgLoading">
        <el-table-column label="发送者" width="160" resizable>
          <template #default="{ row }">
            <div>{{ row.sender_name || row.sender_id }}</div>
            <el-tag size="small" :type="roleTagType(row.sender_role)">{{ roleLabel(row.sender_role) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="接收者" width="160" resizable>
          <template #default="{ row }">
            <div>{{ row.receiver_name || row.receiver_id || '-' }}</div>
            <el-tag v-if="row.receiver_role" size="small" :type="roleTagType(row.receiver_role)">{{ roleLabel(row.receiver_role) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="90" resizable>
          <template #default="{ row }">
            <el-tag :type="msgTagType(row.msg_type)" size="small">{{ msgTypeLabel(row.msg_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="内容" min-width="280" resizable>
          <template #default="{ row }">
            <!-- 图片 -->
            <div v-if="isType(row, 'image')" class="msg-thumb">
              <el-image :src="row.content" :preview-src-list="[row.content]" fit="cover" style="width:60px;height:60px;border-radius:6px;cursor:pointer;" hide-on-click-modal />
            </div>
            <!-- 视频 -->
            <div v-else-if="isType(row, 'video')" class="msg-thumb">
              <el-icon :size="20" color="#F56C6C"><VideoPlay /></el-icon>
              <span class="msg-link" @click="openPreview(row)">[点击播放视频]</span>
            </div>
            <!-- 语音 -->
            <div v-else-if="isType(row, 'audio')" class="msg-thumb">
              <el-icon :size="20" color="#409EFF"><Microphone /></el-icon>
              <span class="msg-link" @click="openPreview(row)">[点击播放语音]</span>
            </div>
            <!-- 文件 -->
            <div v-else-if="isType(row, 'file')" class="msg-file">
              <el-icon :size="20" color="#E6A23C"><Document /></el-icon>
              <span class="msg-link" @click="openPreview(row)">{{ fileName(row.content) || '下载文件' }}</span>
            </div>
            <!-- 文字/系统/其他 -->
            <span v-else class="msg-text">{{ row.content || '' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="发送时间" width="170" resizable>
          <template #default="{ row }">{{ fmt(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right" resizable>
          <template #default="{ row }">
            <el-button size="small" type="danger" @click="delMsg(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination">
        <el-pagination
          v-model:current-page="msgPage"
          v-model:page-size="msgPageSize"
          :total="msgTotal"
          layout="total, prev, pager, next, sizes"
          :page-sizes="[10, 20, 50]"
          @current-change="loadMessages"
          @size-change="() => loadMessages(1)"
        />
      </div>
    </div>

    <!-- 消息预览弹窗 -->
    <el-dialog v-model="previewVisible" :title="previewTitle" width="80%" top="5vh">
      <div style="text-align:center;">
        <img v-if="previewType === 'image'" :src="previewUrl" style="max-width:100%;max-height:70vh;" />
        <video v-else-if="previewType === 'video'" :src="previewUrl" controls style="max-width:100%;max-height:70vh;" />
        <div v-else-if="previewType === 'audio'" style="padding:40px 0;">
          <el-icon :size="64" color="#409EFF"><Microphone /></el-icon>
          <audio :src="previewUrl" controls style="margin-top:16px;" />
        </div>
        <div v-else style="padding:40px 0;">
          <el-icon :size="64" color="#909399"><Document /></el-icon>
          <p style="margin:16px 0;color:#606266;">此文件类型不支持在线预览</p>
          <el-button type="primary" @click="downloadFile(previewUrl)">下载文件</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import request from '@/api/im'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Document, Microphone, VideoPlay } from '@element-plus/icons-vue'

const rooms = ref<any[]>([])
const loading = ref(false)
const keyword = ref('')
const userId = ref('')
const dateRange = ref<[string, string] | null>(null)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const selectedRoom = ref<any>(null)
const messages = ref<any[]>([])
const msgLoading = ref(false)
const msgKeyword = ref('')
const msgPage = ref(1)
const msgPageSize = ref(20)
const msgTotal = ref(0)

const previewVisible = ref(false)
const previewUrl = ref('')
const previewTitle = ref('')
const previewType = ref('')

const roomTitle = computed(() => {
  if (!selectedRoom.value) return ''
  const names = selectedRoom.value.members?.map((m: any) => m.username || m.user_id).join('、')
  return names ? `${names} 的聊天记录` : '聊天记录'
})

function msgTypeLabel(t: string) {
  return ({ text: '文字', image: '图片', file: '文件', audio: '语音', video: '视频', system: '系统' } as any)[t] || t
}
function msgTagType(t: string) {
  return ({ text: '', image: 'success', file: 'warning', audio: 'info', video: 'danger', system: 'info' } as any)[t] || ''
}
function senderTypeLabel(t: string) {
  return ({ user: '用户', ai: 'AI', system: '系统', admin: '管理员' } as any)[t] || t
}
function roleLabel(r: string) {
  return ({ student: '学生', teacher: '老师', parent: '家长', admin: '管理员' } as any)[r] || r || '用户'
}
function roleTagType(r: string) {
  return ({ student: '', teacher: 'warning', parent: 'success', admin: 'danger' } as any)[r] || 'info'
}
function fmt(t: string) {
  return t ? t.replace('T', ' ').substring(0, 19) : '-'
}
function isType(row: any, t: string) {
  return (row.msg_type || row.type) === t
}
function fileName(url: string) {
  if (!url) return ''
  return decodeURIComponent(url.split('/').pop()?.split('?')[0] || '')
}
function contentPreview(row: any) {
  const t = row.msg_type || row.type
  if (t === 'image') return '[图片]'
  if (t === 'file') return `[文件] ${fileName(row.content)}`
  if (t === 'audio') return '[语音]'
  if (t === 'video') return '[视频]'
  return row.content || ''
}

function openPreview(row: any) {
  previewUrl.value = row.content
  previewType.value = row.msg_type || row.type
  previewTitle.value = fileName(row.content) || '消息预览'
  previewVisible.value = true
}

function downloadFile(url: string) {
  const a = document.createElement('a')
  a.href = url
  a.download = ''
  a.click()
}

async function loadRooms(p: number) {
  page.value = p
  loading.value = true
  try {
    const params: any = {
      page: p,
      page_size: pageSize.value,
      keyword: keyword.value,
      user_id: userId.value,
    }
    if (dateRange.value && dateRange.value.length === 2) {
      params.start_date = dateRange.value[0]
      params.end_date = dateRange.value[1]
    }
    const res: any = await request.get('/api/im/admin/messages/', { params })
    rooms.value = res.results || res.items || []
    total.value = res.total || res.count || 0
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') {
      ElMessage.error(e?.response?.data?.message || '操作失败')
    }
  }
  loading.value = false
}

function viewRoom(row: any) {
  selectedRoom.value = row
  msgKeyword.value = ''
  loadMessages(1)
}

async function loadMessages(p: number) {
  if (!selectedRoom.value) return
  msgPage.value = p
  msgLoading.value = true
  try {
    const params: any = {
      room_id: selectedRoom.value.id,
      page: p,
      page_size: msgPageSize.value,
      keyword: msgKeyword.value,
    }
    const res: any = await request.get('/api/im/admin/messages/', { params })
    messages.value = res.results || res.items || []
    msgTotal.value = res.total || res.count || 0
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') {
      ElMessage.error(e?.response?.data?.message || '操作失败')
    }
  }
  msgLoading.value = false
}

async function delMsg(row: any) {
  try {
    await ElMessageBox.confirm('确认删除该消息？删除后不可恢复', '删除消息', { type: 'error' })
    await request.delete(`/api/im/admin/messages/${row.id}/`)
    ElMessage.success('消息已删除')
    loadMessages(msgPage.value)
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') {
      ElMessage.error(e?.response?.data?.message || '操作失败')
    }
  }
}

onMounted(() => loadRooms(1))
</script>

<style scoped>
.page-title { font-size: 20px; font-weight: 600; color: #1A1A2E; margin-bottom: 16px; }
.search-bar { display: flex; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.pagination { display: flex; justify-content: flex-end; margin-top: 16px; }
.msg-thumb { display: flex; align-items: center; }
.msg-file { display: flex; align-items: center; gap: 6px; }
.msg-text { white-space: pre-wrap; word-break: break-all; }
.detail-header { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
.detail-title { margin: 0; font-size: 16px; font-weight: 600; }
.room-members { display: flex; flex-direction: column; gap: 8px; }
.member-item { display: flex; align-items: center; gap: 8px; }
.member-info { display: flex; flex-direction: column; }
.member-name { font-weight: 500; }
.msg-link { color: #409EFF; cursor: pointer; text-decoration: underline; word-break: break-all; }
</style>

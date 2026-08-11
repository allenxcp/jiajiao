<template>
  <div class="announce-page">
    <div class="page-header">
      <h2>公告管理</h2>
      <el-button type="primary" @click="openNew">+ 发布公告</el-button>
    </div>

    <div v-if="!items.length && !loading" class="empty-hint">暂无公告，点击上方按钮发布第一条</div>

    <div class="accordion-list">
      <div
        v-for="(item, idx) in items"
        :key="item.id"
        :class="['accordion-item', { expanded: expandedId === item.id }]"
      >
        <!-- 标题栏 -->
        <div class="accordion-header" @click="toggle(item)">
          <div class="header-left">
            <span class="expand-arrow" :class="{ open: expandedId === item.id }">▼</span>
            <span class="header-title">{{ item.title }}</span>
          </div>
          <div class="header-right">
            <el-tag :type="statusType(item.status)" size="small" class="status-tag">
              {{ statusLabel(item.status) }}
            </el-tag>
            <span class="header-time">{{ formatTime(item.created_at) }}</span>
            <el-button size="small" @click.stop="edit(item)" :disabled="item.status !== 'draft'">编辑</el-button>
            <el-button size="small" type="warning" @click.stop="push(item)" :disabled="item.status !== 'draft'">推送</el-button>
            <el-button size="small" type="primary" @click.stop="revoke(item)" v-if="item.status === 'pushed'">撤销</el-button>
            <el-button size="small" type="danger" @click.stop="del(item)">删除</el-button>
          </div>
        </div>

        <!-- 展开详情 -->
        <transition name="accordion-slide">
          <div v-if="expandedId === item.id" class="accordion-body">
            <div class="detail-grid">
              <div class="detail-section full-width">
                <div class="section-label">公告内容</div>
                <div class="section-content announcement-text">{{ item.content || '暂无内容' }}</div>
              </div>

              <div class="detail-section">
                <div class="section-label">推送范围</div>
                <div class="section-content">
                  <el-tag size="small">{{ {all:'全站用户',student:'学生/家长',teacher:'仅教师',specific:'指定个人'}[item.target_role] }}</el-tag>
                  <span v-if="item.target_role==='specific'" style="font-size:12px;color:#888;">({{ item.target_user_ids?.length || 0 }}人)</span>
                </div>
              </div>

              <div class="detail-section">
                <div class="section-label">当前状态</div>
                <div class="section-content">
                  <el-tag :type="statusType(item.status)" size="small">{{ statusLabel(item.status) }}</el-tag>
                </div>
              </div>

              <div class="detail-section">
                <div class="section-label">发布时间</div>
                <div class="section-content time-text">{{ formatTime(item.created_at) }}</div>
              </div>

              <div class="detail-section" v-if="item.status === 'pushed'">
                <div class="section-label">推送时间</div>
                <div class="section-content time-text">{{ formatTime(item.pushed_at) }}</div>
              </div>

              <div class="detail-section" v-if="item.status === 'pushed'">
                <div class="section-label">推送统计</div>
                <div class="section-content">
                  <span class="stat-good">✅ 成功 {{ item.sent_count }} 人</span>
                  <span class="stat-bad" v-if="item.failed_count">❌ 失败 {{ item.failed_count }} 人</span>
                  <el-button size="small" style="margin-left:16px;" @click.stop="loadReceipts(item)">详情</el-button>
                </div>
              </div>

              <div class="detail-section" v-if="item.status === 'revoked'">
                <div class="section-label">撤销时间</div>
                <div class="section-content time-text">{{ formatTime(item.pushed_at) }}</div>
              </div>
            </div>

            <!-- 回执详情 -->
            <transition name="receipt-slide">
              <div v-if="item._showReceipts" class="receipt-panel">
                <div class="receipt-header">
                  <span class="receipt-title">阅读回执</span>
                  <span class="receipt-summary">已读 {{ receiptData.read_count }} / 共 {{ receiptData.total_count }} 人</span>
                  <el-button size="small" text @click="item._showReceipts = false">✕</el-button>
                </div>
                <div class="receipt-list" v-if="receiptData.results">
                  <div v-for="r in receiptData.results" :key="r.id" class="receipt-row" :class="{read: r.is_read}">
                    <span class="receipt-dot" :style="{background: r.is_read ? '#27AE60' : '#ddd'}"></span>
                    <span class="receipt-user">{{ r.real_name || r.username }}</span>
                    <span class="receipt-role">
                      <el-tag size="small" :type="r.role==='teacher'?'success':'info'">{{ {teacher:'教师',student:'学生',parent:'家长'}[r.role] }}</el-tag>
                    </span>
                    <span class="receipt-status">{{ r.is_read ? '已读' : '未读' }}</span>
                    <span class="receipt-time" v-if="r.read_at">{{ r.read_at.replace('T',' ').substring(0,19) }}</span>
                  </div>
                </div>
              </div>
            </transition>
          </div>
        </transition>
      </div>
    </div>

    <div class="pagination-wrap" v-if="total > pageSize">
      <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
        layout="total,prev,pager,next,sizes" :page-sizes="[10,20,50]" @current-change="loadData" @size-change="() => loadData(1)" />
    </div>

    <!-- 发布/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editingId?'编辑公告':'发布公告'" width="560px">
      <el-form label-width="80px">
        <el-form-item label="标题"><el-input v-model="form.title" placeholder="请输入公告标题" /></el-form-item>
        <el-form-item label="内容"><el-input v-model="form.content" type="textarea" :rows="5" placeholder="请输入公告内容" /></el-form-item>
        <el-form-item label="推送范围">
          <el-select v-model="form.target_role" style="width:100%;" @change="onTargetChange">
            <el-option label="全站用户" value="all" />
            <el-option label="学生/家长" value="student" />
            <el-option label="仅教师" value="teacher" />
            <el-option label="具体个人" value="specific" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.target_role === 'specific'" label="选择用户">
          <div>
            <el-button size="small" @click="openUserPicker">选择用户</el-button>
            <div v-if="selectedUsers.length" style="margin-top:8px;display:flex;flex-wrap:wrap;gap:6px;">
              <el-tag
                v-for="u in selectedUsers"
                :key="u.id"
                closable
                size="small"
                @close="removeUser(u)"
              >{{ u.real_name || u.username }}</el-tag>
            </div>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="save">{{ editingId?'保存':'发布' }}</el-button>
      </template>
    </el-dialog>

    <!-- 用户选择弹窗 -->
    <el-dialog v-model="userPickerVisible" title="选择推送用户" width="600px">
      <div style="margin-bottom:12px;">
        <el-input v-model="userKeyword" placeholder="搜索用户名" clearable @input="searchUsers" style="width:240px;" />
      </div>
      <el-table :data="allUsers" border @selection-change="onUserSelect" ref="userTable" max-height="400">
        <el-table-column type="selection" width="50"  resizable/>
        <el-table-column prop="real_name" label="姓名" width="100"  resizable/>
        <el-table-column prop="phone" label="手机号" width="140"  resizable/>
        <el-table-column prop="role" label="角色" width="80" resizable>
          <template #default="{ row }">
            <el-tag size="small">{{ {student:'学生',teacher:'教师',parent:'家长',admin:'管理员'}[row.role] }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="userPickerVisible=false">确定</el-button>
      </template>
    </el-dialog>

    <!-- 推送结果弹窗 -->
    <el-dialog v-model="pushVisible" title="推送结果" width="420px">
      <div class="push-result">
        <div class="push-icon">{{ pushResult.sent_count > 0 ? '✅' : '❌' }}</div>
        <p class="push-title">推送完成</p>
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="成功">{{ pushResult.sent_count }} 人</el-descriptions-item>
          <el-descriptions-item label="失败">{{ pushResult.failed_count || 0 }} 人</el-descriptions-item>
          <el-descriptions-item label="推送时间" :span="2">{{ formatTime(pushResult.pushed_at) }}</el-descriptions-item>
        </el-descriptions>
      </div>
      <template #footer>
        <el-button type="primary" @click="pushVisible=false">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import request from '@/api/request'
import { ElMessage, ElMessageBox } from 'element-plus'

const items = ref<any[]>([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const expandedId = ref<number | null>(null)

const dialogVisible = ref(false)
const editingId = ref<number | null>(null)
const form = reactive({ title: '', content: '', target_role: 'all', target_user_ids: [] as number[] })

const pushVisible = ref(false)
const pushResult = ref({ sent_count: 0, failed_count: 0, pushed_at: '' })
const receiptData = ref<any>({ results: [], read_count: 0, total_count: 0 })

const userPickerVisible = ref(false)
const allUsers = ref<any[]>([])
const userKeyword = ref('')
const userTable = ref()
const selectedUsers = ref<any[]>([])

function statusType(s: string) {
  return { pushed: 'success', revoked: 'info', draft: 'warning' }[s] || 'info'
}
function statusLabel(s: string) {
  return { draft: '编辑', pushed: '已推送', revoked: '已撤销' }[s] || s
}
function formatTime(t: string) {
  if (!t) return '-'
  return t.replace('T', ' ').substring(0, 19)
}

function toggle(item: any) {
  expandedId.value = expandedId.value === item.id ? null : item.id
}

async function loadData(p = page.value) {
  page.value = p
  loading.value = true
  try {
    const res = await request.get('/admin/announcements/', { params: { page: p, page_size: pageSize.value } })
    items.value = res.results || []
    total.value = res.total || 0
  } catch {}
  loading.value = false
}

function openNew() {
  editingId.value = null
  form.title = ''
  form.content = ''
  form.target_role = 'all'
  form.target_user_ids = []
  dialogVisible.value = true
}
function onTargetChange(val: string) {
  if (val !== 'specific') form.target_user_ids = []
}
async function openUserPicker() {
  userPickerVisible.value = true
  await searchUsers()
}
async function searchUsers() {
  try {
    const res = await request.get('/admin/users/', { params: { keyword: userKeyword.value, page_size: 100 } })
    allUsers.value = res.results || []
  } catch {}
}
function onUserSelect(rows: any[]) {
  selectedUsers.value = rows
  form.target_user_ids = rows.map(r => r.id)
}
function removeUser(user: any) {
  selectedUsers.value = selectedUsers.value.filter(u => u.id !== user.id)
  form.target_user_ids = selectedUsers.value.map(u => u.id)
}

async function edit(row: any) {
  try {
    const r = await request.get(`/admin/announcements/${row.id}/`)
    Object.assign(form, r)
    form.target_user_ids = r.target_user_ids || []
    if (r.target_user_ids?.length) {
      // 恢复已选用户列表
      const res = await request.get('/admin/users/', { params: { page_size: 500 } })
      selectedUsers.value = (res.results || []).filter((u: any) => r.target_user_ids.includes(u.id))
    } else {
      selectedUsers.value = []
    }
    editingId.value = row.id
    dialogVisible.value = true
  } catch {}
}

async function save() {
  if (!form.title || !form.content) { ElMessage.warning('请填写标题和内容'); return }
  try {
    if (editingId.value) { await request.put(`/admin/announcements/${editingId.value}/`, form); ElMessage.success('已更新') }
    else { await request.post('/admin/announcements/', form); ElMessage.success('已发布') }
    dialogVisible.value = false
    loadData()
  } catch (e: any) { ElMessage.error(e?.response?.data?.message || '操作失败') }
}

async function push(row: any) {
  try {
    await ElMessageBox.confirm('确认推送此公告给目标用户？', '确认推送', { confirmButtonText: '确定', cancelButtonText: '取消' })
    const res: any = await request.post(`/admin/announcements/${row.id}/push/`)
    pushResult.value = { sent_count: res.sent_count || 0, failed_count: res.failed_count || 0, pushed_at: res.pushed_at || '' }
    pushVisible.value = true
    loadData()
  } catch {}
}

async function revoke(row: any) {
  try {
    await ElMessageBox.confirm('确认撤销此推送？将删除已发送的通知', '确认撤销', { confirmButtonText: '确定', cancelButtonText: '取消' })
    await request.delete(`/admin/announcements/${row.id}/push/`)
    ElMessage.success('推送已撤销')
    loadData()
  } catch {}
}

async function del(row: any) {
  try {
    await ElMessageBox.confirm('确认删除？', '确认', { confirmButtonText: '确定', cancelButtonText: '取消' })
    await request.delete(`/admin/announcements/${row.id}/`)
    expandedId.value = null
    ElMessage.success('已删除')
    loadData()
  } catch {}
}

async function loadReceipts(row: any) {
  const wasShown = row._showReceipts
  // 清除所有其他行的回执
  items.value.forEach(i => i._showReceipts = false)
  if (!wasShown) {
    // 每次展开都重新获取已读状态
    try {
      const res: any = await request.get(`/admin/announcements/${row.id}/receipts/`)
      receiptData.value = res
    } catch {}
    row._showReceipts = true
  } else {
    receiptData.value = { results: [], read_count: 0, total_count: 0 }
  }
}

onMounted(() => loadData())
</script>

<style scoped>
.announce-page { max-width: 900px; margin: 0 auto; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.page-header h2 { margin: 0; font-size: 20px; }

.empty-hint { text-align: center; color: #bbb; padding: 80px 0; font-size: 15px; }

/* Accordion */
.accordion-list { display: flex; flex-direction: column; gap: 10px; }
.accordion-item {
  background: #fff;
  border-radius: 10px;
  border: 1px solid #e8e8e8;
  overflow: hidden;
  transition: box-shadow 0.3s, border-color 0.3s;
}
.accordion-item:hover { border-color: #d0d0d0; }
.accordion-item.expanded {
  border-color: #1890FF;
  box-shadow: 0 2px 12px rgba(24, 144, 255, 0.12);
}

/* Header */
.accordion-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 20px;
  cursor: pointer;
  user-select: none;
  transition: background 0.25s;
}
.accordion-header:hover { background: #f9fbff; }
.expanded .accordion-header { background: #f0f7ff; }
.header-left { display: flex; align-items: center; gap: 12px; flex: 1; min-width: 0; }
.header-title {
  font-size: 15px;
  font-weight: 600;
  color: #1a1a2e;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.expanded .header-title { color: #1890FF; }

.expand-arrow {
  font-size: 11px;
  color: #bbb;
  transition: transform 0.35s cubic-bezier(0.4, 0, 0.2, 1);
  flex-shrink: 0;
}
.expand-arrow.open { transform: rotate(180deg); color: #1890FF; }

.header-right { display: flex; align-items: center; gap: 14px; flex-shrink: 0; }
.header-time { color: #999; font-size: 13px; white-space: nowrap; }

/* Body */
.accordion-body {
  padding: 0 20px 20px;
  border-top: 1px solid #f0f0f0;
}

.detail-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  padding: 16px 0;
}
.detail-section.full-width { grid-column: 1 / -1; }
.section-label { font-size: 12px; color: #999; margin-bottom: 6px; letter-spacing: 0.5px; text-transform: uppercase; }
.section-content { font-size: 14px; color: #333; }
.announcement-text { line-height: 1.8; color: #555; padding: 12px; background: #fafafa; border-radius: 6px; white-space: pre-wrap; }
.time-text { font-family: 'SF Mono', 'Menlo', monospace; font-size: 13px; color: #555; }
.stat-good { color: #27AE60; margin-right: 12px; }
.stat-bad { color: #F56C6C; }

.receipt-panel {
  margin-top: 12px;
  border: 1px solid #e8e8e8;
  border-radius: 8px;
  overflow: hidden;
}
.receipt-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  background: #f9f9f9;
  border-bottom: 1px solid #eee;
}
.receipt-title { font-weight: 600; font-size: 13px; }
.receipt-summary { font-size: 12px; color: #888; flex: 1; margin-left: 12px; }
.receipt-list { max-height: 220px; overflow-y: auto; }
.receipt-row { display: flex; align-items: center; gap: 10px; padding: 8px 14px; border-bottom: 1px solid #f5f5f5; font-size: 13px; transition: background 0.2s; }
.receipt-row:hover { background: #f5f5f5; }
.receipt-row:last-child { border-bottom: none; }
.receipt-row.read { background: #f9fdf9; }
.receipt-dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; }
.receipt-user { flex: 1; font-weight: 500; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.receipt-status { color: #888; width: 36px; font-size: 12px; }
.receipt-row.read .receipt-status { color: #27AE60; }
.receipt-time { color: #bbb; font-size: 12px; white-space: nowrap; }

.receipt-slide-enter-active {
  transition: all 0.35s cubic-bezier(0.4, 0, 0.2, 1);
}
.receipt-slide-leave-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 1, 1);
}
.receipt-slide-enter-from,
.receipt-slide-leave-to {
  opacity: 0;
  max-height: 0;
}

/* Transition */
.accordion-slide-enter-active {
  animation: slideDown 0.35s cubic-bezier(0.4, 0, 0.2, 1);
}
.accordion-slide-leave-active {
  animation: slideUp 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}
@keyframes slideDown {
  from { opacity: 0; max-height: 0; transform: translateY(-10px); }
  to { opacity: 1; max-height: 500px; transform: translateY(0); }
}
@keyframes slideUp {
  from { opacity: 1; max-height: 500px; transform: translateY(0); }
  to { opacity: 0; max-height: 0; transform: translateY(-10px); }
}

.push-result { text-align: center; padding: 10px 0; }
.push-icon { font-size: 40px; margin-bottom: 8px; }
.push-title { font-size: 16px; font-weight: 600; margin: 0 0 16px; }

.pagination-wrap { display: flex; justify-content: flex-end; margin-top: 20px; }

@media (max-width: 640px) {
  .accordion-header { padding: 12px 14px; }
  .header-time { display: none; }
  .detail-grid { grid-template-columns: 1fr; }
  .accordion-body { padding: 0 14px 14px; }
}
</style>

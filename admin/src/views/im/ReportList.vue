<template>
  <div>
    <h2 class="page-title">举报处理</h2>

    <div class="search-bar">
      <el-select v-model="status" placeholder="处理状态" style="width:140px;" clearable @change="loadPage(1)">
        <el-option label="待处理" value="pending" />
        <el-option label="已忽略" value="ignored" />
        <el-option label="已警告" value="warned" />
        <el-option label="已禁言" value="muted" />
        <el-option label="已封禁" value="banned" />
        <el-option label="已删除" value="deleted" />
      </el-select>
      <el-button type="primary" @click="loadPage(1)">搜索</el-button>
    </div>

    <el-table :data="reports" border stripe v-loading="loading">
      <el-table-column prop="id" label="举报ID" width="110" show-overflow-tooltip  resizable/>
      <el-table-column label="被举报消息" min-width="220" resizable>
        <template #default="{ row }">
          <div class="msg-cell">
            <div class="msg-text">{{ row.message_content || '-' }}</div>
            <div class="msg-sub">消息ID: {{ row.message_id || '-' }}</div>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="被举报人" width="140" resizable>
        <template #default="{ row }">{{ row.reported_user_name || row.sender_name || '-' }}</template>
      </el-table-column>
      <el-table-column label="举报人" width="140" resizable>
        <template #default="{ row }">{{ row.reporter_name || row.reporter_id || '-' }}</template>
      </el-table-column>
      <el-table-column label="举报原因" min-width="150" show-overflow-tooltip resizable>
        <template #default="{ row }">{{ row.reason_display || row.reason }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100" resizable>
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="举报时间" width="170" resizable>
        <template #default="{ row }">{{ fmt(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="130" fixed="right" resizable>
        <template #default="{ row }">
          <el-button size="small" type="primary" v-if="row.status === 'pending'" @click="openHandle(row)">处理</el-button>
          <el-button size="small" v-else @click="openHandle(row)">查看</el-button>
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

    <!-- 处理弹窗 -->
    <el-dialog v-model="dialogVisible" title="处理举报" width="700px">
      <el-descriptions :column="1" border size="small" style="margin-bottom:16px;">
        <el-descriptions-item label="举报原因">{{ current?.reason_display || current?.reason || '-' }}</el-descriptions-item>
        <el-descriptions-item label="补充说明">{{ current?.description || '-' }}</el-descriptions-item>
        <el-descriptions-item label="消息类型">{{ current?.message_msg_type || '-' }}</el-descriptions-item>
        <el-descriptions-item label="被举报人">{{ current?.reported_user_name || current?.message_sender_id || '-' }}</el-descriptions-item>
        <el-descriptions-item label="举报人">{{ current?.reporter_name || current?.reporter_id || '-' }}</el-descriptions-item>
      </el-descriptions>

      <div style="margin-bottom:16px;">
        <h4 style="margin-bottom:8px;">消息上下文</h4>
        <div class="context-container">
          <div v-if="current?.message_context && current.message_context.length > 0">
            <div v-for="(msg, index) in current.message_context" :key="msg.id" :class="['context-item', { 'is-target': msg.is_target }]">
              <div class="context-header">
                <span class="context-sender">{{ msg.sender_name || msg.sender_id || '未知' }}</span>
                <span class="context-time">{{ fmt(msg.created_at) }}</span>
                <span v-if="msg.is_target" class="context-tag">被举报消息</span>
              </div>
              <div class="context-content">{{ msg.content || '-' }}</div>
            </div>
          </div>
          <div v-else style="color:#999; text-align:center; padding:20px;">暂无上下文记录</div>
        </div>
      </div>

      <el-form label-width="90px">
        <el-form-item label="处理方式">
          <el-select v-model="handleForm.action" style="width:100%;" :disabled="current?.status !== 'pending'">
            <el-option label="忽略" value="ignore" />
            <el-option label="警告" value="warn" />
            <el-option label="禁言" value="mute" />
            <el-option label="封禁" value="ban" />
            <el-option label="删除消息" value="delete" />
          </el-select>
        </el-form-item>
        <el-form-item label="处理备注">
          <el-input v-model="handleForm.remark" type="textarea" :rows="3" placeholder="处理说明" :disabled="current?.status !== 'pending'" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="submit" :loading="submitting" :disabled="current?.status !== 'pending'">提交处理</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import request from '@/api/im'
import { ElMessage } from 'element-plus'

const reports = ref<any[]>([])
const loading = ref(false)
const status = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const dialogVisible = ref(false)
const submitting = ref(false)
const current = ref<any>(null)
const handleForm = reactive({ action: 'ignore', remark: '' })

function statusLabel(s: string) {
  return ({ pending: '待处理', ignored: '已忽略', warned: '已警告', muted: '已禁言', banned: '已封禁', deleted: '已删除' } as any)[s] || s
}
function statusTagType(s: string) {
  return ({ pending: 'warning', ignored: 'info', warned: 'warning', muted: 'danger', banned: 'danger', deleted: 'info' } as any)[s] || ''
}
function fmt(t: string) {
  return t ? t.replace('T', ' ').substring(0, 19) : '-'
}

async function loadPage(p: number) {
  page.value = p
  loading.value = true
  try {
    const res: any = await request.get('/api/im/admin/reports/', {
      params: { page: p, page_size: pageSize.value, status: status.value },
    })
    reports.value = res.results || res.items || []
    total.value = res.total || res.count || 0
  } catch { }
  loading.value = false
}

function openHandle(row: any) {
  current.value = row
  handleForm.action = 'ignore'
  handleForm.remark = ''
  dialogVisible.value = true
}

async function submit() {
  if (!current.value) return
  submitting.value = true
  const actionToStatus: any = { ignore: 'ignored', warn: 'warned', mute: 'muted', ban: 'banned', delete: 'deleted' }
  try {
    await request.put(`/api/im/admin/reports/${current.value.id}/`, {
      action: handleForm.action,
      remark: handleForm.remark,
      status: actionToStatus[handleForm.action] || handleForm.action,
    })
    ElMessage.success('已处理')
    dialogVisible.value = false
    loadPage(page.value)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '处理失败')
  }
  submitting.value = false
}

onMounted(() => loadPage(1))
</script>

<style scoped>
.page-title { font-size: 20px; font-weight: 600; color: #1A1A2E; margin-bottom: 16px; }
.search-bar { display: flex; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.pagination { display: flex; justify-content: flex-end; margin-top: 16px; }
.msg-cell { line-height: 1.5; }
.msg-text { color: #333; }
.msg-sub { font-size: 12px; color: #999; }

.context-container { max-height: 300px; overflow-y: auto; border: 1px solid #ebeef5; border-radius: 4px; padding: 12px; background: #fafafa; }
.context-item { padding: 8px 0; border-bottom: 1px dashed #eee; }
.context-item:last-child { border-bottom: none; }
.context-item.is-target { background: #fffbe6; padding: 8px; border-radius: 4px; margin: 4px 0; }
.context-header { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }
.context-sender { font-weight: 600; color: #303133; font-size: 13px; }
.context-time { font-size: 12px; color: #909399; }
.context-tag { font-size: 11px; color: #e6a23c; background: #fdf6ec; padding: 1px 6px; border-radius: 4px; }
.context-content { font-size: 13px; color: #606266; line-height: 1.5; }
</style>

<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;">
      <h2 style="margin:0;color:#1A1A2E;">意见反馈</h2>
      <el-select v-model="statusFilter" placeholder="全部状态" size="small" style="width:120px;">
        <el-option label="全部" value="" />
        <el-option label="待处理" value="pending" />
        <el-option label="已回复" value="replied" />
        <el-option label="已解决" value="resolved" />
      </el-select>
    </div>

    <el-table :data="list" size="small" max-height="600" border>
      <el-table-column prop="created_at" label="提交时间" width="180" resizable>
        <template #default="{ row }">
          {{ formatTime(row.created_at) }}
        </template>
      </el-table-column>
      <el-table-column prop="user_name" label="用户" width="100"  resizable/>
      <el-table-column prop="content" label="反馈内容" min-width="300" resizable>
        <template #default="{ row }">
          <div style="display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;">{{ row.content }}</div>
        </template>
      </el-table-column>
      <el-table-column prop="contact" label="联系方式" width="120"  resizable/>
      <el-table-column prop="status" label="状态" width="100" resizable>
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)" size="small">{{ row.status_label }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="180" resizable>
        <template #default="{ row }">
          <el-button size="small" @click="viewDetail(row)">查看</el-button>
          <el-button size="small" type="primary" @click="reply(row)" v-if="row.status === 'pending'">回复</el-button>
          <el-button size="small" @click="resolve(row)" v-if="row.status !== 'resolved'">解决</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination
      v-model:current-page="page"
      :page-size="20"
      :total="total"
      layout="total, prev, pager, next"
      @current-change="load"
      style="margin-top:20px;display:flex;justify-content:flex-end;"
    />

    <el-dialog v-model="showDetail" title="反馈详情" width="600px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="用户">{{ detail.user_name }}</el-descriptions-item>
        <el-descriptions-item label="联系方式">{{ detail.contact || '-' }}</el-descriptions-item>
        <el-descriptions-item label="提交时间">{{ formatTime(detail.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="反馈内容">
          <div style="white-space:pre-wrap;word-break:break-all;">{{ detail.content }}</div>
        </el-descriptions-item>
        <el-descriptions-item v-if="detail.reply" label="回复内容">
          <div style="white-space:pre-wrap;word-break:break-all;color:#1A1A2E;">{{ detail.reply }}</div>
        </el-descriptions-item>
        <el-descriptions-item v-if="detail.replied_by" label="回复人">{{ detail.replied_by }}</el-descriptions-item>
        <el-descriptions-item v-if="detail.replied_at" label="回复时间">{{ formatTime(detail.replied_at) }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <el-dialog v-model="showReply" title="回复反馈" width="500px">
      <el-form :model="replyForm" label-width="80px">
        <el-form-item label="回复内容">
          <el-input v-model="replyForm.reply" type="textarea" :rows="6" placeholder="请输入回复内容" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showReply = false">取消</el-button>
        <el-button type="primary" @click="submitReply" :loading="replying">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import request from '@/api/request'

const list = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const statusFilter = ref('')

const showDetail = ref(false)
const detail = ref({})
const showReply = ref(false)
const replying = ref(false)
const replyForm = reactive({ reply: '' })
const currentId = ref('')

function formatTime(time: string) {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN', { hour12: false })
}

function getStatusType(status: string) {
  const map: Record<string, string> = {
    pending: 'warning',
    replied: 'info',
    resolved: 'success',
  }
  return map[status] || 'info'
}

async function load() {
  try {
    const params: any = { page: page.value }
    if (statusFilter.value) params.status = statusFilter.value
    const res = await request.get('/admin/feedback/', { params })
    list.value = res.results || []
    total.value = res.count || 0
  } catch { }
}

function viewDetail(row: any) {
  detail.value = row
  showDetail.value = true
}

function reply(row: any) {
  currentId.value = row.id
  replyForm.reply = ''
  showReply.value = true
}

async function submitReply() {
  if (!replyForm.reply.trim()) {
    ElMessage.warning('请输入回复内容')
    return
  }
  replying.value = true
  try {
    await request.put(`/admin/feedback/${currentId.value}/`, { reply: replyForm.reply, status: 'replied' })
    ElMessage.success('回复成功')
    showReply.value = false
    load()
  } catch { ElMessage.error('回复失败') }
  replying.value = false
}

async function resolve(row: any) {
  try {
    await request.put(`/admin/feedback/${row.id}/`, { status: 'resolved' })
    ElMessage.success('已标记为已解决')
    load()
  } catch { ElMessage.error('操作失败') }
}

onMounted(() => load())
statusFilter.value = ''
</script>

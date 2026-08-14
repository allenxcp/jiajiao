<template>
  <div>
    <h2 style="margin-bottom:16px;">需求管理</h2>

    <el-tabs v-model="activeTab" @tab-change="onTabChange">
      <el-tab-pane label="待审核" name="审核中" />
      <el-tab-pane label="已通过" name="寻找中" />
      <el-tab-pane label="已拒绝" name="拒绝" />
      <el-tab-pane label="全部需求" name="all" />
    </el-tabs>

    <div style="display:flex;gap:12px;margin-bottom:16px;flex-wrap:wrap;" v-if="activeTab==='all'">
      <el-input v-model="keyword" placeholder="搜索标题/描述" style="width:220px;" clearable @clear="loadPage(1)" @keyup.enter="loadPage(1)" />
      <el-select v-model="status" placeholder="状态" style="width:120px;" clearable @change="loadPage(1)">
        <el-option label="审核中" value="审核中" /><el-option label="寻找中" value="寻找中" /><el-option label="拒绝" value="拒绝" /><el-option label="上课中" value="上课中" /><el-option label="结束" value="结束" />
      </el-select>
      <el-button type="primary" @click="loadPage(1)">搜索</el-button>
    </div>

    <el-table :data="items" border stripe v-loading="loading" @row-click="showDetail" style="cursor:pointer;">
      <el-table-column prop="title" label="标题" show-overflow-tooltip  resizable/>
      <el-table-column prop="subject" label="科目" width="80"  resizable/>
      <el-table-column prop="grade_level" label="年级" width="80"  resizable/>
      <el-table-column label="预算" width="110" resizable>
        <template #default="{ row }">¥{{ row.budget_min }}~{{ row.budget_max }}</template>
      </el-table-column>
      <el-table-column prop="user_name" label="发布者" width="90"  resizable/>
      <el-table-column v-if="activeTab==='all'" prop="status" label="状态" width="80" resizable>
        <template #default="{ row }">
          <el-tag :type="row.status==='寻找中'?'success':row.status==='审核中'?'warning':row.status==='拒绝'?'danger':row.status==='上课中'?'success':'info'" size="small">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column v-if="activeTab!=='all'" prop="status" label="状态" width="90" resizable>
        <template #default="{ row }">
          <el-tag :type="row.status==='寻找中'?'success':row.status==='审核中'?'warning':row.status==='拒绝'?'danger':row.status==='上课中'?'success':'info'" size="small">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="发布时间" width="170" resizable>
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="240" fixed="right" resizable>
        <template #default="{ row }">
          <template v-if="row.status==='审核中'">
            <el-button size="small" type="success" @click.stop="audit(row,'approve')">通过</el-button>
            <el-button size="small" type="danger" @click.stop="reject(row)">拒绝</el-button>
          </template>
          <el-button size="small" type="danger" v-if="activeTab==='all'&&row.status==='寻找中'" @click.stop="banDemand(row)">下架</el-button>
          <el-button size="small" type="danger" plain @click.stop="deleteDemand(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="display:flex;justify-content:flex-end;margin-top:16px;">
      <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
        layout="total,prev,pager,next,sizes" :page-sizes="[10,20,50]" @current-change="loadPage" @size-change="()=>loadPage(1)" />
    </div>

    <el-drawer v-model="detailVisible" title="需求详情" size="480px">
      <template v-if="detail">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="标题">{{ detail.title || '-' }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag size="small" :type="detail.status==='寻找中'?'success':detail.status==='审核中'?'warning':detail.status==='拒绝'?'danger':detail.status==='上课中'?'success':'info'">
              {{ detail.status }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="科目">{{ detail.subject }}</el-descriptions-item>
          <el-descriptions-item label="年级">{{ detail.grade_level }}</el-descriptions-item>
          <el-descriptions-item label="预算">¥{{ detail.budget_min || 0 }}~{{ detail.budget_max || '不限' }}/时</el-descriptions-item>
          <el-descriptions-item label="工作性质">{{ detail.work_type || '不限' }}</el-descriptions-item>
          <el-descriptions-item label="性别要求">{{ detail.gender || '不限' }}</el-descriptions-item>
          <el-descriptions-item label="紧急需求">
            <el-tag :type="detail.is_urgent ? 'danger' : 'info'" size="small">{{ detail.is_urgent ? '紧急' : '普通' }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="浏览次数">{{ detail.view_count || 0 }}</el-descriptions-item>
          <el-descriptions-item label="发布者">{{ detail.user?.username || '-' }}</el-descriptions-item>
          <el-descriptions-item label="发布者手机">{{ detail.user?.phone || '-' }}</el-descriptions-item>
          <el-descriptions-item label="发布时间" :span="2">{{ formatTime(detail.created_at) }}</el-descriptions-item>
        </el-descriptions>

        <h4 style="margin:16px 0 8px;">需求描述</h4>
        <p style="color:#666;line-height:1.8;">{{ detail.description || '暂无' }}</p>

        <h4 style="margin:16px 0 8px;">可排课时段</h4>
        <div v-if="detail.preferred_time && detail.preferred_time.length">
          <el-tag v-for="t in detail.preferred_time" :key="t" size="small" style="margin:2px;">{{ t }}</el-tag>
        </div>
        <p v-else style="color:#999;">暂无</p>

        <div v-if="detail.audit_remark" style="margin-top:16px;">
          <h4 style="color:#F56C6C;">审核备注</h4>
          <p style="color:#999;">{{ detail.audit_remark }}</p>
        </div>

        <div v-if="detail.responses && detail.responses.length" style="margin-top:16px;">
          <h4>教师响应（{{ detail.responses.length }}）</h4>
          <div v-for="r in detail.responses" :key="r.id" style="padding:8px 0;border-bottom:1px solid #eee;">
            <div style="display:flex;justify-content:space-between;">
              <span style="font-weight:600;">{{ r.teacher_name }}</span>
              <el-tag size="small" :type="r.status==='accepted'?'success':r.status==='rejected'?'danger':'warning'">
                {{ {pending:'待响应',accepted:'已接受',rejected:'已拒绝'}[r.status] }}
              </el-tag>
            </div>
            <p style="color:#666;margin:4px 0;">{{ r.message || '暂无留言' }}</p>
            <span style="color:#999;font-size:12px;">{{ formatTime(r.created_at) }}</span>
          </div>
        </div>

        <div style="margin-top:20px;" v-if="detail.status==='审核中'">
          <el-button type="success" @click="auditFromDetail('approve')">审核通过</el-button>
          <el-button type="danger" @click="rejectFromDetail">审核拒绝</el-button>
        </div>
      </template>
    </el-drawer>

    <el-dialog v-model="rejectVisible" title="拒绝原因" width="400px">
      <el-input v-model="rejectRemark" type="textarea" :rows="3" placeholder="请输入拒绝原因" />
      <template #footer>
        <el-button @click="rejectVisible=false">取消</el-button>
        <el-button type="danger" @click="doReject">确认拒绝</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="banVisible" title="下架需求" width="400px">
      <el-input v-model="banReason" type="textarea" :rows="2" placeholder="下架原因" />
      <template #footer>
        <el-button @click="banVisible=false">取消</el-button>
        <el-button type="danger" @click="doBan">确认下架</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import request from '@/api/request'
import { ElMessage, ElMessageBox } from 'element-plus'

function formatTime(d: string) {
  if (!d) return ''
  const dt = new Date(d)
  return `${dt.getFullYear()}-${String(dt.getMonth()+1).padStart(2,'0')}-${String(dt.getDate()).padStart(2,'0')} ${String(dt.getHours()).padStart(2,'0')}:${String(dt.getMinutes()).padStart(2,'0')}:${String(dt.getSeconds()).padStart(2,'0')}`
}

const activeTab = ref('审核中')
const items = ref<any[]>([]); const loading = ref(false)
const keyword = ref(''); const status = ref('')
const page = ref(1); const pageSize = ref(20); const total = ref(0)
const detailVisible = ref(false); const detail = ref<any>(null)
const rejectVisible = ref(false); const rejectRemark = ref(''); const rejectTarget = ref<any>(null)
const banVisible = ref(false); const banReason = ref(''); const banTarget = ref<any>(null)

function onTabChange() { page.value = 1; loadPage(1) }

async function loadPage(p: number) {
  page.value = p; loading.value = true
  try {
    if (activeTab.value === 'all') {
      const res = await request.get('/admin/demands/', { params: { page: p, page_size: pageSize.value, keyword: keyword.value, status: status.value } })
      items.value = res.results || []; total.value = res.total || 0
    } else {
      const res = await request.get('/admin/demands/audit-list/', { params: { page: p, page_size: pageSize.value, audit_status: activeTab.value } })
      items.value = res.results || []; total.value = res.total || 0
    }
  } catch {}
  loading.value = false
}

async function showDetail(row: any) {
  try { detail.value = await request.get(`/admin/demands/${row.id}/`); detailVisible.value = true } catch { ElMessage.error('加载失败') }
}

async function audit(row: any, action: string) {
  try {
    await request.post(`/admin/demands/${row.id}/audit/`, { action, remark: '' })
    ElMessage.success(action === 'approve' ? '已通过' : '已操作')
    loadPage(page.value)
  } catch { ElMessage.error('操作失败') }
}

function reject(row: any) { rejectTarget.value = row; rejectRemark.value = ''; rejectVisible.value = true }

async function doReject() {
  try {
    await request.post(`/admin/demands/${rejectTarget.value.id}/audit/`, { action: 'reject', remark: rejectRemark.value })
    ElMessage.success('已拒绝'); rejectVisible.value = false; loadPage(page.value)
  } catch { ElMessage.error('操作失败') }
}

async function auditFromDetail(action: string) {
  await audit(detail.value, action); detailVisible.value = false
}

function rejectFromDetail() { rejectTarget.value = detail.value; rejectRemark.value = ''; rejectVisible.value = true }

function banDemand(row: any) { banTarget.value = row; banReason.value = ''; banVisible.value = true }

async function doBan() {
  try { await request.post(`/admin/demands/${banTarget.value.id}/ban/`, { reason: banReason.value }); ElMessage.success('已下架'); banVisible.value = false; loadPage(page.value) } catch { ElMessage.error('操作失败') }
}

async function deleteDemand(row: any) {
  try {
    await ElMessageBox.confirm('确定删除该条需求信息吗？删除后不可恢复', '删除确认', { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' })
    await request.delete(`/admin/demands/${row.id}/`)
    ElMessage.success('已删除')
    loadPage(page.value)
  } catch (e: any) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

onMounted(() => loadPage(1))
</script>

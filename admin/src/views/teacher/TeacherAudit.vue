<template>
  <div>
    <h2 style="margin-bottom:16px;">教师审核</h2>

    <el-tabs v-model="tab" @tab-change="loadData">
      <el-tab-pane label="待审核" name="pending" />
      <el-tab-pane label="已通过" name="approved" />
      <el-tab-pane label="已拒绝" name="rejected" />
      <el-tab-pane label="所有教师" name="all" />
    </el-tabs>

    <div style="display:flex;gap:12px;margin-bottom:16px;" v-if="tab !== 'pending'">
      <el-input v-model="keyword" placeholder="搜索教师姓名" style="width:220px;" clearable @clear="loadData" @keyup.enter="loadData" />
      <el-button type="primary" @click="loadData">搜索</el-button>
    </div>

    <el-table :data="teachers" border stripe v-loading="loading" @row-click="goDetail" style="cursor:pointer;">
      <el-table-column prop="real_name" label="姓名" width="100"  resizable/>
      <el-table-column prop="phone" label="手机号" width="130"  resizable/>
      <el-table-column prop="education" label="学历" width="70"  resizable/>
      <el-table-column prop="graduate_school" label="毕业院校" show-overflow-tooltip  resizable/>
      <el-table-column label="科目" width="180" show-overflow-tooltip resizable>
        <template #default="{ row }">{{ (row.subjects || []).join('、') }}</template>
      </el-table-column>
      <el-table-column prop="price_min" label="最低价" width="80" resizable>
        <template #default="{ row }">¥{{ row.price_min }}</template>
      </el-table-column>
      <el-table-column prop="teaching_years" label="教龄" width="70"  resizable/>
      <el-table-column label="状态" width="90" resizable>
        <template #default="{ row }">
          <el-tag :type="row.audit_status === 'approved' ? 'success' : row.audit_status === 'pending' ? 'warning' : 'danger'" size="small">
            {{ { approved: '已通过', pending: '待审核', rejected: '已拒绝' }[row.audit_status] || '-' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="提交时间" width="110" resizable>
        <template #default="{ row }">{{ row.created_at?.replace('T',' ').substring(0,19) }}</template>
      </el-table-column>
      <el-table-column v-if="tab !== 'pending'" label="审核备注" show-overflow-tooltip resizable>
        <template #default="{ row }">{{ row.audit_remark || '-' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right" v-if="tab === 'pending'" resizable>
        <template #default="{ row }">
          <el-button size="small" type="success" @click.stop="audit(row.id, 'approve')">通过</el-button>
          <el-button size="small" type="danger" @click.stop="showReject(row)">拒绝</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="display:flex;justify-content:flex-end;margin-top:16px;" v-if="tab !== 'pending'">
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="loadData"
      />
    </div>

    <!-- 拒绝弹窗 -->
    <el-dialog v-model="rejectVisible" title="审核拒绝" width="400px">
      <el-input v-model="rejectRemark" type="textarea" :rows="3" placeholder="请填写拒绝原因" />
      <template #footer>
        <el-button @click="rejectVisible = false">取消</el-button>
        <el-button type="danger" @click="doReject">确认拒绝</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import request from '@/api/request'
import { ElMessage } from 'element-plus'

const router = useRouter()
const teachers = ref<any[]>([])
const loading = ref(false)
const tab = ref('pending')
const keyword = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const rejectVisible = ref(false)
const rejectRemark = ref('')
const rejectId = ref('')

async function loadData() {
  loading.value = true
  try {
    if (tab.value === 'pending') {
      const res = await request.get('/admin/teachers/pending/')
      teachers.value = res.results || []
    } else {
      const params: any = { page: page.value, page_size: pageSize.value, keyword: keyword.value }
      if (tab.value !== 'all') params.status = tab.value
      const res = await request.get('/admin/teachers/', { params })
      teachers.value = res.results || []
      total.value = res.total || 0
    }
  } catch { }
  loading.value = false
}

function goDetail(row: any) {
  router.push(`/teachers/${row.id}`)
}

async function audit(id: string, action: string, remark: string = '') {
  try {
    await request.post(`/admin/teachers/${id}/audit/`, { action, remark })
    ElMessage.success(action === 'approve' ? '已通过' : '已拒绝')
    teachers.value = teachers.value.filter((t: any) => t.id !== id)
  } catch { ElMessage.error('操作失败') }
}

function showReject(row: any) {
  rejectId.value = row.id
  rejectRemark.value = ''
  rejectVisible.value = true
}
async function doReject() {
  await audit(rejectId.value, 'reject', rejectRemark.value)
  rejectVisible.value = false
}

onMounted(() => loadData())
</script>

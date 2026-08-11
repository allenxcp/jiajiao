<template>
  <div>
    <h2 style="margin-bottom:16px;">预约管理</h2>
    <div style="display:flex;gap:12px;margin-bottom:16px;flex-wrap:wrap;">
      <el-select v-model="status" placeholder="状态" style="width:120px;" clearable @change="loadPage(1)">
        <el-option label="待确认" value="pending" /><el-option label="已确认" value="confirmed" />
        <el-option label="已完成" value="completed" /><el-option label="已取消" value="canceled" />
      </el-select>
      <el-input v-model="teacherName" placeholder="教师名" style="width:140px;" clearable @clear="loadPage(1)" @keyup.enter="loadPage(1)" />
      <el-input v-model="studentName" placeholder="学生名" style="width:140px;" clearable @clear="loadPage(1)" @keyup.enter="loadPage(1)" />
      <el-date-picker v-model="dateRange" type="daterange" range-separator="至" start-placeholder="开始" end-placeholder="结束"
        value-format="YYYY-MM-DD" style="width:240px;" @change="loadPage(1)" />
      <el-button type="primary" @click="loadPage(1)">搜索</el-button>
    </div>
    <el-table :data="items" border stripe v-loading="loading" @row-click="showDetail" style="cursor:pointer;">
      <el-table-column prop="teacher_name" label="教师" width="90"  resizable/>
      <el-table-column prop="student_name" label="学生" width="90"  resizable/>
      <el-table-column label="课程时间" width="170" resizable>
        <template #default="{ row }">{{ row.start_time?.replace('T',' ').substring(0,19) }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="80" resizable>
        <template #default="{ row }">
          <el-tag :type="{'pending':'warning','confirmed':'success','completed':'','canceled':'info'}[row.status]" size="small">
            {{ {pending:'待确认',confirmed:'已确认',completed:'已完成',canceled:'已取消'}[row.status] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="meeting_id" label="会议号" width="130"  resizable/>
      <el-table-column label="创建时间" width="170" resizable>
        <template #default="{ row }">{{ row.created_at?.replace('T',' ').substring(0,19) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right" resizable>
        <template #default="{ row }">
          <el-button size="small" type="warning" v-if="row.status!=='canceled'&&row.status!=='completed'" @click.stop="intervene(row)">介入</el-button>
        </template>
      </el-table-column>
    </el-table>
    <div style="display:flex;justify-content:flex-end;margin-top:16px;">
      <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
        layout="total, prev, pager, next, sizes" :page-sizes="[10,20,50]" @current-change="loadPage" @size-change="()=>loadPage(1)" />
    </div>
    <el-drawer v-model="detailVisible" title="预约详情" size="450px">
      <template v-if="detail">
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="状态">{{ {pending:'待确认',confirmed:'已确认',completed:'已完成',canceled:'已取消'}[detail.status] }}</el-descriptions-item>
          <el-descriptions-item label="时间">{{ detail.start_time?.replace('T',' ').substring(0,19) }} ~ {{ detail.end_time?.replace('T',' ').substring(11,19) }}</el-descriptions-item>
          <el-descriptions-item label="会议号">{{ detail.meeting_id || '-' }}</el-descriptions-item>
          <el-descriptions-item label="取消原因">{{ detail.cancel_reason || '-' }}</el-descriptions-item>
        </el-descriptions>
        <h4 style="margin:16px 0 8px;">教师</h4>
        <p v-if="detail.teacher">{{ detail.teacher.real_name }} / {{ detail.teacher.phone }}</p>
        <h4 style="margin:16px 0 8px;">学生</h4>
        <p v-if="detail.student">{{ detail.student.username }} / {{ detail.student.phone }}</p>
      </template>
    </el-drawer>
    <el-dialog v-model="interveneVisible" title="介入处理" width="400px">
      <el-input v-model="interveneRemark" type="textarea" :rows="2" placeholder="介入原因" />
      <template #footer>
        <el-button @click="interveneVisible=false">取消</el-button>
        <el-button type="warning" @click="doIntervene">确认介入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import request from '@/api/request'
import { ElMessage } from 'element-plus'
const items = ref<any[]>([])
const loading = ref(false)
const status = ref(''); const teacherName = ref(''); const studentName = ref('')
const dateRange = ref<string[]|null>(null)
const page = ref(1); const pageSize = ref(20); const total = ref(0)
const detailVisible = ref(false); const detail = ref<any>(null)
const interveneVisible = ref(false); const interveneRemark = ref(''); const interveneTarget = ref<any>(null)

async function loadPage(p: number) {
  page.value = p; loading.value = true
  try {
    const params: any = { page: p, page_size: pageSize.value, status: status.value, teacher_name: teacherName.value, student_name: studentName.value }
    if (dateRange.value?.length === 2) { params.date_from = dateRange.value[0]; params.date_to = dateRange.value[1] }
    const res = await request.get('/admin/appointments/', { params })
    items.value = res.results || []; total.value = res.total || 0
  } catch { }
  loading.value = false
}
async function showDetail(row: any) {
  try { detail.value = await request.get(`/admin/appointments/${row.id}/`); detailVisible.value = true } catch { ElMessage.error('加载失败') }
}
function intervene(row: any) { interveneTarget.value = row; interveneRemark.value = ''; interveneVisible.value = true }
async function doIntervene() {
  try {
    await request.post(`/admin/appointments/${interveneTarget.value.id}/intervene/`, { remark: interveneRemark.value })
    ElMessage.success('已介入处理'); interveneVisible.value = false; interveneTarget.value.status = 'canceled'
  } catch { ElMessage.error('操作失败') }
}
onMounted(() => loadPage(1))
</script>

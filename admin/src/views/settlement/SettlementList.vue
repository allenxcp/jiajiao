<template>
  <div>
    <h2 style="margin-bottom:16px;">结算提现</h2>
    <div style="display:flex;gap:12px;margin-bottom:16px;">
      <el-select v-model="status" placeholder="状态" style="width:140px;" clearable @change="loadPage(1)">
        <el-option label="待提现" value="pending" />
        <el-option label="处理中" value="processing" />
        <el-option label="已打款" value="paid" />
      </el-select>
      <el-input v-model="teacherName" placeholder="教师姓名" style="width:160px;" clearable @clear="loadPage(1)" @keyup.enter="loadPage(1)" />
      <el-button type="primary" @click="loadPage(1)">搜索</el-button>
    </div>
    <el-table :data="items" border stripe v-loading="loading">
      <el-table-column prop="teacher_name" label="教师" width="100"  resizable/>
      <el-table-column label="结算周期" width="210" resizable>
        <template #default="{ row }">{{ row.period_start }} ~ {{ row.period_end }}</template>
      </el-table-column>
      <el-table-column label="总收入" width="100" resizable>
        <template #default="{ row }">¥{{ row.total_income }}</template>
      </el-table-column>
      <el-table-column label="佣金" width="90" resizable>
        <template #default="{ row }">¥{{ row.total_commission }}</template>
      </el-table-column>
      <el-table-column label="净收入" width="100" resizable>
        <template #default="{ row }">¥{{ row.net_income }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="90" resizable>
        <template #default="{ row }">
          <el-tag :type="row.status==='paid'?'success':row.status==='processing'?'warning':'info'" size="small">
            {{ {pending:'待提现',processing:'处理中',paid:'已打款'}[row.status] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="申请时间" width="110" resizable>
        <template #default="{ row }">{{ row.created_at?.replace('T',' ').substring(0,19) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="180" fixed="right" resizable>
        <template #default="{ row }">
          <el-button size="small" type="warning" v-if="row.status==='pending'" @click="process(row,'processing')">处理中</el-button>
          <el-button size="small" type="success" v-if="row.status!=='paid'" @click="process(row,'paid')">已打款</el-button>
        </template>
      </el-table-column>
    </el-table>
    <div style="display:flex;justify-content:flex-end;margin-top:16px;">
      <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
        layout="total, prev, pager, next, sizes" :page-sizes="[10,20,50]" @current-change="loadPage" @size-change="()=>loadPage(1)" />
    </div>
    <el-dialog v-model="dialogVisible" title="处理备注" width="400px">
      <el-input v-model="remark" placeholder="备注（选填）" />
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="doProcess">确认</el-button>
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
const status = ref(''); const teacherName = ref('')
const page = ref(1); const pageSize = ref(20); const total = ref(0)
const dialogVisible = ref(false); const remark = ref('')
const pendingAction = ref(''); const pendingSettlement = ref<any>(null)

async function loadPage(p: number) {
  page.value = p; loading.value = true
  try {
    const res = await request.get('/admin/settlements/', { params: { page: p, page_size: pageSize.value, status: status.value, teacher_name: teacherName.value } })
    items.value = res.results || []; total.value = res.total || 0
  } catch { }
  loading.value = false
}
function process(row: any, action: string) {
  pendingSettlement.value = row; pendingAction.value = action
  remark.value = ''; dialogVisible.value = true
}
async function doProcess() {
  try {
    await request.post(`/admin/settlements/${pendingSettlement.value.id}/process/`, { action: pendingAction.value, remark: remark.value })
    ElMessage.success('处理完成'); dialogVisible.value = false
    pendingSettlement.value.status = pendingAction.value
  } catch { ElMessage.error('操作失败') }
}
onMounted(() => loadPage(1))
</script>

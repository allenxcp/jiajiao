<template>
  <div>
    <h2 style="margin-bottom:16px;">订单管理</h2>

    <div style="display:flex;gap:12px;margin-bottom:16px;flex-wrap:wrap;">
      <el-input v-model="keyword" placeholder="订单号/教师名" style="width:220px;" clearable @clear="loadPage(1)" @keyup.enter="loadPage(1)" />
      <el-select v-model="status" placeholder="状态" style="width:120px;" clearable @change="loadPage(1)">
        <el-option label="待支付" value="pending" />
        <el-option label="已支付" value="payed" />
        <el-option label="已完成" value="completed" />
        <el-option label="已退款" value="refunded" />
      </el-select>
      <el-date-picker v-model="dateRange" type="daterange" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期"
        value-format="YYYY-MM-DD" style="width:260px;" @change="loadPage(1)" />
      <el-button type="primary" @click="loadPage(1)">搜索</el-button>
    </div>

    <el-table :data="orders" border stripe v-loading="loading" @row-click="showDetail" style="cursor:pointer;">
      <el-table-column prop="id" label="订单号" width="200" show-overflow-tooltip  resizable/>
      <el-table-column prop="teacher_name" label="教师" width="100"  resizable/>
      <el-table-column prop="student_name" label="学生" width="100"  resizable/>
      <el-table-column prop="amount" label="金额" width="90" resizable>
        <template #default="{ row }">¥{{ row.amount }}</template>
      </el-table-column>
      <el-table-column prop="commission" label="佣金" width="80" resizable>
        <template #default="{ row }">¥{{ row.commission }}</template>
      </el-table-column>
      <el-table-column prop="payment_method" label="支付方式" width="90"  resizable/>
      <el-table-column prop="status" label="状态" width="80" resizable>
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="课程时间" width="170" resizable>
        <template #default="{ row }">{{ row.start_time?.replace('T',' ').substring(0,19) }}</template>
      </el-table-column>
      <el-table-column label="创建时间" width="170" resizable>
        <template #default="{ row }">{{ row.created_at?.replace('T',' ').substring(0,19) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right" resizable>
        <template #default="{ row }">
          <el-button size="small" type="danger" v-if="row.status === 'payed'" @click.stop="refund(row)">退款</el-button>
          <el-button size="small" @click.stop="showDetail(row)">详情</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="display:flex;justify-content:flex-end;margin-top:16px;">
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

    <!-- 退款弹窗 -->
    <el-dialog v-model="refundVisible" title="订单退款" width="400px">
      <el-input v-model="refundReason" type="textarea" :rows="2" placeholder="退款原因" />
      <template #footer>
        <el-button @click="refundVisible = false">取消</el-button>
        <el-button type="danger" @click="doRefund">确认退款</el-button>
      </template>
    </el-dialog>

    <!-- 详情抽屉 -->
    <el-drawer v-model="detailVisible" :title="'订单详情 - ' + detail?.id" size="500px">
      <template v-if="detail">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="订单金额">¥{{ detail.amount }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ statusText(detail.status) }}</el-descriptions-item>
          <el-descriptions-item label="平台佣金">¥{{ detail.commission }}</el-descriptions-item>
          <el-descriptions-item label="教师收入">¥{{ detail.teacher_income }}</el-descriptions-item>
          <el-descriptions-item label="支付方式">{{ detail.payment_method || '-' }}</el-descriptions-item>
          <el-descriptions-item label="交易号">{{ detail.transaction_id || '-' }}</el-descriptions-item>
        </el-descriptions>

        <h4 style="margin:16px 0 8px;">教师信息</h4>
        <el-descriptions :column="1" border size="small" v-if="detail.teacher">
          <el-descriptions-item label="姓名">{{ detail.teacher.real_name }}</el-descriptions-item>
          <el-descriptions-item label="手机号">{{ detail.teacher.phone }}</el-descriptions-item>
        </el-descriptions>

        <h4 style="margin:16px 0 8px;">学生信息</h4>
        <el-descriptions :column="1" border size="small" v-if="detail.student">
          <el-descriptions-item label="用户名">{{ detail.student.username }}</el-descriptions-item>
          <el-descriptions-item label="手机号">{{ detail.student.phone }}</el-descriptions-item>
        </el-descriptions>

        <h4 style="margin:16px 0 8px;">课程信息</h4>
        <el-descriptions :column="1" border size="small" v-if="detail.appointment">
          <el-descriptions-item label="课程时间">{{ detail.appointment.start_time?.replace('T',' ').substring(0,19) }}</el-descriptions-item>
          <el-descriptions-item label="会议号">{{ detail.appointment.meeting_id || '-' }}</el-descriptions-item>
          <el-descriptions-item label="预约状态">{{ detail.appointment.status }}</el-descriptions-item>
        </el-descriptions>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import request from '@/api/request'
import { ElMessage, ElMessageBox } from 'element-plus'

const orders = ref<any[]>([])
const loading = ref(false)
const keyword = ref('')
const status = ref('')
const dateRange = ref<string[] | null>(null)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const refundVisible = ref(false)
const refundReason = ref('')
const refundOrder = ref<any>(null)
const detailVisible = ref(false)
const detail = ref<any>(null)

function statusText(s: string) {
  return { pending: '待支付', payed: '已支付', completed: '已完成', refunded: '已退款' }[s] || s
}
function statusType(s: string) {
  return { pending: 'warning', payed: 'success', completed: '', refunded: 'info' }[s] || ''
}

async function loadPage(p: number) {
  page.value = p
  loading.value = true
  try {
    const params: any = { page: p, page_size: pageSize.value, keyword: keyword.value, status: status.value }
    if (dateRange.value?.length === 2) {
      params.date_from = dateRange.value[0]
      params.date_to = dateRange.value[1]
    }
    const res = await request.get('/admin/orders/', { params })
    orders.value = res.results || []
    total.value = res.total || 0
  } catch { }
  loading.value = false
}

async function showDetail(row: any) {
  try {
    detail.value = await request.get(`/admin/orders/${row.id}/`)
    detailVisible.value = true
  } catch { ElMessage.error('加载详情失败') }
}

function refund(row: any) {
  refundOrder.value = row
  refundReason.value = ''
  refundVisible.value = true
}

async function doRefund() {
  try {
    await request.post(`/admin/orders/${refundOrder.value.id}/refund/`, { reason: refundReason.value })
    ElMessage.success('退款处理完成')
    refundVisible.value = false
    refundOrder.value.status = 'refunded'
  } catch (e: any) { ElMessage.error(e?.response?.data?.message || '退款失败') }
}

onMounted(() => loadPage(1))
</script>

<template>
  <div class="page-container" v-if="order">
    <h2>订单详情</h2>
    <el-descriptions :column="2" border style="margin-top:16px;">
      <el-descriptions-item label="订单号">{{ order.id }}</el-descriptions-item>
      <el-descriptions-item label="状态">
        <el-tag :type="{pending:'warning',payed:'success',completed:'',refunded:'info'}[order.status]">
          {{ {pending:'待支付',payed:'已支付',completed:'已完成',refunded:'已退款'}[order.status] }}
        </el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="订单金额">¥{{ order.amount }}</el-descriptions-item>
      <el-descriptions-item label="支付方式">{{ order.payment_method || '-' }}</el-descriptions-item>
      <el-descriptions-item label="创建时间">{{ order.created_at?.replace('T',' ').substring(0,19) }}</el-descriptions-item>
      <el-descriptions-item label="交易号">{{ order.transaction_id || '-' }}</el-descriptions-item>
    </el-descriptions>

    <div v-if="order.appointment" style="margin-top:20px;">
      <h3 style="margin-bottom:12px;">课程信息</h3>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="课程时间">{{ order.appointment.start_time?.replace('T',' ').substring(0,19) }}</el-descriptions-item>
        <el-descriptions-item label="教师">{{ order.appointment.teacher?.username }}</el-descriptions-item>
        <el-descriptions-item label="会议号">{{ order.appointment.meeting_id || '-' }}</el-descriptions-item>
      </el-descriptions>
    </div>

    <div style="margin-top:20px;" v-if="order.status==='pending'">
      <el-button type="primary" size="large" @click="pay">立即支付</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import request from '@/api/request'
import { ElMessage } from 'element-plus'

const route = useRoute()
const order = ref<any>(null)

onMounted(async () => {
  try { order.value = await request.get(`/orders/${route.params.id}/`) } catch {}
})
async function pay() {
  try { await request.post(`/orders/${order.value.id}/pay/`); ElMessage.success('支付成功'); order.value.status = 'payed' } catch { ElMessage.error('支付失败') }
}
</script>
<style scoped>.page-container{padding:20px;background:#fff;border-radius:12px;max-width:800px;margin:0 auto;}</style>

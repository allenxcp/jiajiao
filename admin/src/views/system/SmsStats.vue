<template>
  <div>
    <h2 style="margin-bottom:16px;">短信发送统计</h2>

    <el-row :gutter="20" style="margin-bottom:20px;">
      <el-col :span="8">
        <el-card>
          <div style="font-size:14px;color:#909399;">发送总数（近7天）</div>
          <div style="font-size:32px;font-weight:bold;margin-top:8px;">{{ stats.total }}</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card>
          <div style="font-size:14px;color:#909399;">成功（近7天）</div>
          <div style="font-size:32px;font-weight:bold;margin-top:8px;color:#67C23A;">{{ stats.success }}</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card>
          <div style="font-size:14px;color:#909399;">失败（近7天）</div>
          <div style="font-size:32px;font-weight:bold;margin-top:8px;color:#F56C6C;">{{ stats.failed }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-bottom:20px;">
      <template #header>
        <span>每日发送趋势</span>
      </template>
      <div ref="chartRef" style="height:300px;"></div>
    </el-card>

    <el-card>
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span>短信记录</span>
          <div>
            <el-input v-model="search.phone" placeholder="手机号" style="width:180px;margin-right:10px;" />
            <el-select v-model="search.status" placeholder="状态" style="width:120px;margin-right:10px;">
              <el-option label="全部" value="" />
              <el-option label="成功" value="success" />
              <el-option label="失败" value="failed" />
              <el-option label="发送中" value="pending" />
            </el-select>
            <el-button type="primary" @click="loadLogs(1)">查询</el-button>
          </div>
        </div>
      </template>
      <el-table :data="logs" v-loading="loading" style="width:100%">
        <el-table-column prop="phone" label="手机号" width="140" />
        <el-table-column prop="code" label="验证码" width="100" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="ip" label="IP地址" width="140" />
        <el-table-column prop="expire_at" label="验证码过期时间" width="180" />
        <el-table-column prop="verified_at" label="验证时间" width="180" />
        <el-table-column prop="created_at" label="发送时间" width="180" />
        <el-table-column prop="error_msg" label="错误信息" show-overflow-tooltip />
      </el-table>
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="total, prev, pager, next"
        style="margin-top:16px;justify-content:flex-end;"
        @current-change="loadLogs"
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import request from '@/api/request'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'

const stats = reactive({ total: 0, success: 0, failed: 0, daily_stats: [] as any[] })
const logs = ref<any[]>([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const search = reactive({ phone: '', status: '' })
const chartRef = ref<HTMLElement | null>(null)
let chartInstance: echarts.ECharts | null = null

const statusText = (status: string) => {
  const map: Record<string, string> = { success: '成功', failed: '失败', pending: '发送中' }
  return map[status] || status
}

const statusType = (status: string) => {
  const map: Record<string, any> = { success: 'success', failed: 'danger', pending: 'info' }
  return map[status] || 'info'
}

async function loadStats() {
  try {
    const res: any = await request.get('/admin/sms/stats/')
    Object.assign(stats, res)
    initChart()
  } catch {
    ElMessage.error('加载统计失败')
  }
}

async function loadLogs(p = 1) {
  loading.value = true
  page.value = p
  try {
    const res: any = await request.get('/admin/sms/logs/', {
      params: {
        page: p,
        page_size: pageSize.value,
        phone: search.phone,
        status: search.status,
      }
    })
    logs.value = res.results || []
    total.value = res.total || 0
  } catch {
    ElMessage.error('加载记录失败')
  } finally {
    loading.value = false
  }
}

function initChart() {
  if (!chartRef.value) return
  if (chartInstance) chartInstance.dispose()
  chartInstance = echarts.init(chartRef.value)
  const dates = stats.daily_stats.map((item: any) => item.date)
  const totals = stats.daily_stats.map((item: any) => item.total)
  const successes = stats.daily_stats.map((item: any) => item.success)
  const faileds = stats.daily_stats.map((item: any) => item.failed)

  chartInstance.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['总数', '成功', '失败'] },
    xAxis: { type: 'category', data: dates },
    yAxis: { type: 'value', minInterval: 1 },
    series: [
      { name: '总数', type: 'line', data: totals, smooth: true },
      { name: '成功', type: 'bar', data: successes },
      { name: '失败', type: 'bar', data: faileds },
    ],
  })
}

onMounted(() => {
  loadStats()
  loadLogs(1)
  window.addEventListener('resize', () => chartInstance?.resize())
})

onUnmounted(() => {
  chartInstance?.dispose()
})
</script>

<template>
  <div>
    <h2 style="margin-bottom:20px;color:#1A1A2E;">数据仪表盘</h2>
    <el-row :gutter="20">
      <el-col :span="6" v-for="card in cards" :key="card.label">
        <el-card shadow="hover" class="stat-card" style="text-align:center;">
          <div :style="{fontSize:'28px',fontWeight:'700',color:'#FF6B35',cursor:card.route?'pointer':'default',textDecoration:card.route?'underline':'none'}" @click="goTo(card.route)">{{ card.value }}</div>
          <div style="color:#8E8E9A;margin-top:8px;">{{ card.label }}</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表区 -->
    <el-row :gutter="20" style="margin-top:20px;">
      <el-col :span="12">
        <el-card>
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span>教师增长趋势</span>
              <el-radio-group v-model="growthPeriod" size="small" @change="loadGrowth">
                <el-radio-button value="day">按天</el-radio-button>
                <el-radio-button value="month">按月</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="growthChartRef" style="height:300px;"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span>学生增长趋势</span>
              <el-radio-group v-model="studentPeriod" size="small" @change="loadStudentGrowth">
                <el-radio-button value="day">按天</el-radio-button>
                <el-radio-button value="month">按月</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="studentChartRef" style="height:300px;"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top:20px;">
      <el-col :span="12">
        <el-card>
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span>网址访问量</span>
              <el-radio-group v-model="accessPeriod" size="small" @change="loadAccess">
                <el-radio-button value="day">按天</el-radio-button>
                <el-radio-button value="month">按月</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="accessChartRef" style="height:300px;"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top:20px;">
      <el-col :span="12">
        <el-card>
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span>营收趋势</span>
              <el-radio-group v-model="revenuePeriod" size="small" @change="loadRevenue">
                <el-radio-button value="day">按天</el-radio-button>
                <el-radio-button value="month">按月</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="revenueChartRef" style="height:300px;"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span>订单趋势</span>
              <el-radio-group v-model="orderPeriod" size="small" @change="loadOrderGrowth">
                <el-radio-button value="day">按天</el-radio-button>
                <el-radio-button value="month">按月</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="orderChartRef" style="height:300px;"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top:20px;">
      <el-col :span="12">
        <el-card header="活跃教师 TOP10">
          <el-table :data="topTeachers" size="small" max-height="360" border>
            <el-table-column type="index" label="排名" width="60"  resizable/>
            <el-table-column prop="real_name" label="教师"  resizable/>
            <el-table-column prop="course_count" label="授课节数" width="90"  resizable/>
            <el-table-column label="评分" width="80" resizable>
              <template #default="{ row }">⭐ {{ row.avg_rating }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card header="科目供需对比">
          <div ref="subjectChartRef" style="height:360px;"></div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import request from '@/api/request'
import * as echarts from 'echarts'

const router = useRouter()

function goTo(route: string | null) {
  if (route) router.push(route)
}

const cards = ref<{label:string,value:any,route:string|null}[]>([
  { label: '总用户', value: 0, route: '/users' },
  { label: '认证教师', value: 0, route: '/teachers' },
  { label: '总营收', value: '¥0', route: '/settlements' },
  { label: '订单总数', value: 0, route: '/orders' },
])
const topTeachers = ref<any[]>([])

const growthPeriod = ref('day')
const studentPeriod = ref('day')
const revenuePeriod = ref('day')
const orderPeriod = ref('day')
const accessPeriod = ref('day')
const growthChartRef = ref()
const studentChartRef = ref()
const revenueChartRef = ref()
const orderChartRef = ref()
const subjectChartRef = ref()
const accessChartRef = ref()
let growthChart: echarts.ECharts | null = null
let studentChart: echarts.ECharts | null = null
let revenueChart: echarts.ECharts | null = null
let orderChart: echarts.ECharts | null = null
let subjectChart: echarts.ECharts | null = null
let accessChart: echarts.ECharts | null = null

onMounted(async () => {
  try {
    const res = await request.get('/admin/dashboard/')
    cards.value = [
      { label: '总用户', value: res.user_stats?.total || 0, route: '/users' },
      { label: '认证教师', value: res.user_stats?.teacher_approved || 0, route: '/teachers' },
      { label: '总营收', value: `¥${res.order_stats?.total_revenue || 0}`, route: '/settlements' },
      { label: '订单总数', value: res.order_stats?.total_orders || 0, route: '/orders' },
    ]
  } catch { }

  await loadGrowth()
  await loadStudentGrowth()
  await loadAccess()
  await loadRevenue()
   await loadOrderGrowth()
   await loadSubjects()
  await loadTopTeachers()
})

async function loadGrowth() {
  try {
    const res = await request.get('/admin/dashboard/growth/', { params: { period: growthPeriod.value, days: 30, role: 'teacher' } })
    await nextTick()
    if (!growthChart) growthChart = echarts.init(growthChartRef.value)
    growthChart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: (res.data || []).map((d: any) => d.date) },
      yAxis: { type: 'value' },
      series: [{ type: 'line', data: (res.data || []).map((d: any) => d.count), smooth: true, areaStyle: { opacity: 0.15 } }],
      grid: { left: 40, right: 20, top: 10, bottom: 30 },
    })
  } catch { }
}

async function loadStudentGrowth() {
  try {
    const res = await request.get('/admin/dashboard/growth/', { params: { period: studentPeriod.value, days: 30, role: 'student' } })
    await nextTick()
    if (!studentChart) studentChart = echarts.init(studentChartRef.value)
    studentChart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: (res.data || []).map((d: any) => d.date) },
      yAxis: { type: 'value' },
      series: [{ type: 'line', data: (res.data || []).map((d: any) => d.count), smooth: true, areaStyle: { opacity: 0.15 }, color: '#52C41A' }],
      grid: { left: 40, right: 20, top: 10, bottom: 30 },
    })
  } catch { }
}

async function loadRevenue() {
  try {
    const res = await request.get('/admin/dashboard/revenue/', { params: { period: revenuePeriod.value, days: 30 } })
    await nextTick()
    if (!revenueChart) revenueChart = echarts.init(revenueChartRef.value)
    revenueChart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: (res.data || []).map((d: any) => d.date) },
      yAxis: { type: 'value' },
      legend: { data: ['订单金额', '佣金'] },
      series: [
        { name: '订单金额', type: 'bar', data: (res.data || []).map((d: any) => d.amount), barMaxWidth: 20 },
        { name: '佣金', type: 'bar', data: (res.data || []).map((d: any) => d.commission), barMaxWidth: 20 },
      ],
      grid: { left: 40, right: 20, top: 30, bottom: 30 },
    })
  } catch { }
}

async function loadOrderGrowth() {
  try {
    const res = await request.get('/admin/dashboard/orders/', { params: { period: orderPeriod.value, days: 30 } })
    await nextTick()
    if (!orderChart) orderChart = echarts.init(orderChartRef.value)
    orderChart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: (res.data || []).map((d: any) => d.date) },
      yAxis: { type: 'value' },
      series: [{ type: 'line', data: (res.data || []).map((d: any) => d.count), smooth: true, areaStyle: { opacity: 0.15 }, color: '#FA8C16' }],
      grid: { left: 40, right: 20, top: 10, bottom: 30 },
    })
  } catch { }
}

async function loadSubjects() {
  try {
    const res = await request.get('/admin/dashboard/subject-stats/')
    await nextTick()
    if (!subjectChart) subjectChart = echarts.init(subjectChartRef.value)
    subjectChart.setOption({
      tooltip: { trigger: 'item' },
      legend: { orient: 'vertical', left: 10, top: 40 },
      series: [
        {
          name: '需求端', type: 'pie', radius: ['40%', '65%'], center: ['30%', '50%'],
          data: (res.demand || []).map((d: any) => ({ name: d.subject, value: d.count })),
          label: { formatter: '{b}' },
        },
        {
          name: '供给端', type: 'pie', radius: ['40%', '65%'], center: ['70%', '50%'],
          data: (res.supply || []).map((d: any) => ({ name: d.subject, value: d.count })),
          label: { formatter: '{b}' },
        },
      ],
    })
  } catch { }
}

async function loadTopTeachers() {
  try {
    const res = await request.get('/admin/dashboard/top-teachers/', { params: { days: 30, limit: 10 } })
    topTeachers.value = res.data || []
  } catch { }
}

async function loadAccess() {
  try {
    const res = await request.get('/admin/dashboard/access-logs/', { params: { period: accessPeriod.value, days: 30 } })
    await nextTick()
    if (!accessChart) accessChart = echarts.init(accessChartRef.value)
    accessChart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: (res.data || []).map((d: any) => d.date) },
      yAxis: { type: 'value' },
      series: [{ type: 'line', data: (res.data || []).map((d: any) => d.count), smooth: true, areaStyle: { opacity: 0.15 }, color: '#722ED1' }],
      grid: { left: 40, right: 20, top: 10, bottom: 30 },
    })
  } catch { }
}
</script>

<style scoped>
.stat-card-row { display: flex; flex-wrap: wrap; }
.stat-card-col { display: flex; }
.stat-card {
  flex: 1;
  margin-bottom: 16px;
  border-radius: 10px;
}
</style>

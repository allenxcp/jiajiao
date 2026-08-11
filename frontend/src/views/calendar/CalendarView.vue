<template>
  <div class="page-container">
    <h2>我的课表</h2>
    <div style="display:flex;gap:12px;margin-bottom:16px;">
      <el-button @click="changeWeek(-1)">上一周</el-button>
      <span style="font-size:16px;font-weight:600;">{{ weekStart }} ~ {{ weekEnd }}</span>
      <el-button @click="changeWeek(1)">下一周</el-button>
    </div>
    <el-calendar v-model="currentDate">
      <template #date-cell="{ date, isSelected }">
        <div :class="['cal-cell', hasAppointment(date) ? 'has-course' : '']">
          {{ date.getDate() }}
          <div v-if="hasAppointment(date)" class="course-dot"></div>
        </div>
      </template>
    </el-calendar>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import request from '@/api/request'

const appointments = ref<any[]>([])
const weekOffset = ref(0)

const weekStart = computed(() => {
  const d = new Date(); d.setDate(d.getDate() - d.getDay() + 1 + weekOffset.value * 7)
  return d.toISOString().split('T')[0]
})
const weekEnd = computed(() => {
  const d = new Date(weekStart.value); d.setDate(d.getDate() + 6)
  return d.toISOString().split('T')[0]
})

function hasAppointment(date: Date) {
  const ds = date.toISOString().split('T')[0]
  return appointments.value.some(a => a.start_time?.startsWith(ds))
}
function changeWeek(n: number) { weekOffset.value += n }

onMounted(async () => {
  try { const res = await request.get('/appointments/calendar/'); appointments.value = res.results || [] } catch {}
})
</script>
<style scoped>
.page-container{padding:20px;background:#fff;border-radius:12px;}
.cal-cell{position:relative;}
.course-dot{width:6px;height:6px;background:#FF6B35;border-radius:50%;position:absolute;bottom:2px;left:50%;transform:translateX(-50%);}
.has-course{background:#FFF3ED;border-radius:50%;font-weight:600;}
</style>

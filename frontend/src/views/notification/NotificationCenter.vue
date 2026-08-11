<template>
  <div class="page-container">
    <h2>消息中心</h2>
    <el-button size="small" type="text" @click="markAll" style="margin-bottom:12px;">全部已读</el-button>
    <el-timeline v-if="notifications.length">
      <el-timeline-item v-for="n in notifications" :key="n.id" :timestamp="n.created_at?.replace('T',' ').substring(0,19)" placement="top"
        :color="n.is_read?'#ccc':'#FF6B35'">
        <strong :style="{color:n.is_read?'#999':'#333'}">{{ n.title }}</strong>
        <p :style="{color:n.is_read?'#999':'#666'}">{{ n.content }}</p>
        <el-tag size="small" v-if="!n.is_read" type="danger">新</el-tag>
      </el-timeline-item>
    </el-timeline>
    <p v-else style="color:#999;text-align:center;padding:60px;">暂无消息</p>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import request from '@/api/request'
const notifications = ref<any[]>([])

onMounted(async () => {
  try { const res = await request.get('/notifications/'); notifications.value = res.results||res||[] } catch {}
})

async function markAll() {
  try { await request.put('/notifications/mark-all-read/'); notifications.value.forEach(n => n.is_read = true) } catch {}
}
</script>
<style scoped>.page-container{padding:20px;max-width:700px;margin:0 auto;}</style>

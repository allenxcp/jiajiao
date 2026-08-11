<template>
  <div class="page-container">
    <h2>我的收藏</h2>
    <el-row :gutter="16">
      <el-col :span="6" v-for="t in teachers" :key="t.id">
        <el-card shadow="hover" @click="$router.push(`/teachers/${t.id}`)" style="cursor:pointer;margin-bottom:16px;">
          <div class="teacher-avatar">
            <img v-if="t.avatar" :src="t.avatar" style="width:60px;height:60px;border-radius:50%;object-fit:cover;" />
            <span v-else style="font-size:28px;">👤</span>
          </div>
          <h4 style="margin:8px 0 4px;">{{ t.display_name || t.username }}</h4>
          <p style="color:#FF6B35;font-size:14px;">¥{{ t.price_min }}~{{ t.price_max }}/时</p>
          <p style="color:#999;font-size:12px;">⭐ {{ t.avg_rating || 0 }}</p>
        </el-card>
      </el-col>
    </el-row>
    <p v-if="!teachers.length" style="color:#999;text-align:center;padding:60px;">还没有收藏教师</p>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { favoriteApi } from '@/api/order'
const teachers = ref<any[]>([])
const loading = ref(false)
onMounted(async () => {
  loading.value = true
  try {
    const res: any = await favoriteApi.list()
    teachers.value = res.results || res || []
  } catch {
    teachers.value = []
  } finally {
    loading.value = false
  }
})
</script>
<style scoped>.page-container{padding:20px;}.teacher-avatar{display:flex;justify-content:center;margin-bottom:8px;}</style>

<template>
  <div class="page-container">
    <h2>评价教师</h2>
    <div style="margin:20px 0;text-align:center;">
      <h3 style="margin-bottom:16px;">{{ teacherName }}</h3>
      <el-rate v-model="rating" show-text :texts="['非常差','差','一般','好','非常好']" style="font-size:32px;" />
    </div>
    <div style="max-width:500px;margin:0 auto;">
      <el-form @submit.prevent="submit">
        <el-form-item label="评价标签">
          <el-checkbox-group v-model="tags">
            <el-checkbox v-for="t in tagOptions" :key="t" :label="t" :value="t" style="margin-right:12px;" />
          </el-checkbox-group>
        </el-form-item>
        <el-form-item label="评价内容">
          <el-input v-model="content" type="textarea" :rows="3" placeholder="分享您的上课体验..." />
        </el-form-item>
        <el-form-item>
          <el-checkbox v-model="isAnonymous">匿名评价</el-checkbox>
        </el-form-item>
        <el-button type="primary" native-type="submit" style="width:100%;" :loading="submitting">提交评价</el-button>
      </el-form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import request from '@/api/request'
import { ElMessage } from 'element-plus'
const route = useRoute(); const router = useRouter()
const rating = ref(5); const tags = ref<string[]>([]); const content = ref(''); const isAnonymous = ref(false); const submitting = ref(false)
const teacherName = ref('')
const tagOptions = ['教学耐心','讲解清晰','方法独特','课堂生动','认真负责','循循善诱']

onMounted(async () => {
  const orderId = route.query.order_id
  if (orderId) {
    try { const r = await request.get(`/orders/${orderId}/`); teacherName.value = r.teacher_display_name || r.teacher_name || '' } catch {}
  }
})
async function submit() {
  submitting.value = true
  try {
    await request.post('/reviews/', { rating: rating.value, content: content.value, tags: tags.value, is_anonymous: isAnonymous.value, order_id: route.query.order_id })
    ElMessage.success('评价提交成功'); router.back()
  } catch (e: any) { ElMessage.error(e?.response?.data?.message || '提交失败') }
  submitting.value = false
}
</script>
<style scoped>.page-container{padding:20px;background:#fff;border-radius:12px;max-width:600px;margin:0 auto;}</style>

<template>
  <div class="page">
    <van-nav-bar title="教师入驻" left-arrow @click-left="$router.back()" />
    <div class="header">
      <h2>成为平台教师</h2>
      <p>灵活时间 · 稳定收入 · 在家授课</p>
    </div>
    <van-form @submit="onSubmit" class="form">
      <van-cell-group inset title="基本信息">
        <van-field v-model="form.username" label="真实姓名" placeholder="请输入真实姓名" required />
        <van-field v-model="form.education" label="学历" placeholder="如：本科、硕士" />
        <van-field v-model="form.graduate_school" label="毕业院校" placeholder="请输入毕业院校" />
        <van-field v-model="form.major" label="专业" placeholder="请输入专业" />
      </van-cell-group>
      <van-cell-group inset title="教学信息">
        <van-field v-model="subjectsStr" label="擅长科目" placeholder="数学、英语、物理（逗号分隔）" />
        <van-field v-model="gradesStr" label="适合年级" placeholder="小学、初中、高中（逗号分隔）" />
        <van-field v-model="form.price_min" label="最低价格" type="number" placeholder="元/时" required />
        <van-field v-model="form.teaching_experience" label="教学经验" type="textarea" rows="3" placeholder="描述你的教学经验..." />
        <van-field v-model="form.introduction" label="个人简介" type="textarea" rows="3" placeholder="介绍你自己..." />
      </van-cell-group>
      <div style="padding: 16px;">
        <van-button round block type="primary" native-type="submit" :loading="submitting">提交申请</van-button>
      </div>
    </van-form>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { teacherApi } from '@/api/user'
import { showToast } from 'vant'

const router = useRouter()
const submitting = ref(false)
const subjectsStr = ref('')
const gradesStr = ref('')
const form = reactive({
  username: '', education: '', graduate_school: '', major: '',
  price_min: '', teaching_experience: '', introduction: '',
  subjects: [] as string[], grade_levels: [] as string[],
})

async function onSubmit() {
  form.subjects = subjectsStr.value.split(/[,，]/).map(s => s.trim()).filter(Boolean)
  form.grade_levels = gradesStr.value.split(/[,，]/).map(s => s.trim()).filter(Boolean)
  if (!form.username || !form.price_min) { showToast('请填写必填项'); return }
  submitting.value = true
  try {
    await teacherApi.apply(form)
    showToast('申请已提交，请等待审核')
    router.push('/')
  } catch (e: any) {
    showToast(e?.response?.data?.message || '提交失败')
  } finally { submitting.value = false }
}
</script>

<style scoped>
.page { min-height: 100vh; background: #F5F6FA; }
.header { text-align: center; padding: 24px; background: linear-gradient(135deg, #FF6B35, #FF8C5A); color: #fff; }
.header h2 { font-size: 22px; font-weight: 700; }
.header p { font-size: 14px; opacity: 0.9; margin-top: 6px; }
.form { padding: 16px 0 40px; }
</style>

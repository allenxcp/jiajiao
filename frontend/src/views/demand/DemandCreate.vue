<template>
  <div class="demand-create-page">
    <!-- Header -->
    <header class="page-header">
      <button class="back-btn" @click="$router.back()">← 返回</button>
      <h1 class="page-title">发布辅导需求</h1>
      <div class="placeholder"></div>
    </header>

    <!-- Form Container -->
    <div class="form-container">
      <form @submit.prevent="onSubmit" class="demand-form">
        <!-- Section 1: Basic Info -->
        <section class="form-section">
          <h2 class="section-title">辅导信息</h2>
          
          <div class="form-group">
            <label class="form-label">辅导科目 <span class="required">*</span></label>
            <select v-model="form.subject" class="form-select">
              <option value="">请选择科目</option>
              <option value="数学">数学</option>
              <option value="英语">英语</option>
              <option value="物理">物理</option>
              <option value="化学">化学</option>
              <option value="语文">语文</option>
              <option value="编程">编程</option>
              <option value="其他">其他</option>
            </select>
          </div>

          <div class="form-group">
            <label class="form-label">年级 <span class="required">*</span></label>
            <select v-model="form.grade_level" class="form-select">
              <option value="">请选择年级</option>
              <option value="小学">小学</option>
              <option value="初一">初一</option>
              <option value="初二">初二</option>
              <option value="初三">初三</option>
              <option value="高一">高一</option>
              <option value="高二">高二</option>
              <option value="高三">高三</option>
              <option value="大学">大学</option>
            </select>
          </div>

          <div class="form-group">
            <label class="form-label">需求描述</label>
            <textarea 
              v-model="form.description" 
              class="form-textarea" 
              placeholder="请描述孩子的学习情况、薄弱环节、期望目标等..."
              rows="4"
            ></textarea>
          </div>
        </section>

        <!-- Section 2: Budget & Time -->
        <section class="form-section">
          <h2 class="section-title">预算与时间</h2>
          
          <div class="form-group budget-group">
            <label class="form-label">预算范围（元/时）</label>
            <div class="budget-inputs">
              <div class="budget-item">
                <select v-model="form.budget_min" class="form-select budget-select">
                  <option value="">起</option>
                  <option v-for="v in budgetOptions" :key="'min-'+v" :value="v">{{ v }}</option>
                </select>
              </div>
              <span class="budget-separator">-</span>
              <div class="budget-item">
                <select v-model="form.budget_max" class="form-select budget-select">
                  <option value="">止</option>
                  <option v-for="v in budgetOptions" :key="'max-'+v" :value="v">{{ v }}</option>
                </select>
              </div>
              <span class="budget-unit">元/时</span>
            </div>
          </div>

          <div class="form-group">
            <label class="form-label">期望上课时间</label>
            <div class="time-options">
              <label 
                v-for="time in timeOptions" 
                :key="time.value"
                :class="['time-option', selectedTimes.includes(time.value) ? 'active' : '']"
                @click="toggleTime(time.value)"
              >
                <input type="checkbox" :value="time.value" v-model="selectedTimes" />
                <span>{{ time.label }}</span>
              </label>
            </div>
          </div>
        </section>

        <!-- Submit Button -->
        <div class="submit-section">
          <button type="submit" class="btn btn-primary btn-large btn-block" :disabled="submitting">
            {{ submitting ? '发布中...' : '发布需求' }}
          </button>
          <p class="submit-tip">发布后系统将为您推荐合适的教师</p>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { demandApi } from '@/api/demand'

const router = useRouter()
const submitting = ref(false)
const selectedTimes = ref<string[]>([])

const budgetOptions = Array.from({ length: 50 }, (_, i) => (i + 1) * 10)

const form = reactive({
  subject: '',
  grade_level: '',
  description: '',
  budget_min: '',
  budget_max: ''
})

const timeOptions = [
  { label: '周一晚上', value: '周一晚上' },
  { label: '周二晚上', value: '周二晚上' },
  { label: '周三晚上', value: '周三晚上' },
  { label: '周四晚上', value: '周四晚上' },
  { label: '周五晚上', value: '周五晚上' },
  { label: '周六上午', value: '周六上午' },
  { label: '周六下午', value: '周六下午' },
  { label: '周六晚上', value: '周六晚上' },
  { label: '周日上午', value: '周日上午' },
  { label: '周日下午', value: '周日下午' },
  { label: '周日晚上', value: '周日晚上' },
]

function toggleTime(value: string) {
  const index = selectedTimes.value.indexOf(value)
  if (index > -1) {
    selectedTimes.value.splice(index, 1)
  } else {
    selectedTimes.value.push(value)
  }
}

async function onSubmit() {
  if (!form.subject || !form.grade_level) {
    alert('请填写必填项')
    return
  }
  
  submitting.value = true
  try {
    await demandApi.create({
      ...form,
      budget_min: form.budget_min ? Number(form.budget_min) : null,
      budget_max: form.budget_max ? Number(form.budget_max) : null,
      preferred_time: selectedTimes.value,
    })
    alert('需求发布成功')
    router.push('/demands')
  } catch (e: any) {
    alert(e?.response?.data?.message || '发布失败')
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.demand-create-page {
  min-height: 100vh;
  background: #F3F4F6;
}

/* Header */
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0,0,0,0.05);
}
.back-btn {
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #F3F4F6;
  border: none;
  border-radius: 10px;
  font-size: 18px;
  cursor: pointer;
}
.page-title {
  font-size: 18px;
  font-weight: 600;
  color: #1F2937;
}
.placeholder {
  width: 40px;
}

/* Form Container */
.form-container {
  padding: 24px 20px;
}

/* Form Sections */
.form-section {
  background: #fff;
  border-radius: 16px;
  padding: 24px;
  margin-bottom: 20px;
}
.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #1F2937;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid #E5E7EB;
}

/* Form Groups */
.form-group {
  margin-bottom: 20px;
}
.form-group:last-child {
  margin-bottom: 0;
}
.form-label {
  display: block;
  font-size: 14px;
  font-weight: 500;
  color: #4B5563;
  margin-bottom: 8px;
}
.required {
  color: #EF4444;
}
.form-input, .form-select, .form-textarea {
  width: 100%;
  padding: 14px 16px;
  border: 1px solid #E5E7EB;
  border-radius: 10px;
  font-size: 15px;
  outline: none;
  transition: border-color 0.2s;
  box-sizing: border-box;
}
.form-input:focus, .form-select:focus, .form-textarea:focus {
  border-color: #2563EB;
}
.form-input::placeholder, .form-textarea::placeholder {
  color: #9CA3AF;
}
.form-textarea {
  resize: vertical;
}

/* Budget Group */
.budget-group {
  margin-bottom: 20px;
}
.budget-inputs {
  display: flex;
  align-items: center;
  gap: 12px;
}
.budget-item {
  flex: 1;
}
.budget-select {
  width: 100%;
}
.budget-separator {
  font-size: 18px;
  color: #9CA3AF;
}
.budget-unit {
  font-size: 14px;
  color: #6B7280;
}

/* Time Options */
.time-options {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.time-option {
  display: flex;
  align-items: center;
  padding: 10px 16px;
  border: 1px solid #E5E7EB;
  border-radius: 8px;
  font-size: 14px;
  color: #4B5563;
  cursor: pointer;
  transition: all 0.2s;
}
.time-option:hover {
  border-color: #2563EB;
}
.time-option.active {
  background: #EFF6FF;
  border-color: #2563EB;
  color: #2563EB;
}
.time-option input {
  display: none;
}

/* Submit Section */
.submit-section {
  margin-top: 24px;
}
.btn-block {
  width: 100%;
}
.btn-large {
  padding: 16px;
  font-size: 16px;
}
.submit-tip {
  text-align: center;
  font-size: 13px;
  color: #9CA3AF;
  margin-top: 12px;
}
</style>
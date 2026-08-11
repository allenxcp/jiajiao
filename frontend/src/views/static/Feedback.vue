<template>
  <div class="feedback-page">
    <div class="page-header">
      <h1>意见反馈</h1>
      <p>您的反馈是我们进步的动力，感谢您的宝贵意见</p>
    </div>

    <el-form :model="form" :rules="rules" ref="formRef" class="feedback-form">
      <el-form-item label="反馈内容" prop="content">
        <el-input
          v-model="form.content"
          type="textarea"
          :rows="8"
          placeholder="请详细描述您的问题或建议（至少10个字符）"
        />
      </el-form-item>

      <el-form-item label="联系方式（选填）" prop="contact">
        <el-input
          v-model="form.contact"
          placeholder="手机号或邮箱，方便我们联系您"
        />
      </el-form-item>

      <el-form-item>
        <el-button type="primary" @click="submit" :loading="submitting">提交反馈</el-button>
        <el-button @click="reset">重置</el-button>
      </el-form-item>
    </el-form>

    <el-dialog v-model="showSuccess" title="提交成功" width="400px">
      <p>感谢您的反馈！我们会认真处理您的意见，如有需要会尽快与您联系。</p>
      <template #footer>
        <el-button @click="showSuccess = false">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '@/api/request'

const router = useRouter()
const formRef = ref()
const submitting = ref(false)
const showSuccess = ref(false)

const form = reactive({
  content: '',
  contact: '',
})

const rules = {
  content: [
    { required: true, message: '请填写反馈内容', trigger: 'blur' },
    { min: 10, message: '反馈内容至少需要10个字符', trigger: 'blur' },
  ],
}

async function submit() {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (!valid) return

    submitting.value = true
    try {
      await request.post('/feedback/', form)
      showSuccess.value = true
      form.content = ''
      form.contact = ''
    } catch (error: any) {
      ElMessage.error(error.response?.data?.message || '提交失败，请稍后重试')
    }
    submitting.value = false
  })
}

function reset() {
  form.content = ''
  form.contact = ''
  if (formRef.value) {
    formRef.value.resetFields()
  }
}
</script>

<style scoped>
.feedback-page {
  max-width: 700px;
  margin: 0 auto;
  padding: 30px 20px;
}

.page-header {
  text-align: center;
  margin-bottom: 40px;
}

.page-header h1 {
  font-size: 28px;
  color: #1a1a2e;
  margin-bottom: 10px;
}

.page-header p {
  color: #8e8e9a;
  font-size: 14px;
}

.feedback-form {
  background: #fff;
  padding: 30px;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.feedback-form :deep(.el-form-item__label) {
  font-weight: 600;
  color: #333;
}

.feedback-form :deep(.el-textarea__inner) {
  font-size: 14px;
  line-height: 1.6;
  padding: 12px;
}

.feedback-form :deep(.el-input__inner) {
  font-size: 14px;
  padding: 12px;
}

.feedback-form :deep(.el-button--primary) {
  width: 160px;
}

.feedback-form :deep(.el-button) {
  padding: 10px 24px;
}
</style>

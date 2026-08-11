<template>
  <div class="login-container">
    <div class="login-card">
      <h1 class="login-title">家教撮合平台</h1>
      <p class="login-subtitle">管理后台</p>
      <el-form @submit.prevent="handleLogin" :model="form" :rules="rules" ref="formRef">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="用户名" size="large" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="密码" size="large" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" :loading="loading" native-type="submit" style="width:100%;">
            {{ loading ? '登录中...' : '登录' }}
          </el-button>
        </el-form-item>
        <p v-if="error" style="color:#F56C6C;text-align:center;margin:0;">{{ error }}</p>
      </el-form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import request from '@/api/request'
import { ElMessage } from 'element-plus'

const router = useRouter()
const formRef = ref()
const loading = ref(false)
const error = ref('')

const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function handleLogin() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  error.value = ''
  try {
    const res = await request.post('/admin/auth/login/', {
      username: form.username,
      password: form.password,
    })
    localStorage.setItem('admin_token', res.token)
    if (res.user) {
      localStorage.setItem('admin_user', JSON.stringify(res.user))
    }
    ElMessage.success('登录成功')
    router.push('/')
  } catch (e: any) {
    error.value = e?.response?.data?.message || '登录失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
.login-card {
  background: #fff;
  border-radius: 16px;
  padding: 48px 40px;
  width: 400px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
}
.login-title {
  text-align: center;
  font-size: 26px;
  font-weight: 700;
  color: #1a1a2e;
  margin: 0 0 4px;
}
.login-subtitle {
  text-align: center;
  color: #8e8e9a;
  margin: 0 0 36px;
  font-size: 14px;
}
</style>

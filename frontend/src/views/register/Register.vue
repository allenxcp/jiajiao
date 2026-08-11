<template>
  <div class="register-page">
    <div class="bg-pattern"></div>
    
    <div class="register-container">
      <div class="left-panel">
        <div class="brand-section">
          <img src="/logo_white.png" alt="高迪家教1对1" class="brand-logo" />
          <p class="brand-desc">在线一对一 · 发现好老师</p>
        </div>
        <div class="features">
          <div class="feature-item">
            <span class="feature-icon">✅</span>
            <span>实名认证教师</span>
          </div>
          <div class="feature-item">
            <span class="feature-icon">🔒</span>
            <span>安全支付保障</span>
          </div>
          <div class="feature-item">
            <span class="feature-icon">⭐</span>
            <span>优质教学服务</span>
          </div>
        </div>
      </div>

      <div class="right-panel">
        <div class="form-container">
          <h1 class="card-title">登录/注册</h1>

          <form @submit.prevent="onRegister" class="register-form">
            <div class="form-group">
              <div class="input-wrapper">
                <span class="input-icon">📱</span>
                <span class="area-code">+86</span>
                <input 
                  v-model="registerForm.phone" 
                  type="tel" 
                  maxlength="11"
                  placeholder="请输入您的手机号"
                  class="form-input"
                />
              </div>
            </div>

            <div class="form-group">
              <div class="input-wrapper">
                <span class="input-icon">✉️</span>
                <input 
                  v-model="registerForm.code" 
                  type="text" 
                  maxlength="6"
                  placeholder="请输入您的验证码"
                  class="form-input code-input"
                />
              </div>
              <button type="button" class="code-btn" :disabled="countdown > 0 || !registerForm.phone" @click="sendSms">
                {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
              </button>
            </div>

            <a href="#" class="forgot-link">忘记密码</a>

            <button type="submit" class="submit-btn" :disabled="loading">
              {{ loading ? '登录中...' : '注册/登录' }}
            </button>

            <p class="auto-login-hint">未注册手机验证后自动登录</p>

            <p class="agreement-hint">
              点击注册/登录表示已阅读并同意<a href="#">《高迪用户协议》</a>和<a href="#">《高迪隐私政策》</a>
            </p>
          </form>

        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { authApi } from '@/api/user'

const router = useRouter()
const route = useRoute()
const store = useUserStore()
const loading = ref(false)
const countdown = ref(0)

const registerForm = reactive({
  phone: '',
  code: ''
})

async function sendSms() {
  if (!registerForm.phone || registerForm.phone.length < 11) {
    alert('请输入正确的手机号')
    return
  }
  try {
    await authApi.sendSms(registerForm.phone)
    alert('验证码已发送')
    countdown.value = 60
    const timer = setInterval(() => {
      countdown.value--
      if (countdown.value <= 0) clearInterval(timer)
    }, 1000)
  } catch {
    alert('发送失败')
  }
}

async function onRegister() {
  if (!registerForm.phone || registerForm.phone.length < 11) {
    alert('请输入正确的手机号')
    return
  }
  if (!registerForm.code) {
    alert('请输入验证码')
    return
  }

  loading.value = true
  try {
    await store.loginBySms(registerForm.phone, registerForm.code, 'student')
    alert('登录成功')
    const redirect = route.query.redirect as string
    router.push(redirect || '/')
  } catch (e: any) {
    alert(e?.response?.data?.message || '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.register-page {
  min-height: 100vh;
  background: #F3F4F6;
  position: relative;
  overflow: hidden;
}

.bg-pattern {
  position: absolute;
  top: -200px;
  right: -200px;
  width: 500px;
  height: 500px;
  background: radial-gradient(circle, rgba(230,33,41,0.1) 0%, transparent 70%);
  border-radius: 50%;
}

.register-container {
  display: flex;
  max-width: 900px;
  margin: 0 auto;
  min-height: 100vh;
  align-items: center;
  padding: 20px;
}

.left-panel {
  flex: 1;
  padding: 40px;
}
.brand-section {
  margin-bottom: 48px;
}
.brand-logo {
  height: 60px;
  width: auto;
  margin-bottom: 16px;
}
.brand-desc {
  font-size: 16px;
  color: #6B7280;
}
.features {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.feature-item {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 15px;
  color: #4B5563;
}
.feature-icon {
  width: 28px;
  height: 28px;
  background: #FEF2F2;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
}

.right-panel {
  flex: 1;
}
.form-container {
  background: #fff;
  border-radius: 12px;
  padding: 40px 32px;
  box-shadow: 0 10px 40px rgba(0,0,0,0.08);
}

.card-title {
  font-size: 24px;
  font-weight: 700;
  color: #1F2937;
  margin: 0 0 32px;
  text-align: center;
}

.register-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.form-group {
  display: flex;
  flex-direction: column;
}
.input-wrapper {
  display: flex;
  align-items: center;
  padding: 14px 16px;
  border: 1px solid #E5E7EB;
  border-radius: 8px;
  background: #fff;
  transition: border-color 0.2s;
}
.input-wrapper:focus-within {
  border-color: #E62129;
}
.input-icon {
  font-size: 16px;
  margin-right: 10px;
}
.area-code {
  font-size: 14px;
  color: #6B7280;
  margin-right: 10px;
  padding-right: 10px;
  border-right: 1px solid #E5E7EB;
}
.form-input {
  flex: 1;
  border: none;
  outline: none;
  font-size: 15px;
  background: transparent;
}
.form-input::placeholder {
  color: #9CA3AF;
}
.code-input {
  flex: 1;
}

.code-btn {
  align-self: flex-end;
  padding: 10px 24px;
  border: none;
  border-radius: 6px;
  background: #F3F4F6;
  font-size: 14px;
  color: #6B7280;
  cursor: pointer;
  transition: all 0.2s;
}
.code-btn:hover:not(:disabled) {
  background: #E5E7EB;
}
.code-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.forgot-link {
  font-size: 14px;
  color: #E62129;
  text-decoration: none;
  text-align: left;
}

.submit-btn {
  width: 100%;
  padding: 16px;
  border: none;
  border-radius: 8px;
  background: #E62129;
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}
.submit-btn:hover:not(:disabled) {
  background: #DC2626;
}
.submit-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.auto-login-hint {
  font-size: 13px;
  color: #9CA3AF;
  text-align: center;
  margin: 4px 0 0;
}

.agreement-hint {
  font-size: 12px;
  color: #9CA3AF;
  text-align: center;
  margin-top: 8px;
  line-height: 1.6;
}
.agreement-hint a {
  color: #E62129;
  text-decoration: none;
}

.divider {
  display: flex;
  align-items: center;
  gap: 16px;
  margin: 24px 0;
}
.divider::before,
.divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: #E5E7EB;
}
.divider span {
  font-size: 13px;
  color: #9CA3AF;
}

.btn-block {
  width: 100%;
}

@media (max-width: 768px) {
  .register-container {
    flex-direction: column;
    padding: 20px;
  }
  .left-panel {
    padding: 20px;
    text-align: center;
  }
  .features {
    align-items: center;
  }
  .form-container {
    padding: 28px 24px;
  }
}
</style>
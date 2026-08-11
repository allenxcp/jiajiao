<template>
  <div v-if="visible" class="login-modal" @click.self="close">
    <div class="modal-overlay"></div>
    <div class="modal-content">
      <button class="close-btn" @click="close">×</button>
      
      <h2 class="modal-title">登录/注册</h2>
      
      <form @submit.prevent="onSmsLogin" class="login-form">
        <div class="form-group phone-group">
          <div class="input-wrapper">
            <span class="input-icon">📱</span>
            <span class="area-code">+86</span>
            <input 
              v-model="smsForm.phone" 
              type="tel" 
              maxlength="11"
              placeholder="请输入您的手机号"
              class="form-input"
            />
          </div>
        </div>
        
        <div class="form-group code-group">
          <div class="input-wrapper code-wrapper">
            <span class="input-icon">✉️</span>
            <input 
              v-model="smsForm.code" 
              type="text" 
              maxlength="6"
              placeholder="请输入您的验证码"
              class="form-input"
            />
          </div>
          <button type="button" class="code-btn" :disabled="countdown > 0 || !smsForm.phone" @click="sendSms">
            {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
          </button>
        </div>
        
        <div style="display:flex;justify-content:flex-end;align-items:center;margin-top:8px;">
          <el-checkbox v-model="rememberMe" size="small" style="color:#888;">7天自动登录</el-checkbox>
        </div>
        
        <div class="role-selector">
          <label :class="['role-option', { active: smsForm.role === 'student' }]">
            <input type="radio" v-model="smsForm.role" value="student" />
            <span>学员</span>
          </label>
          <label :class="['role-option', { active: smsForm.role === 'teacher' }]">
            <input type="radio" v-model="smsForm.role" value="teacher" />
            <span>老师</span>
          </label>
        </div>
        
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
</template>

<script setup lang="ts">
import { ref, reactive, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { authApi } from '@/api/user'
import { useLoginModal } from '@/composables/useLoginModal'

const props = defineProps<{ visible: boolean }>()
const emit = defineEmits<{ (e: 'close'): void }>()

const store = useUserStore()
const router = useRouter()
const { getRedirect, closeLoginModal: closeModal, loginRole } = useLoginModal()

const loading = ref(false)
const countdown = ref(0)

const smsForm = reactive({ phone: '', code: '', role: 'student' })
const rememberMe = ref(localStorage.getItem('remember_me') === '1')

watch(() => props.visible, (val) => {
  if (val) {
    smsForm.phone = ''
    smsForm.code = ''
    smsForm.role = loginRole.value
    countdown.value = 0
    rememberMe.value = localStorage.getItem('remember_me') === '1'
  }
})

function close() {
  emit('close')
}

function isValidPhone(phone: string): boolean {
  return /^1[3-9]\d{9}$/.test(phone)
}

async function sendSms() {
  if (!isValidPhone(smsForm.phone)) {
    alert('请输入正确的11位手机号')
    return
  }
  try {
    await authApi.sendSms(smsForm.phone)
    countdown.value = 60
    const timer = setInterval(() => {
      countdown.value--
      if (countdown.value <= 0) clearInterval(timer)
    }, 1000)
  } catch (e: any) {
    const msg = e?.response?.data?.message || e?.message || '发送失败'
    alert(msg)
  }
}

async function onSmsLogin() {
  if (!smsForm.phone || smsForm.phone.length < 11) {
    alert('请输入正确的手机号')
    return
  }
  if (!smsForm.code) {
    alert('请输入验证码')
    return
  }
  loading.value = true
  try {
    await store.loginBySms(smsForm.phone, smsForm.code, smsForm.role, rememberMe.value)
    close()
    const role = store.user?.role || 'student'
    router.push(role === 'teacher' ? '/profile/teacher' : '/profile/student')
  } catch (e: any) {
    alert(e?.response?.data?.message || '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
}

.modal-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  backdrop-filter: blur(2px);
}

.modal-content {
  position: relative;
  width: 100%;
  max-width: 420px;
  background: #fff;
  border-radius: 0;
  padding: 0;
  box-shadow: 0 0 0 100vh rgba(0,0,0,0.5);
}

.close-btn {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 32px;
  height: 32px;
  border: none;
  background: transparent;
  font-size: 28px;
  color: #9CA3AF;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 10;
}
.close-btn:hover {
  color: #1F2937;
}

.modal-title {
  font-size: 20px;
  font-weight: 600;
  color: #1F2937;
  margin: 0;
  padding: 32px 32px 24px;
  text-align: center;
}

.login-form {
  display: flex;
  flex-direction: column;
  padding: 24px 32px;
  gap: 0;
}

.form-group {
  margin-bottom: 0;
}

.phone-group {
  margin-bottom: 16px;
}

.input-wrapper {
  display: flex;
  align-items: center;
  padding: 15px 16px;
  border: 1px solid #E5E7EB;
  border-radius: 0;
  background: #fff;
  transition: border-color 0.2s;
}

.input-wrapper:focus-within {
  border-color: #E62129;
}

.input-icon {
  font-size: 16px;
  margin-right: 10px;
  color: #9CA3AF;
}

.area-code {
  font-size: 15px;
  color: #6B7280;
  margin-right: 12px;
  padding-right: 12px;
  border-right: 1px solid #E5E7EB;
  display: flex;
  align-items: center;
  gap: 4px;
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

.code-group {
  display: flex;
  gap: 10px;
}

.code-wrapper {
  flex: 1;
}

.code-btn {
  padding: 0 20px;
  border: 1px solid #E5E7EB;
  border-radius: 0;
  background: #fff;
  font-size: 14px;
  color: #6B7280;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.code-btn:hover:not(:disabled) {
  background: #F9FAFB;
}

.code-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.role-selector {
  display: flex;
  gap: 12px;
  margin-top: 12px;
}

.role-option {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 12px;
  border: 1px solid #E5E7EB;
  border-radius: 0;
  cursor: pointer;
  transition: all 0.2s;
  background: #fff;
}

.role-option.active {
  border-color: #E62129;
  background: #FEF2F2;
}

.role-option input {
  display: none;
}

.role-option span {
  font-size: 14px;
  font-weight: 500;
  color: #6B7280;
}

.role-option.active span {
  color: #E62129;
}

.submit-btn {
  width: 100%;
  padding: 16px;
  border: none;
  border-radius: 0;
  background: #E62129;
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
  margin-top: 20px;
}

.submit-btn:hover:not(:disabled) {
  background: #DC2626;
}

.submit-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.auto-login-hint {
  font-size: 12px;
  color: #9CA3AF;
  text-align: center;
  margin-top: 12px;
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

@media (max-width: 480px) {
  .modal-content {
    margin: 0;
    padding: 0;
    max-width: none;
    width: 100%;
    min-height: 100vh;
  }
  .modal-title {
    padding: 24px 24px 20px;
  }
  .login-form {
    padding: 20px 24px;
  }
}
</style>
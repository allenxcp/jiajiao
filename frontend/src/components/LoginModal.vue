<template>
  <div v-if="visible" class="login-modal" @click.self="close">
    <div class="modal-overlay"></div>
    <div class="modal-content">
      <button class="close-btn" @click="close">×</button>

      <h2 class="modal-title">登录/注册</h2>

      <form @submit.prevent="onSmsLogin" class="login-form">
        <div class="form-group phone-group">
          <div class="input-wrapper">
            <svg class="input-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="2" width="14" height="20" rx="2" ry="2"></rect><line x1="12" y1="18" x2="12.01" y2="18"></line></svg>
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
            <svg class="input-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>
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

        <div class="remember-row">
          <el-checkbox v-model="rememberMe" size="small">7天自动登录</el-checkbox>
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
const { loginRole } = useLoginModal()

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
  z-index: 2000;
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
  background: rgba(0, 0, 0, 0.55);
  backdrop-filter: blur(3px);
}

.modal-content {
  position: relative;
  width: 92%;
  max-width: 420px;
  max-height: 90vh;
  background: #fff;
  border-radius: 16px;
  padding: 0;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.25);
  overflow: hidden;
  overflow-y: auto;
}

.close-btn {
  position: absolute;
  top: 14px;
  right: 14px;
  width: 32px;
  height: 32px;
  border: none;
  background: transparent;
  font-size: 26px;
  color: #9CA3AF;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 10;
  line-height: 1;
}
.close-btn:hover {
  color: #1F2937;
}

.modal-title {
  font-size: 20px;
  font-weight: 600;
  color: #1F2937;
  margin: 0;
  padding: 32px 32px 8px;
  text-align: center;
}

.login-form {
  display: flex;
  flex-direction: column;
  padding: 24px 32px 32px;
  gap: 0;
}

.form-group {
  margin-bottom: 0;
}

.phone-group {
  margin-bottom: 14px;
}

.input-wrapper {
  display: flex;
  align-items: center;
  padding: 14px 16px;
  border: 1px solid #E5E7EB;
  border-radius: 10px;
  background: #fff;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.input-wrapper:focus-within {
  border-color: #EB4743;
  box-shadow: 0 0 0 3px rgba(235, 71, 67, 0.08);
}

.input-icon {
  width: 18px;
  height: 18px;
  margin-right: 10px;
  color: #9CA3AF;
  flex-shrink: 0;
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
  flex-shrink: 0;
}

.form-input {
  flex: 1;
  border: none;
  outline: none;
  font-size: 15px;
  background: transparent;
  min-width: 0;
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
  padding: 0 18px;
  border: 1px solid #E5E7EB;
  border-radius: 10px;
  background: #fff;
  font-size: 14px;
  color: #EB4743;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
  flex-shrink: 0;
}

.code-btn:hover:not(:disabled) {
  background: #FEF2F2;
  border-color: #EB4743;
}

.code-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  color: #9CA3AF;
}

.remember-row {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  margin-top: 10px;
  margin-bottom: 4px;
}
.remember-row :deep(.el-checkbox__label) {
  color: #888;
  font-size: 13px;
}

.role-selector {
  display: flex;
  gap: 12px;
  margin-top: 14px;
}

.role-option {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 12px;
  border: 1px solid #E5E7EB;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  background: #fff;
}

.role-option.active {
  border-color: #EB4743;
  background: #FEF2F2;
}

.role-option input {
  display: none;
}

.role-option span {
  font-size: 15px;
  font-weight: 500;
  color: #6B7280;
}

.role-option.active span {
  color: #EB4743;
}

.submit-btn {
  width: 100%;
  padding: 15px;
  border: none;
  border-radius: 10px;
  background: #EB4743;
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
  margin-top: 20px;
}

.submit-btn:hover:not(:disabled) {
  background: #D63F3B;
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
  color: #EB4743;
  text-decoration: none;
}

@media (max-width: 480px) {
  .modal-content {
    margin: 0;
    padding: 0;
    max-width: none;
    width: 100%;
    min-height: auto;
    max-height: 100vh;
    border-radius: 0;
    overflow-y: auto;
  }
  .modal-title {
    padding: 28px 24px 8px;
  }
  .login-form {
    padding: 20px 24px 28px;
  }
}

@media (max-width: 480px) and (max-height: 500px) {
  .modal-title {
    padding: 16px 24px 4px;
    font-size: 18px;
  }
  .login-form {
    padding: 12px 24px 20px;
  }
  .input-wrapper {
    padding: 10px 14px;
  }
  .role-option {
    padding: 8px;
  }
  .submit-btn {
    padding: 12px;
    margin-top: 14px;
  }
  .remember-row {
    margin-top: 6px;
  }
  .role-selector {
    margin-top: 10px;
  }
  .auto-login-hint {
    margin-top: 8px;
  }
  .agreement-hint {
    margin-top: 6px;
  }
}
</style>

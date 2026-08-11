import { ref } from 'vue'

// 全局登录弹窗状态
const showLoginModal = ref(false)
const loginRedirect = ref('')
const loginRole = ref<'student' | 'teacher'>('student')

export function useLoginModal() {
  function openLoginModal(redirect: string = '', role: 'student' | 'teacher' = 'student') {
    loginRedirect.value = redirect
    loginRole.value = role
    showLoginModal.value = true
  }

  function closeLoginModal() {
    showLoginModal.value = false
    loginRedirect.value = ''
  }

  function getRedirect() {
    return loginRedirect.value
  }

  function getRole() {
    return loginRole.value
  }

  return { showLoginModal, openLoginModal, closeLoginModal, getRedirect, getRole, loginRole }
}

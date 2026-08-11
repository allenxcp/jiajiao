import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi, userApi } from '@/api/user'
import type { User } from '@/types'

export const useUserStore = defineStore('user', () => {
  const user = ref<User | null>(null)
  const token = ref<string>(localStorage.getItem('token') || '')

  const isLoggedIn = computed(() => !!token.value)
  const role = computed(() => user.value?.role)

  async function loginBySms(phone: string, code: string, role: string = 'student', rememberMe: boolean = false) {
    const res = await authApi.smsLogin(phone, code, role)
    // 优先使用标准 JWT 字段，兼容旧字段
    const accessToken = res.access || res.token
    const refreshToken = res.refresh || res.refresh_token
    // 写入 localStorage
    localStorage.setItem('token', accessToken)
    localStorage.setItem('refresh_token', refreshToken)
    if (res.user?.id) {
      localStorage.setItem('user_id', String(res.user.id))
    }
    if (rememberMe) {
      localStorage.setItem('remember_me', '1')
      const expiresAt = Date.now() + 2 * 60 * 60 * 1000
      localStorage.setItem('token_expires_at', String(expiresAt))
    } else {
      localStorage.removeItem('remember_me')
      localStorage.removeItem('token_expires_at')
    }
    user.value = res.user
    token.value = accessToken
    // 注意：WS连接由App.vue监听store变化统一管理，这里不直接调connect
    return res
  }

  async function refreshToken() {
    const refreshToken = localStorage.getItem('refresh_token')
    if (!refreshToken) {
      logout()
      throw new Error('没有刷新令牌')
    }
    try {
      const res = await authApi.refreshToken(refreshToken)
      const accessToken = res.access || res.token
      const newRefreshToken = res.refresh || res.refresh_token || refreshToken
      localStorage.setItem('token', accessToken)
      localStorage.setItem('refresh_token', newRefreshToken)
      // 刷新后重置 access token 过期时间
      if (localStorage.getItem('remember_me') === '1') {
        const expiresAt = Date.now() + 2 * 60 * 60 * 1000
        localStorage.setItem('token_expires_at', String(expiresAt))
      }
      token.value = accessToken
      return accessToken
    } catch {
      logout()
      throw new Error('刷新令牌已过期')
    }
  }

  async function fetchUser() {
    if (!token.value) return
    try {
      user.value = await userApi.getMe() || null
      if (user.value?.id) {
        localStorage.setItem('user_id', String(user.value.id))
      }
    } catch {
      logout()
    }
  }

  function logout() {
    localStorage.removeItem('token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('remember_me')
    localStorage.removeItem('token_expires_at')
    localStorage.removeItem('user_id')
    user.value = null
    token.value = ''
  }

  return { user, token, isLoggedIn, role, loginBySms, refreshToken, fetchUser, logout }
})
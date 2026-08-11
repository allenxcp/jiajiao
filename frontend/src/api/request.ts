import axios from 'axios'

const request = axios.create({
  baseURL: '/api/v1',
  timeout: 15000,
})

let isRefreshing = false
let refreshSubscribers: Array<(token: string) => void> = []

function onTokenRefreshed(token: string) {
  refreshSubscribers.forEach(cb => cb(token))
  refreshSubscribers = []
}

function addRefreshSubscriber(cb: (token: string) => void) {
  refreshSubscribers.push(cb)
}

request.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  const userId = localStorage.getItem('user_id')
  if (token) {
    config.headers['Authorization'] = `Bearer ${token}`
  }
  if (userId) {
    config.headers['X-User-Id'] = userId
  }
  return config
})

request.interceptors.response.use(
  (res) => res.data?.data ?? res.data,
  async (err) => {
    const originalRequest = err.config
    const status = err.response?.status

    if (status === 401 && originalRequest && !originalRequest._retry && !originalRequest.url?.includes('/auth/refresh/')) {
      if (localStorage.getItem('remember_me') !== '1') {
        localStorage.removeItem('token')
        localStorage.removeItem('refresh_token')
        localStorage.removeItem('remember_me')
        localStorage.removeItem('token_expires_at')
        localStorage.removeItem('user_id')
        window.location.href = '/'
        return Promise.reject(err)
      }

      originalRequest._retry = true

      if (isRefreshing) {
        return new Promise((resolve) => {
          addRefreshSubscriber((token: string) => {
            originalRequest.headers['Authorization'] = `Bearer ${token}`
            resolve(request(originalRequest))
          })
        })
      }

      isRefreshing = true
      try {
        const refreshToken = localStorage.getItem('refresh_token')
        if (!refreshToken) {
          throw new Error('没有刷新令牌')
        }
        const refreshRes: any = await axios.post('/api/v1/auth/refresh/', { refresh: refreshToken })
        const newToken = refreshRes.data?.access || refreshRes.data?.token
        const newRefreshToken = refreshRes.data?.refresh || refreshRes.data?.refresh_token || refreshToken
        
        if (!newToken) {
          throw new Error('刷新令牌响应无效')
        }
        
        localStorage.setItem('token', newToken)
        localStorage.setItem('refresh_token', newRefreshToken)
        
        if (localStorage.getItem('remember_me') === '1') {
          const expiresAt = Date.now() + 2 * 60 * 60 * 1000
          localStorage.setItem('token_expires_at', String(expiresAt))
        }
        
        onTokenRefreshed(newToken)
        originalRequest.headers['Authorization'] = `Bearer ${newToken}`
        return request(originalRequest)
      } catch {
        localStorage.removeItem('token')
        localStorage.removeItem('refresh_token')
        localStorage.removeItem('remember_me')
        localStorage.removeItem('token_expires_at')
        localStorage.removeItem('user_id')
        window.location.href = '/'
        return Promise.reject(err)
      } finally {
        isRefreshing = false
      }
    }

    return Promise.reject(err)
  }
)

export default request

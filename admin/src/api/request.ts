import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({ baseURL: '/api/v1', timeout: 15000 })

request.interceptors.request.use((config) => {
  const token = localStorage.getItem('admin_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

request.interceptors.response.use(
  (res) => res.data?.data ?? res.data,
  (err) => {
    const status = err.response?.status
    const message = err.response?.data?.message || err.response?.data?.detail || '请求失败'
    if (status === 401) {
      localStorage.removeItem('admin_token')
      localStorage.removeItem('admin_user')
      window.location.href = '/login'
    } else if (status && status >= 400) {
      ElMessage.error(message)
    }
    return Promise.reject(err)
  }
)

export default request

import axios from 'axios'

// IM 管理后台专用请求实例
// baseURL 为空，通过 vite proxy 转发：
//  - /api/im/*  -> IM 后端 (8001)
//  - /api/v1/*  -> 主业务系统 (8000)
const request = axios.create({ baseURL: '', timeout: 15000 })

request.interceptors.request.use((config) => {
  const token = localStorage.getItem('admin_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

request.interceptors.response.use(
  (res) => res.data?.data ?? res.data,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('admin_token')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

export default request

import request from './request'

import axios from 'axios'

export const authApi = {
  smsLogin: (phone: string, code: string, role: string) => request.post('/auth/sms-login/', { phone, code, role }),
  sendSms: (phone: string) => request.post('/auth/send-sms/', { phone }),
  logout: () => request.post('/auth/logout/'),
  refreshToken: (refresh: string) => axios.post('/api/v1/auth/refresh/', { refresh }).then(res => res.data?.data ?? res.data),
}

export const userApi = {
  getMe: () => request.get('/users/me/'),
  updateMe: (data: any) => request.put('/users/me/', data),
  getStats: () => request.get('/users/stats/'),
  getFavorites: () => request.get('/favorites/'),
}

export const teacherApi = {
  getList: (params: any) => request.get('/teachers/', { params }),
  getDetail: (id: string) => request.get(`/teachers/${id}/`),
  getSchedule: (id: string) => request.get(`/teachers/${id}/schedule/`),
  getReviews: (id: string) => request.get('/reviews/', { params: { teacher_id: id } }),
  apply: (data: any) => request.post('/teachers/apply/', data),
}

export const studentApi = {
  getProfile: () => request.get('/students/profile/'),
  updateProfile: (data: any) => request.put('/students/profile/', data),
}

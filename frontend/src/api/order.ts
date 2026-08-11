import request from './request'

export const orderApi = {
  getList: () => request.get('/orders/'),
  pay: (id: string) => request.post(`/orders/${id}/pay/`),
}

// IM 系统消息 API（独立 baseURL）
const imBaseURL = '/api/im'
const imRequest = (method: string, url: string) => {
  const token = localStorage.getItem('token')
  return fetch(`${imBaseURL}${url}`, {
    method,
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
  }).then(r => r.json()).then(d => d.data ?? d)
}

export const notificationApi = {
  getList: () => imRequest('GET', '/rooms/?type=system'),
  markRead: (roomId: string) => imRequest('PUT', `/rooms/${roomId}/read/`),
  unreadCount: () => imRequest('GET', '/unread-count/'),
}

export const reviewApi = {
  getReviews: (teacherId: string) => request.get(`/reviews/?teacher_id=${teacherId}`),
  create: (data: any) => request.post('/reviews/', data),
}

export const favoriteApi = {
  list: () => request.get('/favorites/'),
  check: (teacherId: string) => request.get(`/favorites/${teacherId}/`),
  add: (teacherId: string) => request.post(`/favorites/${teacherId}/`),
  remove: (teacherId: string) => request.delete(`/favorites/${teacherId}/`),
}

export const shortlistApi = {
  list: () => request.get('/shortlists/'),
  check: (teacherId: string) => request.get(`/shortlists/${teacherId}/`),
  add: (teacherId: string) => request.post(`/shortlists/${teacherId}/`),
  remove: (teacherId: string) => request.delete(`/shortlists/${teacherId}/`),
}

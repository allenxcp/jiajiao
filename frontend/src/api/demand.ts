import request from './request'

export const demandApi = {
  getList: (params?: any) => request.get('/demands/', { params }),
  getMyDemands: () => request.get('/demands/my_demands/'),
  getDetail: (id: string) => request.get(`/demands/${id}/`),
  create: (data: any) => request.post('/demands/', data),
  update: (id: string, data: any) => request.put(`/demands/${id}/`, data),
  remove: (id: string) => request.delete(`/demands/${id}/`),
  respond: (id: string, message: string) => request.post(`/demands/${id}/respond/`, { message }),
  getRecommendations: (demandId: string) => request.get(`/demands/recommendations/?demand_id=${demandId}`),
  pause: (id: string) => request.post(`/demands/${id}/pause/`),
  stop: (id: string) => request.post(`/demands/${id}/stop/`),
  resume: (id: string) => request.post(`/demands/${id}/resume/`),
  saveDraft: (data: any) => request.post('/demands/save_draft/', data),
  getDraft: () => request.get('/demands/get_draft/'),
}

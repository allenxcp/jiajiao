import request from './request'

export const appointmentApi = {
  getList: () => request.get('/appointments/'),
  create: (data: any) => request.post('/appointments/', data),
  getDetail: (id: number) => request.get(`/appointments/${id}/`),
  confirm: (id: number) => request.post(`/appointments/${id}/confirm/`),
  cancel: (id: number, reason?: string) => request.post(`/appointments/${id}/cancel/`, { reason }),
  getCalendar: () => request.get('/appointments/calendar/'),
  getTeacherBookedSlots: (teacherId: string, date: string) => request.get(`/appointments/teacher_booked_slots/?teacher_id=${teacherId}&date=${date}`),
}

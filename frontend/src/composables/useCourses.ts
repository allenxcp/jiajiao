import { ref } from 'vue'
import { appointmentApi } from '@/api/appointment'
import { handleError } from '@/utils/error'
import type { Course } from '@/types'

export function useCourses() {
  const statusLoading = ref(false)
  const courseList = ref<Course[]>([])

  async function loadCourses() {
    statusLoading.value = true
    try {
      const d = await appointmentApi.getList() || {}
      const allAppointments = d.results || d.data || []
      courseList.value = allAppointments.filter(item => item.status === 'confirmed')
    } catch (err) { handleError(err, '加载课程列表失败') }
    finally { statusLoading.value = false }
  }

  return { statusLoading, courseList, loadCourses }
}

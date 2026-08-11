import { ref } from 'vue'
import { userApi } from '@/api/user'
import { handleError } from '@/utils/error'
import type { Stats } from '@/types'

export function useStats() {
  const stats = ref<Stats>({})

  async function loadStats() {
    try { stats.value = await userApi.getStats() || {} } catch (err) { handleError(err, '加载统计数据失败') }
  }

  return { stats, loadStats }
}
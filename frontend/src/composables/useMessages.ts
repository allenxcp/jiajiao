import { ref } from 'vue'
import request from '@/api/request'
import { handleError } from '@/utils/error'
import type { Notification } from '@/types'

export function useMessages() {
  const messages = ref<Notification[]>([])
  const expandedMsgId = ref<string | null>(null)

  async function loadMessages() {
    try {
      const res: any = await request.get('/notifications/')
      const announcements = res.data?.results || []
      messages.value = announcements.map((a: any) => ({
        id: String(a.id),
        title: a.title || '系统公告',
        content: a.content || '',
        is_read: !!a.is_read,
        created_at: a.created_at,
      }))
    } catch (err) { handleError(err, '加载公告失败') }
  }

  async function openMessage(item: Notification) {
    if (expandedMsgId.value === item.id) {
      expandedMsgId.value = null
      return
    }
    expandedMsgId.value = item.id
    if (!item.is_read) {
      try {
        await request.put(`/notifications/${item.id}/read/`)
        item.is_read = true
      } catch (err) { handleError(err, '标记已读失败') }
    }
  }

  function truncate(text: string, max: number) {
    if (!text) return ''
    return text.length > max ? text.substring(0, max) + '...' : text
  }

  return { messages, expandedMsgId, loadMessages, openMessage, truncate }
}

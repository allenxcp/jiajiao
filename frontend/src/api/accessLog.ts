import request from './request'
import { logAction } from './actionLog'

export function logAccess(path: string) {
  // 防止 SSR/服务端渲染时执行
  if (typeof window === 'undefined') return
  request.post('/access-log/', {
    path,
    url: window.location.href,
    referer: document.referrer,
  }).catch(() => {})

  // 同时记录为登录用户的操作日志
  logAction('page_view', '', { fullPath: path })
}

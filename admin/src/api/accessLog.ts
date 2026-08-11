import request from './request'

export function logAccess(path: string) {
  if (typeof window === 'undefined') return
  request.post('/access-log/', {
    path,
    url: window.location.href,
    referer: document.referrer,
  }).catch(() => {})
}

export function logAction(action: string = 'page_view', element: string = '', path: string = '', detail: any = {}) {
  if (typeof window === 'undefined') return
  request.post('/admin/action-logs/submit/', {
    action,
    element,
    path: path || window.location.pathname,
    url: window.location.href,
    detail,
  }).catch(() => {})
}

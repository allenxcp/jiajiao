import request from './request'

function getUserId(): string | null {
  return localStorage.getItem('user_id')
}

export function logAction(action: string, element?: string, detail?: any) {
  if (typeof window === 'undefined') return
  const userId = getUserId()
  if (!userId) return

  request.post('/action-log/', {
    action,
    element: element || '',
    path: window.location.pathname + window.location.search,
    url: window.location.href,
    detail: detail || {},
  }).catch(() => {})
}

export function logClick(event: MouseEvent) {
  const target = event.target as HTMLElement
  if (!target) return

  // 构造元素描述：优先 data-log、文本内容、class、id
  const el = target.closest('[data-log]') as HTMLElement || target
  const text = (el.textContent || '').trim().slice(0, 30)
  const tag = el.tagName?.toLowerCase() || ''
  const className = (el.className || '').toString().split(' ')[0]
  const id = el.id ? `#${el.id}` : ''
  const element = el.getAttribute('data-log') || `${tag}${id}${className ? '.' + className : ''}${text ? ':' + text : ''}`

  logAction('click', element.slice(0, 200))
}

export function initActionTracking() {
  if (typeof window === 'undefined') return

  // 全局点击监听
  document.addEventListener('click', (e) => {
    // 排除输入框、文本域等无意义点击
    const target = e.target as HTMLElement
    if (!target) return
    const tag = target.tagName?.toLowerCase()
    if (['input', 'textarea', 'select'].includes(tag)) return
    logClick(e)
  }, true)
}

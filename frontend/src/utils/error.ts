export function showError(message: string) {
  if (typeof alert === 'function') {
    alert(message)
  }
}

export function formatError(err: any): string {
  if (err?.response?.data?.detail) {
    return err.response.data.detail
  }
  if (err?.response?.data) {
    const msg = typeof err.response.data === 'string' 
      ? err.response.data 
      : JSON.stringify(err.response.data)
    return msg.substring(0, 100)
  }
  if (err?.message) {
    return err.message
  }
  return '操作失败'
}

export function handleError(err: any, fallbackMessage: string = '操作失败') {
  console.error(err)
  const msg = formatError(err) || fallbackMessage
  showError(msg)
}
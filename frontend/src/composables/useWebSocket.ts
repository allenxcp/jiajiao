import { ref } from 'vue'

/**
 * WebSocket单例管理器
 *
 * 匿名连接方案：
 * - connect(userId) 建立匿名 WebSocket 连接
 * - 连接建立后发送 {type:'identify', data:{user_id}} 上报身份
 * - 断线重连后重新 identify
 * - 页面隐藏发送 offline，页面可见发送 online
 * - close(1000/4002) 不重连
 */
class SocketManager {
  private socket: WebSocket | null = null
  private heartbeatTimer: ReturnType<typeof setInterval> | null = null
  private pingTimeout: ReturnType<typeof setTimeout> | null = null
  private reconnectAttempts = 0
  private readonly maxReconnectAttempts = 5
  private readonly reconnectDelay = 3000
  private heartbeatConfig = { interval: 60, timeout: 120 }
  private userId: string | null = null
  private pendingQueue: any[] = []
  private visibilityHandler: (() => void) | null = null
  private beforeUnloadHandler: (() => void) | null = null

  state = ref({
    connected: false,
    identified: false,
    reconnecting: false,
  })

  handlers = new Map<string, Array<(data: any) => void>>()

  /** 建立WS连接并上报身份 */
  connect(userId?: string) {
    if (userId) {
      this.userId = userId
    }
    if (!this.userId) {
      console.warn('[WS] connect 缺少 userId')
      return
    }

    // 关闭旧连接
    if (this.socket) {
      this.socket.onopen = null
      this.socket.onmessage = null
      this.socket.onclose = null
      this.socket.onerror = null
      try { this.socket.close(1000, 'reconnect') } catch {}
      this.socket = null
    }
    this.stopHeartbeat()
    this.state.value.identified = false

    const wsUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/chat/`
    this.socket = new WebSocket(wsUrl)

    this.socket.onopen = () => {
      this.state.value.connected = true
      this.state.value.reconnecting = false
      this.reconnectAttempts = 0
      // 发送身份上报消息
      this.socket?.send(JSON.stringify({
        type: 'identify',
        data: { user_id: this.userId },
      }))
      this.startHeartbeat()
    }

    this.socket.onclose = (event) => {
      this.state.value.connected = false
      this.state.value.identified = false
      this.stopHeartbeat()

      // 1000 = 正常关闭, 4002 = 被踢，不重连
      if (event.code === 1000 || event.code === 4002) {
        this.reconnectAttempts = 0
        return
      }

      // 其他原因断开，退避重连
      if (this.reconnectAttempts < this.maxReconnectAttempts) {
        this.state.value.reconnecting = true
        const delay = this.reconnectDelay * Math.min(this.reconnectAttempts + 1, 3)
        setTimeout(() => {
          this.reconnectAttempts++
          this.connect()
        }, delay)
      }
    }

    this.socket.onerror = () => {
      this.state.value.connected = false
    }

    this.socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'pong') {
          this.stopHeartbeatTimeout()
          return
        }
        if (data.type === 'heartbeat_config' && data.data) {
          this.heartbeatConfig = {
            interval: data.data.interval || 60,
            timeout: data.data.timeout || 120,
          }
          return
        }
        if (data.type === 'identified') {
          this.state.value.identified = true
          // 发送 identify 前缓存的消息
          while (this.pendingQueue.length > 0) {
            const pending = this.pendingQueue.shift()
            this.send(pending)
          }
        }
        this.handleMessage(data)
      } catch (e) {
        console.error('WebSocket message parse error:', e)
      }
    }

    this.bindLifecycleEvents()
  }

  disconnect() {
    this.unbindLifecycleEvents()
    // 主动断开前发送 offline
    this.send({ type: 'offline' })
    if (this.socket) {
      this.socket.onclose = null
      try { this.socket.close(1000, '主动断开') } catch {}
      this.socket = null
    }
    this.stopHeartbeat()
    this.reconnectAttempts = 0
    this.pendingQueue = []
    this.state.value.connected = false
    this.state.value.identified = false
    this.state.value.reconnecting = false
  }

  send(data: any): boolean {
    if (!this.state.value.identified && data.type !== 'identify' && data.type !== 'ping') {
      // 未 identify 时先缓存（除了 identify 和 ping）
      this.pendingQueue.push(data)
      return false
    }
    if (this.socket?.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(data))
      return true
    }
    return false
  }

  on(type: string, handler: (data: any) => void) {
    if (!this.handlers.has(type)) this.handlers.set(type, [])
    this.handlers.get(type)!.push(handler)
  }

  off(type: string, handler: (data: any) => void) {
    const handlers = this.handlers.get(type)
    if (handlers) {
      const index = handlers.indexOf(handler)
      if (index > -1) handlers.splice(index, 1)
    }
  }

  private handleMessage(data: any) {
    const type = data.type
    const handlers = this.handlers.get(type) || []
    handlers.forEach(handler => handler(data))
  }

  private startHeartbeat() {
    this.stopHeartbeat()
    this.heartbeatTimer = setInterval(() => {
      if (this.socket?.readyState === WebSocket.OPEN) {
        this.socket.send(JSON.stringify({ type: 'ping' }))
        this.pingTimeout = setTimeout(() => {
          try { this.socket?.close(4003, '心跳超时') } catch {}
        }, this.heartbeatConfig.timeout * 1000)
      }
    }, this.heartbeatConfig.interval * 1000)
  }

  private stopHeartbeat() {
    if (this.heartbeatTimer) { clearInterval(this.heartbeatTimer); this.heartbeatTimer = null }
    this.stopHeartbeatTimeout()
  }

  private stopHeartbeatTimeout() {
    if (this.pingTimeout) { clearTimeout(this.pingTimeout); this.pingTimeout = null }
  }

  private bindLifecycleEvents() {
    this.unbindLifecycleEvents()

    this.visibilityHandler = () => {
      // 页面重新可见时，如果连接断了则重连
      // 切换标签页不算离开系统，不发送 offline
      if (!document.hidden && !this.state.value.connected) {
        this.connect()
      }
    }

    this.beforeUnloadHandler = () => {
      // 由后端心跳超时统一判断下线，避免刷新/关闭页面时误发 offline
      // 退出登录请主动调用 disconnect()
    }

    document.addEventListener('visibilitychange', this.visibilityHandler)
    window.addEventListener('beforeunload', this.beforeUnloadHandler)
  }

  private unbindLifecycleEvents() {
    if (this.visibilityHandler) {
      document.removeEventListener('visibilitychange', this.visibilityHandler)
      this.visibilityHandler = null
    }
    if (this.beforeUnloadHandler) {
      window.removeEventListener('beforeunload', this.beforeUnloadHandler)
      this.beforeUnloadHandler = null
    }
  }
}

const socketManager = new SocketManager()

export function useWebSocket() {
  return {
    state: socketManager.state,
    connect: (userId?: string) => socketManager.connect(userId),
    disconnect: () => socketManager.disconnect(),
    send: (data: any) => socketManager.send(data),
    on: (type: string, handler: (data: any) => void) => socketManager.on(type, handler),
    off: (type: string, handler: (data: any) => void) => socketManager.off(type, handler),
    isConnected: () => socketManager.state.value.connected,
    isIdentified: () => socketManager.state.value.identified,
  }
}

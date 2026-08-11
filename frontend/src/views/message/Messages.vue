<template>

  <div class="messages-page">

    <div class="messages-container" :style="{ gridTemplateColumns: sidebarWidth + 'px 6px 1fr' }">

      <div class="rooms-sidebar">

        <div class="sidebar-header">

          <div class="header-title">用户</div>

        </div>

        <div class="rooms-list">

          <div

            v-for="room in sortedRooms"

            :key="room.id"

            :class="['room-item', { 'active': currentRoomId === room.id, 'muted': room._is_muted }]"

            @click="selectRoom(room)"

            @contextmenu.prevent="showRoomContextMenu($event, room)"

          >

            <div class="room-avatar">

              <img v-if="room._avatar" :src="room._avatar" class="avatar-img" />

              <span v-else>{{ (room.display_name || room.name)?.[0] || '聊' }}</span>

            </div>

            <div class="room-info">

              <div class="room-name">

                {{ room.display_name || room.name || '未知会话' }}

                <span v-if="room._is_muted" class="mute-icon" title="免打扰"></span>

              </div>

              <div class="room-preview">{{ getRoomPreview(room) }}</div>

            </div>

            <div class="room-meta">

              <div v-if="room.unread_count > 0" class="unread-badge">{{ room.unread_count }}</div>

              <span v-if="room._is_pinned" class="pin-icon" title="已置顶">🔝</span>

              <div class="room-time">{{ formatTime(room.last_message_at) }}</div>

            </div>

          </div>

        </div>

      </div>

      <!-- 可拖拽分割线 -->
      <div
        class="sidebar-resizer"
        @mousedown="startResize"
      ></div>

      <div class="chat-area" v-if="currentRoom">

        <div class="chat-header">

          <div class="chat-avatar">

            <img v-if="currentRoom._avatar" :src="currentRoom._avatar" class="avatar-img" />

            <span v-else>{{ (currentRoom.display_name || currentRoom.name)?.[0] || '聊' }}</span>

          </div>

          <div class="chat-info">

            <div class="chat-info-top">
              <div class="chat-name">{{ currentRoom.display_name || currentRoom.name || '未知会话' }}</div>

              <a
                v-if="profileLink && currentRoom.other_user_info"
                :href="profileLink"
                target="_blank"
                class="profile-marquee-link"
                @click.stop
              >
                <div class="profile-marquee">
                  <span class="profile-marquee-text">{{ currentRoom.other_user_info }}</span>
                </div>
              </a>
            </div>

            <div class="chat-status" :class="{ online: currentRoom._otherOnline, offline: !currentRoom._otherOnline }">
              {{ currentRoom._otherOnline ? '在线' : '离线' }}
            </div>

          </div>

        </div>

        <div class="chat-body" ref="chatBodyRef" @scroll="handleScroll" @click="markCurrentRoomRead">
          <div v-if="loadingMore" class="loading-more">加载中...</div>
          <div v-if="hasMoreMessages && !loadingMore" class="load-more-btn" @click="loadMoreMessages">加载更多历史消息</div>
          <template v-for="(item, index) in groupedMessages" :key="item.msg.id || item.msg.client_msg_id || index">
            <div v-if="item.showTime" class="msg-time-divider">
              <span>{{ item.time }}</span>
            </div>
            <div
              :class="['chat-message', item.msg.sender_type === 'system' ? 'system' : (item.msg.is_outgoing ? 'self' : 'other'), item.msg._status === 'failed' ? 'failed' : '']"
              @contextmenu.prevent="showContextMenu($event, item.msg)"
            >
              <div v-if="item.msg.sender_type === 'system'" class="msg-content">
                <div class="msg-text system-text">{{ item.msg.content }}</div>
              </div>
              <template v-else>
                <div class="msg-avatar">
                  <img v-if="getSenderAvatar(item.msg)" :src="getSenderAvatar(item.msg)" class="avatar-img" />
                  <span v-else>{{ getSenderName(item.msg)?.[0] || '?' }}</span>
                </div>
                <div class="msg-content">
                  <div v-if="item.msg.is_deleted" class="msg-recalled">该消息已被撤回</div>
                  <template v-else>
                    <div v-if="item.msg.msg_type === 'text'" class="msg-text">{{ item.msg.content }}</div>
                    <div v-else-if="item.msg.msg_type === 'image'" class="msg-image" @click="previewImage(item.msg.content)">
                      <img :src="item.msg.content" alt="图片" />
                    </div>
                    <div v-else-if="item.msg.msg_type === 'video'" class="msg-video">
                      <video controls :src="item.msg.content" class="video-player"></video>
                    </div>
                    <div v-else-if="item.msg.msg_type === 'audio'" class="msg-audio">
                      <button class="audio-play-btn" @click="toggleAudio(item.msg)">
                        <svg v-if="playingAudioId !== item.msg.id" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="audio-icon"><polygon points="5 3 19 12 5 21 5 3"/></svg>
                        <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="audio-icon"><rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg>
                      </button>
                      <span class="audio-duration">{{ formatDuration(item.msg._duration) }}</span>
                    </div>
                    <div v-else-if="item.msg.msg_type === 'file'" class="msg-file" @click="downloadFile(item.msg)">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="file-icon"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                      <div class="file-info"><div class="file-name">{{ getFileName(item.msg.content) }}</div><div class="file-size">点击下载</div></div>
                    </div>
                    <div v-else class="msg-text">{{ item.msg.content }}</div>
                  </template>
                  <div class="msg-meta" v-if="!item.msg.is_deleted">
                    <template v-if="item.msg.is_outgoing">
                      <span v-if="getMsgStatus(item.msg) === 'sending'" class="msg-status sending">发送中</span>
                      <span v-else-if="getMsgStatus(item.msg) === 'failed'" class="msg-status failed" @click="retrySend(item.msg)">发送失败，点击重试</span>
                      <span v-else-if="item.msg.is_read || getMsgStatus(item.msg) === 'read'" class="msg-status read">已读</span>
                      <span v-else class="msg-status sent">发送成功</span>
                      <span v-if="item.msg._mute_message" class="msg-status muted">{{ item.msg._mute_message }}</span>
                    </template>
                  </div>
                </div>
              </template>
            </div>
          </template>
        </div>

        <div v-if="contextMenu.visible" class="context-menu" :style="{ top: contextMenu.y + 'px', left: contextMenu.x + 'px' }">

          <div v-if="canRecall(contextMenu.msg)" class="context-item" @click="recallMessage(contextMenu.msg)">撤回</div>

          <div class="context-item" @click="copyMessage(contextMenu.msg)">复制</div>

          <div class="context-item" @click="openForwardModal(contextMenu.msg)">转发</div>

          <div class="context-item" @click="openReportModal(contextMenu.msg)">举报</div>

        </div>

        <div v-if="roomContextMenu.visible" class="context-menu" :style="{ top: roomContextMenu.y + 'px', left: roomContextMenu.x + 'px' }">

          <div class="context-item" @click="togglePin(roomContextMenu.room)">

            {{ roomContextMenu.room?._is_pinned ? '取消置顶' : '置顶' }}

          </div>

          <div class="context-item" @click="toggleMute(roomContextMenu.room)">

            {{ roomContextMenu.room?._is_muted ? '取消免打扰' : '免打扰' }}

          </div>

          <div class="context-item danger" @click="deleteRoom(roomContextMenu.room)">删除会话</div>

        </div>

        <div class="chat-footer">
          <div class="chat-input-wrapper" ref="chatInputWrapperRef">
            <div class="chat-resizer" @mousedown="startResizeInput"></div>
            <!-- 待发送文件预览区域（在输入框内上方） -->
            <div v-if="pendingFiles.length > 0" class="pending-attachments">
              <div
                v-for="file in pendingFiles"
                :key="file.id"
                :class="['attachment-item', file.type]"
              >
                <img v-if="file.type === 'image' && file.preview" :src="file.preview" class="attachment-thumb" />
                <div v-else-if="file.type === 'video'" class="attachment-thumb video-thumb">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3"/></svg>
                </div>
                <div v-else class="attachment-thumb file-thumb">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                </div>
                <div class="attachment-info">
                  <div class="attachment-name">{{ file.file.name }}</div>
                  <div class="attachment-size">{{ formatFileSize(file.file.size) }}</div>
                </div>
                <button class="attachment-remove" @click="removePendingFile(file.id)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
              </div>
            </div>
            <textarea
              v-model="chatInput"
              placeholder="输入消息..."
              class="chat-input"
              @keydown.enter.exact.prevent="sendMessage"
              @input="markCurrentRoomRead"
              @click="markCurrentRoomRead"
              rows="1"
            ></textarea>
            <div class="chat-input-toolbar">
              <div class="input-icons">
                <label class="input-icon-btn" title="发送图片">
                  <input type="file" accept="image/*" @change="handleImageUpload" hidden />
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>
                </label>
                <label class="input-icon-btn" title="发送视频">
                  <input type="file" accept="video/*" @change="handleVideoUpload" hidden />
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></svg>
                </label>
                <label class="input-icon-btn" title="发送文件">
                  <input type="file" @change="handleFileUpload" hidden />
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
                </label>
              </div>
              <button class="chat-send" @click="sendMessage">发送</button>
            </div>
          </div>
        </div>

      </div>

      <div class="chat-empty" v-else @click="closeAllMenus">

        <div class="empty-icon">

          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">

            <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>

          </svg>

        </div>

        <div class="empty-text">选择一个会话开始聊天</div>

      </div>

    </div>

    <div v-if="imagePreview.visible" class="image-preview-overlay" @click="imagePreview.visible = false">

      <img :src="imagePreview.url" alt="预览" />

    </div>

    <div v-if="forwardModal.visible" class="modal-overlay" @click="forwardModal.visible = false">

      <div class="modal-content" @click.stop>

        <div class="modal-header">

          <h3>转发消息到</h3>

          <span class="modal-close" @click="forwardModal.visible = false">×</span>

        </div>

        <div class="modal-body">

          <div class="forward-msg-preview">{{ forwardModal.msg?.content || '[消息]' }}</div>

          <div class="forward-room-list">

            <div

              v-for="room in forwardableRooms"

              :key="room.id"

              :class="['forward-room-item', { selected: forwardModal.targetRoomId === room.id }]"

              @click="forwardModal.targetRoomId = room.id"

            >

              <div class="room-avatar small">

                <span>{{ (room.display_name || room.name)?.[0] || '聊' }}</span>

              </div>

              <span class="forward-room-name">{{ room.display_name || room.name || '未知会话' }}</span>

            </div>

          </div>

        </div>

        <div class="modal-footer">

          <button class="btn btn-secondary" @click="forwardModal.visible = false">取消</button>

          <button class="btn btn-primary" @click="confirmForward">转发</button>

        </div>

      </div>

    </div>

    <div v-if="reportModal.visible" class="modal-overlay" @click="reportModal.visible = false">

      <div class="modal-content" @click.stop>

        <div class="modal-header">

          <h3>举报消息</h3>

          <span class="modal-close" @click="reportModal.visible = false">×</span>

        </div>

        <div class="modal-body">

          <div class="report-reasons">

            <label v-for="reason in reportReasons" :key="reason" :class="['report-reason', { selected: reportModal.reason === reason }]">

              <input type="radio" v-model="reportModal.reason" :value="reason" />

              {{ reason }}

            </label>

          </div>

          <textarea v-model="reportModal.description" placeholder="补充说明（可选）" class="report-textarea" rows="3"></textarea>

        </div>

        <div class="modal-footer">

          <button class="btn btn-secondary" @click="reportModal.visible = false">取消</button>

          <button class="btn btn-primary" @click="confirmReport">提交举报</button>

        </div>

      </div>

    </div>

  </div>

</template>

<script setup lang="ts">

import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { useWebSocket } from '@/composables/useWebSocket'

const route = useRoute()
const router = useRouter()
const store = useUserStore()

const { send, isConnected, on, off, state } = useWebSocket()

const myId = computed(() => String(store.user?.id || ''))

// 自动标记已读的防抖定时器
let autoReadTimer: ReturnType<typeof setTimeout> | null = null

const rooms = ref<any[]>([])

const currentRoomId = ref<string | null>(null)

const messages = ref<any[]>([])

const chatInput = ref('')

const loadingMore = ref(false)

const hasMoreMessages = ref(false)

const currentPage = ref(1)

const chatBodyRef = ref<HTMLElement | null>(null)
const chatInputWrapperRef = ref<HTMLElement | null>(null)
const shouldAutoScroll = ref(true)
let refreshTimer: ReturnType<typeof setInterval> | null = null
let isLoadingMessages = false  // 防止并发加载消息
let latestLoadRequestId = 0    // 用于丢弃过期请求结果

// 编辑框高度拖拽调整
let isResizingInput = false
let resizeStartY = 0
let resizeStartHeight = 0

function startResizeInput(e: MouseEvent) {
  if (!chatInputWrapperRef.value) return
  isResizingInput = true
  resizeStartY = e.clientY
  resizeStartHeight = chatInputWrapperRef.value.offsetHeight
  document.addEventListener('mousemove', onResizeInput)
  document.addEventListener('mouseup', stopResizeInput)
}

function onResizeInput(e: MouseEvent) {
  if (!isResizingInput || !chatInputWrapperRef.value) return
  const delta = resizeStartY - e.clientY
  const newHeight = Math.max(120, Math.min(400, resizeStartHeight + delta))
  chatInputWrapperRef.value.style.height = `${newHeight}px`
  chatInputWrapperRef.value.style.flexShrink = '0'
}

function stopResizeInput() {
  isResizingInput = false
  document.removeEventListener('mousemove', onResizeInput)
  document.removeEventListener('mouseup', stopResizeInput)
}

// 切回标签页时刷新（组件作用域，确保onUnmounted能正确移除）
function onVisibilityChange() {
  if (document.visibilityState === 'visible' && store.isLoggedIn) {
    loadRooms(false)
    // 不清空消息列表，增量刷新最新一页
    if (currentRoomId.value && !isLoadingMessages) {
      refreshLatestMessages()
    }
  }
}

// 窗口聚焦时刷新
function onWindowFocus() {
  if (store.isLoggedIn) {
    loadRooms(false)
    if (currentRoomId.value && !isLoadingMessages) {
      refreshLatestMessages()
    }
  }
}

// 刷新最新消息（不清空已有消息，只追加新的）
async function refreshLatestMessages() {
  if (isLoadingMessages || !currentRoomId.value) return
  isLoadingMessages = true
  try {
    const userId = myId.value
    const resp = await fetch(`/api/im/rooms/${currentRoomId.value}/messages/?page=1&page_size=20`, {
      headers: { 'X-User-Id': userId },
    })
    if (!resp.ok) return
    const res = await resp.json()
    if (res.code !== 0) return
    const newMessages = (res.data?.results || []).reverse()
    // 只追加本地没有的消息（按id和client_msg_id去重）
    for (const m of newMessages) {
      const msgId = m.id
      const clientId = m.client_msg_id
      const exists = messages.value.some(existing =>
        (msgId && existing.id === msgId) ||
        (clientId && existing.client_msg_id === clientId)
      )
      if (!exists) {
        messages.value.push({
          ...m,
          room_id: m.room || m.room_id,
          _status: 'sent' as const,
          is_outgoing: String(m.sender_id || '') === myId.value,
          is_deleted: m.is_deleted || false,
          is_read: m.is_read === true,
          status: m.status || 'sent',
          receiver_id: m.receiver_id || '',
        })
      }
    }
    shouldAutoScroll.value = true
    nextTick(() => scrollToBottom())
  } catch {
    // ignore
  } finally {
    isLoadingMessages = false
  }
}

// 侧边栏宽度（可拖拽调整）
const sidebarWidth = ref(260)
const isResizing = ref(false)

function startResize(e: MouseEvent) {
  isResizing.value = true
  document.body.style.cursor = 'col-resize'
  document.body.style.userSelect = 'none'

  const startX = e.clientX
  const startWidth = sidebarWidth.value

  function onMouseMove(ev: MouseEvent) {
    const delta = ev.clientX - startX
    const newWidth = Math.max(180, Math.min(500, startWidth + delta))
    sidebarWidth.value = newWidth
  }

  function onMouseUp() {
    isResizing.value = false
    document.body.style.cursor = ''
    document.body.style.userSelect = ''
    document.removeEventListener('mousemove', onMouseMove)
    document.removeEventListener('mouseup', onMouseUp)
  }

  document.addEventListener('mousemove', onMouseMove)
  document.addEventListener('mouseup', onMouseUp)
}

const playingAudioId = ref<string | null>(null)

const contextMenu = ref({

  visible: false,

  x: 0,

  y: 0,

  msg: null as any,

})

const roomContextMenu = ref({

  visible: false,

  x: 0,

  y: 0,

  room: null as any,

})

interface PendingFile {

  id: string

  file: File

  type: string

  preview?: string

}

const pendingFiles = ref<PendingFile[]>([])

const imagePreview = ref({

  visible: false,

  url: '',

})

const forwardModal = ref({

  visible: false,

  msg: null as any,

  targetRoomId: null as string | null,

})

const reportModal = ref({

  visible: false,

  msg: null as any,

  reason: '',

  description: '',

})

const reportReasons = ['骚扰', '色情', '暴力', '违法', '其他']

const currentRoom = computed(() => rooms.value.find(r => r.id === currentRoomId.value))

const profileLink = computed(() => {
  const room = currentRoom.value
  if (!room || !room.other_user_role || !room.other_user_target_id) return ''
  if (room.other_user_role === 'teacher') {
    return `/teachers/${room.other_user_target_id}`
  }
  if (room.other_user_role === 'student') {
    return `/demands/${room.other_user_target_id}`
  }
  return ''
})

const sortedRooms = computed(() => {

  return [...rooms.value].sort((a, b) => {

    if (a._is_pinned !== b._is_pinned) return a._is_pinned ? -1 : 1

    const timeA = a.last_message_at || a.created_at || ''

    const timeB = b.last_message_at || b.created_at || ''

    return timeB.localeCompare(timeA)

  })

})

const forwardableRooms = computed(() => {

  return rooms.value.filter(r => r.id !== currentRoomId.value)

})

// 

const sortedMessages = computed(() => {
  return [...messages.value].sort((a, b) => {
    const timeA = new Date(a.created_at || 0).getTime()
    const timeB = new Date(b.created_at || 0).getTime()
    return timeA - timeB
  })
})

const groupedMessages = computed(() => {
  const sorted = sortedMessages.value
  const result: { showTime: boolean; time: string; msg: any }[] = []
  let lastTime = 0
  for (const msg of sorted) {
    const msgTime = new Date(msg.created_at || 0).getTime()
    const showTime = msgTime - lastTime > 5 * 60 * 1000
    const time = showTime ? formatMsgTime(msg.created_at) : ''
    result.push({ showTime, time, msg })
    lastTime = msgTime
  }
  return result
})

function formatMsgTime(dateStr: string) {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  const h = d.getHours().toString().padStart(2, '0')
  const m = d.getMinutes().toString().padStart(2, '0')
  return `${h}:${m}`
}

function formatTime(dateStr: string) {

  if (!dateStr) return ''

  const date = new Date(dateStr)

  const now = new Date()

  const diff = now.getTime() - date.getTime()

  const days = Math.floor(diff / (1000 * 60 * 60 * 24))

  if (days === 0) {

    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })

  } else if (days === 1) {

    return '昨天'

  } else if (days < 7) {

    return `${days}天前`

  } else {

    return date.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' })

  }

}

function formatDuration(seconds: number) {

  if (!seconds) return '00:00'

  const mins = Math.floor(seconds / 60)

  const secs = Math.floor(seconds % 60)

  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`

}

function formatFileSize(bytes: number) {

  if (bytes < 1024) return bytes + ' B'

  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'

  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'

}

function getRoomPreview(room: any) {

  const lastMsg = room.last_message

  if (!lastMsg) return ''

  if (lastMsg.is_deleted) return '该消息已被撤回'

  if (lastMsg.msg_type === 'image') return '[图片]'

  if (lastMsg.msg_type === 'video') return '[视频]'

  if (lastMsg.msg_type === 'audio') return '[语音]'

  if (lastMsg.msg_type === 'file') return '[文件]'

  return lastMsg.content || ''

}

function updateRoomPreview(roomId: string, msg: any) {
  const idx = rooms.value.findIndex(r => r.id === roomId)
  if (idx > -1) {
    rooms.value[idx].last_message = msg
    rooms.value[idx].last_message_at = msg.created_at
    // 会话置顶
    const [room] = rooms.value.splice(idx, 1)
    rooms.value.unshift(room)
  }
}

function getSenderName(msg: any) {
  if (msg.sender_type === 'system') return '系统'
  if (msg.is_outgoing) return store.user?.username || '我'
  return msg.sender_name || '未知'
}

function getSenderAvatar(msg: any) {
  if (msg.sender_type === 'system') return ''
  if (msg.is_outgoing) return store.user?.avatar || ''
  return msg.sender_avatar || ''
}

function getMsgStatus(msg: any): string {
  // 优先使用服务器返回的 status 字段；本地 _status 仅表示前端pending/failed等临时状态
  if (msg._status === 'sending') return 'sending'
  if (msg._status === 'failed') return 'failed'
  if (msg.is_read || msg.status === 'read') return 'read'
  return msg.status || 'sent'
}

function getCurrentReceiverId(): string | null {
  // 私聊(private)：接收方为对方；群聊(group)/AI/系统：无特定接收方(null)
  const room = currentRoom.value
  if (!room) return null
  if (room.type !== 'private') return null
  // 使用后端返回的 other_user_id
  if (room._otherUserId) return String(room._otherUserId)
  return null
}

function canRecall(msg: any) {
  if (!msg || msg.sender_type === 'system') return false
  if (!msg.is_outgoing) return false
  if (msg.is_deleted) return false
  if (!msg.created_at) return false
  return new Date().getTime() - new Date(msg.created_at).getTime() < 2 * 60 * 1000
}

async function loadRooms(autoSelect = true) {

  try {

    const userId = myId.value

    const resp = await fetch('/api/im/rooms/', {
      headers: { 'X-User-Id': userId },
    })
    if (!resp.ok) {
      console.error('加载会话列表失败: HTTP', resp.status)
      return
    }
    const res = await resp.json()
    if (res.code !== 0) {
      console.error('加载会话列表失败:', res.message)
      return
    }

    const roomList = res.data?.results || []

    rooms.value = roomList.map((r: any) => ({
      ...r,
      _is_pinned: r.is_pinned || false,
      _is_muted: r.is_muted || false,
      _avatar: r.avatar || '',
      _otherOnline: r.other_online || false,
      _otherUserId: r.other_user_id || null,
      unread_count: r.unread_count || 0,
    }))

    if (autoSelect && rooms.value.length > 0 && !currentRoomId.value) {
      selectRoom(rooms.value[0])
    }

  } catch (err) {

    console.error('加载会话列表失败:', err)

  }

}

async function selectRoom(room: any) {
  console.log('[SELECT ROOM]', { roomId: room.id, roomName: room.display_name || room.name })
  currentRoomId.value = room.id
  messages.value = []
  currentPage.value = 1
  hasMoreMessages.value = false
  shouldAutoScroll.value = true
  closeAllMenus()
  await loadMessages(room.id)
  markCurrentRoomRead()
}

function markCurrentRoomRead() {
  const roomId = currentRoomId.value
  if (!roomId) return
  console.log('[MARK READ] trigger', { roomId, connected: isConnected(), identified: state.value.identified })
  if (isConnected()) {
    send({ type: 'read', data: { room_id: roomId } })
  }
  const idx = rooms.value.findIndex(r => r.id === roomId)
  if (idx > -1) {
    rooms.value[idx].unread_count = 0
  }
}

async function loadMessages(roomId?: string) {
  const targetRoomId = roomId || currentRoomId.value
  if (!targetRoomId) return

  const requestId = ++latestLoadRequestId
  isLoadingMessages = true
  loadingMore.value = true
  console.log('[LOAD MESSAGES] start', { targetRoomId, requestId, currentRoomId: currentRoomId.value })

  try {

    const userId = myId.value

    // 记录加载前滚动高度，用于加载后保持位置
    const prevScrollHeight = chatBodyRef.value?.scrollHeight || 0
    const isFirstPage = currentPage.value === 1

    const resp = await fetch(`/api/im/rooms/${targetRoomId}/messages/?page=${currentPage.value}&page_size=20`, {
      headers: { 'X-User-Id': userId },
    })
    if (!resp.ok) {
      console.error('加载消息失败: HTTP', resp.status)
      return
    }
    const res = await resp.json()
    if (res.code !== 0) {
      console.error('加载消息失败:', res.message)
      return
    }

    console.log('[LOAD MESSAGES] response', { targetRoomId, requestId, count: res.data?.results?.length, currentRoomId: currentRoomId.value })

    // 如果切换了会话，丢弃过期结果
    if (currentRoomId.value !== targetRoomId || requestId !== latestLoadRequestId) {
      console.log('[loadMessages] 丢弃过期结果', { targetRoomId, current: currentRoomId.value })
      return
    }

    const newMessages = res.data?.results || []

    if (newMessages.length > 0) {
      const processed = newMessages.reverse().map((m: any) => ({
        ...m,
        room_id: m.room || m.room_id,
        _status: 'sent' as const,
        is_outgoing: String(m.sender_id || '') === myId.value,
        is_deleted: m.is_deleted || false,
        is_read: m.is_read === true,
        status: m.status || 'sent',
        receiver_id: m.receiver_id || '',
      }))
      messages.value = [...processed, ...messages.value]
      hasMoreMessages.value = res.data?.has_next || false
      console.log('[LOAD MESSAGES] updated', { targetRoomId, msgCount: messages.value.length, firstSender: processed[0]?.sender_id })
    } else if (isFirstPage) {
      messages.value = []
      hasMoreMessages.value = false
      console.log('[LOAD MESSAGES] empty', { targetRoomId })
    }

    // 加载更多历史消息后保持滚动位置（首屏加载滚到底部
    if (!isFirstPage && chatBodyRef.value) {
      await nextTick()
      requestAnimationFrame(() => {
        if (chatBodyRef.value) {
          chatBodyRef.value.scrollTop = chatBodyRef.value.scrollHeight - prevScrollHeight
        }
      })
    }

  } catch (err) {

    console.error('加载消息失败:', err)

  } finally {

    loadingMore.value = false
    isLoadingMessages = false

    await scrollToBottom()

  }

}

async function loadMoreMessages() {

  if (loadingMore.value || !hasMoreMessages.value) return

  currentPage.value++

  await loadMessages()

}

function handleScroll() {
  if (!chatBodyRef.value) return
  const { scrollTop, scrollHeight, clientHeight } = chatBodyRef.value
  shouldAutoScroll.value = scrollHeight - scrollTop - clientHeight < 100
  if (scrollTop < 50 && !loadingMore.value && hasMoreMessages.value) {
    loadMoreMessages()
  }
}

async function scrollToBottom() {
  if (!shouldAutoScroll.value) return
  await nextTick()
  requestAnimationFrame(() => {
    if (chatBodyRef.value) {
      chatBodyRef.value.scrollTop = chatBodyRef.value.scrollHeight
    }
  })
}

async function sendMessage() {

  if (!currentRoomId.value) return

  if (chatInput.value.trim()) {

    const clientMsgId = `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`

    const msg = {
      id: clientMsgId,
      room_id: currentRoomId.value,
      sender_id: myId.value,
      receiver_id: getCurrentReceiverId(),
      sender_type: 'user',
      msg_type: 'text',
      content: chatInput.value.trim(),
      created_at: new Date().toISOString(),
      _status: 'sending' as const,
      status: 'sending',
      is_read: false,
      is_deleted: false,
      is_outgoing: true,
      client_msg_id: clientMsgId,
      seq: 0,
    }

    messages.value.push(msg)

    // 立即更新左侧会话列表预览
    updateRoomPreview(currentRoomId.value, msg)

    const textContent = chatInput.value.trim()

    chatInput.value = ''

    shouldAutoScroll.value = true
    await nextTick()
    scrollToBottom()

    try {

      if (isConnected()) {

        console.log('[SEND] sender_id=', myId.value, 'receiver_id=', getCurrentReceiverId())

        send({

          type: 'message',

          data: {

            room_id: currentRoomId.value,

            sender_id: myId.value,

            receiver_id: getCurrentReceiverId(),

            sender_type: 'user',

            msg_type: 'text',

            content: textContent,

            is_read: false,

            is_deleted: false,

            status: 'sent',

            created_at: new Date().toISOString(),

            client_msg_id: clientMsgId,

          },

        })

      } else {

        await sendMessageViaApi(msg)

      }

    } catch (err) {

      console.error('发送消息失败:', err)

      const errIdx = messages.value.findIndex(m => m.client_msg_id === clientMsgId)

      if (errIdx > -1) messages.value[errIdx]._status = 'failed' as const

    }

  }

  for (const pending of pendingFiles.value) {

    const clientMsgId = `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`

    const msg = {
      id: clientMsgId,
      room_id: currentRoomId.value,
      sender_id: myId.value,
      receiver_id: getCurrentReceiverId(),
      sender_type: 'user',
      msg_type: pending.type,
      content: pending.preview || '',
      created_at: new Date().toISOString(),
      _status: 'sending' as const,
      status: 'sending',
      is_read: false,
      is_deleted: false,
      is_outgoing: true,
      _pending_id: pending.id,
      client_msg_id: clientMsgId,
      seq: 0,
    }

    messages.value.push(msg)

    updateRoomPreview(currentRoomId.value, msg)

    await nextTick()

    scrollToBottom()

    await sendPendingFile(pending, clientMsgId)

  }

  pendingFiles.value = []

}

async function sendPendingFile(pending: PendingFile, clientMsgId: string) {

  try {

    const userId = myId.value

    const formData = new FormData()

    formData.append('file', pending.file)

    formData.append('type', pending.type)

    const res = await fetch('/api/im/upload/', {

      method: 'POST',

      headers: { 'X-User-Id': userId },

      body: formData,

    }).then(r => r.json())

    if (res.code === 0 && res.data?.url) {

      const idx = messages.value.findIndex(m => m._pending_id === pending.id)

      if (idx > -1) {

        messages.value[idx].content = res.data.url

      }

      if (isConnected()) {

        send({

          type: 'message',

          data: {

            room_id: currentRoomId.value,

            sender_id: myId.value,

            receiver_id: getCurrentReceiverId(),

            sender_type: 'user',

            msg_type: pending.type,

            content: res.data.url,

            is_read: false,

            is_deleted: false,

            status: 'sent',

            created_at: new Date().toISOString(),

            client_msg_id: clientMsgId,

          },

        })

      } else {

        sendMessageViaApi({

          id: clientMsgId,

          room_id: currentRoomId.value,

          sender_id: myId.value,

          sender_type: 'user',

          msg_type: pending.type,

          content: res.data.url,

          created_at: new Date().toISOString(),

        })

      }

    } else {

      const idx = messages.value.findIndex(m => m._pending_id === pending.id)

      if (idx > -1) {

        messages.value[idx]._status = 'failed' as const

      }

    }

  } catch (err) {

    console.error('发送文件失败:', err)

    const idx = messages.value.findIndex(m => m._pending_id === pending.id)

    if (idx > -1) {

      messages.value[idx]._status = 'failed' as const

    }

  }

}

async function sendMessageViaApi(msg: any) {

  try {

    const userId = myId.value

    const res = await fetch(`/api/im/rooms/${currentRoomId.value}/messages/`, {

      method: 'POST',

      headers: {
        'X-User-Id': userId,
        'Content-Type': 'application/json',
      },

      body: JSON.stringify({

        room_id: currentRoomId.value,

        sender_id: myId.value,

        receiver_id: getCurrentReceiverId(),

        sender_type: 'user',

        msg_type: msg.msg_type || 'text',

        content: msg.content,

        is_read: false,

        is_deleted: false,

        status: 'sent',

        created_at: new Date().toISOString(),

        client_msg_id: msg.id,

      }),

    }).then(r => r.json())

    if (res.code === 0) {

      const idx = messages.value.findIndex(m => m.id === msg.id)

      if (idx > -1) {

        messages.value[idx] = { ...messages.value[idx], ...res.data, _status: 'sent' as const, is_outgoing: true, status: res.data?.status || 'sent' }

      }

    } else {

      const idx = messages.value.findIndex(m => m.id === msg.id)

      if (idx > -1) {

        messages.value[idx]._status = 'failed' as const

      }

    }

  } catch {

    const idx = messages.value.findIndex(m => m.id === msg.id)

    if (idx > -1) {

      messages.value[idx]._status = 'failed' as const

    }

  }

}

function retrySend(msg: any) {

  if (!currentRoomId.value) return

  const idx = messages.value.findIndex(m => m.id === msg.id)

  if (idx > -1) {

    messages.value[idx]._status = 'sending' as const

    const clientMsgId = `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`

    messages.value[idx].id = clientMsgId
    messages.value[idx].client_msg_id = clientMsgId

    if (isConnected()) {

      send({

        type: 'message',

        data: {

          room_id: currentRoomId.value,

          sender_id: myId.value,

          receiver_id: getCurrentReceiverId(),

          sender_type: 'user',

          msg_type: msg.msg_type || 'text',

          content: msg.content,

          is_read: false,

          is_deleted: false,

          status: 'sent',

          client_msg_id: clientMsgId,

        },

      })

    } else {

      sendMessageViaApi(messages.value[idx])

    }

  }

}

function handleImageUpload(event: Event) {

  const target = event.target as HTMLInputElement

  const file = target.files?.[0]

  if (!file) return

  const reader = new FileReader()

  reader.onload = (e) => {

    pendingFiles.value.push({

      id: `file_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,

      file,

      type: 'image',

      preview: e.target?.result as string,

    })

  }

  reader.readAsDataURL(file)

  target.value = ''

}

function handleVideoUpload(event: Event) {

  const target = event.target as HTMLInputElement

  const file = target.files?.[0]

  if (!file) return

  const reader = new FileReader()

  reader.onload = (e) => {

    pendingFiles.value.push({

      id: `file_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,

      file,

      type: 'video',

      preview: e.target?.result as string,

    })

  }

  reader.readAsDataURL(file)

  target.value = ''

}

function handleFileUpload(event: Event) {

  const target = event.target as HTMLInputElement

  const file = target.files?.[0]

  if (!file) return

  pendingFiles.value.push({

    id: `file_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,

    file,

    type: 'file',

  })

  target.value = ''

}

function removePendingFile(id: string) {

  pendingFiles.value = pendingFiles.value.filter(f => f.id !== id)

}

function toggleAudio(msg: any) {

  if (playingAudioId.value === msg.id) {

    playingAudioId.value = null

  } else {

    playingAudioId.value = msg.id

  }

}

function previewImage(url: string) {

  imagePreview.value = { visible: true, url }

}

function downloadFile(msg: any) {

  window.open(msg.content, '_blank')

}

function getFileName(url: string) {

  if (!url) return 'file'

  const parts = url.split('/')

  return parts[parts.length - 1] || 'file'

}

function recallMessage(msg: any) {

  closeAllMenus()

  if (!currentRoomId.value) return

  if (isConnected()) {

    send({

      type: 'recall',

      data: {

        message_id: msg.id,

        room_id: currentRoomId.value,

      },

    })

  } else {

    recallMessageViaApi(msg.id)

  }

}

async function recallMessageViaApi(messageId: string) {
  send({
    type: 'recall',
    data: { message_id: messageId },
  })
}

async function copyMessage(msg: any) {

  closeAllMenus()

  if (msg.is_deleted) return

  if (msg.msg_type === 'text') {

    await navigator.clipboard.writeText(msg.content)

  } else if (msg.msg_type === 'file') {

    downloadFile(msg)

  }

}

function openForwardModal(msg: any) {

  contextMenu.value.visible = false

  forwardModal.value = {

    visible: true,

    msg,

    targetRoomId: null,

  }

}

async function confirmForward() {
  if (!forwardModal.value.msg || !forwardModal.value.targetRoomId) return
  send({
    type: 'forward',
    data: {
      message_id: forwardModal.value.msg.id,
      target_room_id: forwardModal.value.targetRoomId,
    },
  })
  forwardModal.value.visible = false
}

function openReportModal(msg: any) {

  contextMenu.value.visible = false

  reportModal.value = {

    visible: true,

    msg,

    reason: '',

    description: '',

  }

}

async function confirmReport() {
  if (!reportModal.value.msg || !reportModal.value.reason) return
  send({
    type: 'report',
    data: {
      message_id: reportModal.value.msg.id,
      reason: reportModal.value.reason,
      description: reportModal.value.description,
    },
  })
  reportModal.value.visible = false
}

function showContextMenu(event: MouseEvent, msg: any) {

  contextMenu.value = {

    visible: true,

    x: event.clientX,

    y: event.clientY,

    msg,

  }

}

function showRoomContextMenu(event: MouseEvent, room: any) {

  roomContextMenu.value = {

    visible: true,

    x: event.clientX,

    y: event.clientY,

    room,

  }

}

function closeAllMenus() {

  contextMenu.value.visible = false

  roomContextMenu.value.visible = false

}

async function togglePin(room: any) {
  roomContextMenu.value.visible = false
  const newValue = !room._is_pinned
  send({
    type: 'pin',
    data: { room_id: room.id, is_pinned: newValue },
  })
  const idx = rooms.value.findIndex(r => r.id === room.id)
  if (idx > -1) {
    rooms.value[idx]._is_pinned = newValue
  }
}

async function toggleMute(room: any) {
  roomContextMenu.value.visible = false
  const newValue = !room._is_muted
  send({
    type: 'mute',
    data: { room_id: room.id, is_muted: newValue },
  })
  const idx = rooms.value.findIndex(r => r.id === room.id)
  if (idx > -1) {
    rooms.value[idx]._is_muted = newValue
  }
}

async function deleteRoom(room: any) {
  roomContextMenu.value.visible = false
  if (!room?.id) return
  if (!confirm(`确定删除与"${room.display_name || room.name || '未知会话'}"的会话？聊天记录将被清空。`)) return

  try {
    const userId = myId.value
    const resp = await fetch(`/api/im/rooms/${room.id}/`, {
      method: 'DELETE',
      headers: { 'X-User-Id': userId },
    })
    if (!resp.ok) { console.error('删除会话失败: HTTP', resp.status); return }
    const res = await resp.json()
    if (res.code !== 0) { console.error('删除会话失败:', res.message); return }

    // 从列表中移除
    rooms.value = rooms.value.filter(r => r.id !== room.id)
    // 如果删除的是当前会话，清空聊天区域
    if (currentRoomId.value === room.id) {
      currentRoomId.value = null
      messages.value = []
    }
  } catch (err) {
    console.error('删除会话失败:', err)
  }
}

async function markRoomRead(roomId: string) {

  try {

    const userId = myId.value

    await fetch(`/api/im/rooms/${roomId}/read/`, {

      method: 'PUT',

      headers: { 'X-User-Id': userId },

    })

    const idx = rooms.value.findIndex(r => r.id === roomId)

    if (idx > -1) {

      rooms.value[idx].unread_count = 0

    }

  } catch (err) {

    console.error(':', err)

  }

}

function handleChatMessage(data: any) {
  const message = data.data || data.message
  if (!message) return

  const isMyMsg = String(message.sender_id || '') === myId.value
  const msgRoomId = message.room_id || message.room

  // 更新会话列表预览和未读数
  let roomIdx = rooms.value.findIndex(r => r.id === msgRoomId)
  if (roomIdx > -1) {
    rooms.value[roomIdx].last_message = message
    rooms.value[roomIdx].last_message_at = message.created_at
    if (!isMyMsg) {
      rooms.value[roomIdx].unread_count = msgRoomId === currentRoomId.value ? 0 : (rooms.value[roomIdx].unread_count || 0) + 1
    }
    const [room] = rooms.value.splice(roomIdx, 1)
    rooms.value.unshift(room)
  } else if (!isMyMsg) {
    const newRoom = {
      id: msgRoomId,
      display_name: message.room_display_name || '未知会话',
      avatar: message.room_avatar || '',
      type: 'private',
      last_message: message,
      last_message_at: message.created_at,
      unread_count: 1,
    }
    rooms.value.unshift(newRoom)
    roomIdx = 0
  }

  if (msgRoomId !== currentRoomId.value) {
    return
  }

  // 去重：先按client_msg_id匹配（pending消息确认），再按数据库id匹配
  const idx = messages.value.findIndex(m => m.client_msg_id && message.client_msg_id && m.client_msg_id === message.client_msg_id)
  if (idx > -1) {
    // 服务器确认了pending消息，用服务器返回的完整字段覆盖
    messages.value[idx] = {
      ...messages.value[idx],
      ...message,
      room_id: msgRoomId,
      _status: 'sent' as const,
      is_outgoing: isMyMsg,
      is_read: message.is_read === true,
      status: message.status || 'sent',
    }
    shouldAutoScroll.value = true
    nextTick(() => scrollToBottom())
    return
  }

  // 按数据库id去重（防止WS多channel重复推送）
  if (message.id) {
    const existingById = messages.value.findIndex(m => m.id === message.id)
    if (existingById > -1) {
      // 已存在，不重复添加
      return
    }
  }

  // 新消息，追加到列表
  messages.value.push({
    ...message,
    room_id: msgRoomId,
    _status: 'sent' as const,
    is_outgoing: isMyMsg,
    is_read: message.is_read === true,
    status: message.status || 'sent',
  })

  shouldAutoScroll.value = true
  nextTick(() => scrollToBottom())

  // 自动标记已读：当前聊天窗口正是该房间，且消息来自对方，且页面可见
  if (!isMyMsg && document.visibilityState === 'visible') {
    if (autoReadTimer) clearTimeout(autoReadTimer)
    autoReadTimer = setTimeout(() => {
      autoReadTimer = null
      markCurrentRoomRead()
    }, 300)
  }
}

function handleRecallEvent(data: any) {

  const messageId = data.data?.message_id

  if (!messageId) return

  const idx = messages.value.findIndex(m => m.id === messageId)

  if (idx > -1) {

    messages.value[idx].is_deleted = true

  }

}

function handleForceDisconnect(_data: any) {
  // 被踢下线不需要重连，新连接已经建立
}

function handlePresence(data: any) {
  const { user_id, room_id, online } = data.data || {}
  console.log('[PRESENCE] received', { user_id, room_id, online })
  if (!room_id) return
  const roomIdx = rooms.value.findIndex((r: any) => r.id === room_id)
  if (roomIdx > -1) {
    rooms.value[roomIdx]._otherOnline = !!online
    console.log('[PRESENCE] set room', room_id, 'online=', !!online)
  } else {
    console.log('[PRESENCE] room not found', room_id)
  }
}

function handleError(data: any) {
  // 后端返回的 error 事件：将最近一条 sending 状态的消息标记为 failed
  const errMsg = data?.data?.message || '发送失败'
  console.error('WS error:', errMsg)
  // 找到最近一条 _status=sending 的消息（没有client_msg_id匹配时兜底处理最后一条）
  for (let i = messages.value.length - 1; i >= 0; i--) {
    if (messages.value[i]._status === 'sending') {
      messages.value[i]._status = 'failed' as const
      break
    }
  }
}

function handleReadEvent(data: any) {
  const { room_id, user_id } = data.data || {}
  console.log('[READ EVENT] received', { room_id, user_id })
  if (!room_id) return
  let changed = false
  messages.value = messages.value.map(msg => {
    if (msg.room_id === room_id && msg.is_outgoing && !msg.is_read) {
      changed = true
      console.log('[READ EVENT] mark msg as read', msg.id)
      return { ...msg, is_read: true, status: 'read' }
    }
    return msg
  })
  if (changed) {
    console.log('[READ EVENT] updated messages')
  }
}

function handlePinResult(data: any) {
  const { room_id, is_pinned } = data.data || {}
  if (!room_id) return
  const idx = rooms.value.findIndex(r => r.id === room_id)
  if (idx > -1) {
    rooms.value[idx]._is_pinned = !!is_pinned
  }
}

function handleMuteResult(data: any) {
  const { room_id, is_muted } = data.data || {}
  if (!room_id) return
  const idx = rooms.value.findIndex(r => r.id === room_id)
  if (idx > -1) {
    rooms.value[idx]._is_muted = !!is_muted
  }
}

function handleReportResult(data: any) {
  const { message_id, status } = data.data || {}
  console.log('[REPORT RESULT]', { message_id, status })
  if (status === 'submitted') {
    alert('举报已提交，感谢您的反馈')
  }
}

function handleMuteNotification(data: any) {
  const { room_id, message, client_msg_id } = data.data || {}
  if (!room_id) return
  let idx = -1
  if (client_msg_id) {
    idx = messages.value.findIndex(m => m.client_msg_id === client_msg_id)
  }
  if (idx === -1) {
    idx = messages.value.findIndex(m => m.room_id === room_id && m.is_outgoing && !m._mute_notified)
  }
  if (idx > -1) {
    messages.value[idx]._mute_notified = true
    messages.value[idx]._mute_message = message || '该用户已开启免打扰'
  }
}

watch(() => store.isLoggedIn, (loggedIn) => {
  if (loggedIn) loadRooms()
})

async function ensureRoomWithUser(targetUserId: string) {
  const userId = myId.value
  const resp = await fetch('/api/im/rooms/', {
    method: 'POST',
    headers: { 'X-User-Id': userId, 'Content-Type': 'application/json' },
    body: JSON.stringify({ type: 'private', target_user_id: targetUserId }),
  })
  if (!resp.ok) { console.error('创建会话失败: HTTP', resp.status); return null }
  const res = await resp.json()
  if (res.code !== 0) { console.error('创建会话失败:', res.message); return null }
  return res.data
}

onMounted(async () => {
  // 先注册所有WS事件处理器，确保任何分支都不会跳过注册
  on('message', handleChatMessage)
  on('recall', handleRecallEvent)
  on('error', handleError)
  on('force_disconnect', handleForceDisconnect)
  on('presence', handlePresence)
  on('read_event', handleReadEvent)
  on('pin_result', handlePinResult)
  on('mute_result', handleMuteResult)
  on('mute_notification', handleMuteNotification)
  on('report_result', handleReportResult)
  document.addEventListener('click', closeAllMenus)
  document.addEventListener('visibilitychange', onVisibilityChange)
  window.addEventListener('focus', onWindowFocus)

  // 定时刷新会话列表（30秒），自动获取最新消息预览和未读数
  refreshTimer = setInterval(() => {
    if (store.isLoggedIn) {
      loadRooms(false)
    }
  }, 30000)

  if (store.isLoggedIn) {
    if (!store.user) {
      try { await store.fetchUser() } catch {}
    }
    // 检查URL参数，如果有teacher_id则创建或复用会话
    const teacherId = route.query.teacher_id as string
    if (teacherId) {
      const room = await ensureRoomWithUser(teacherId)
      router.replace({ path: '/messages' })
      if (room) {
        await loadRooms()
        // 确保新会话在列表中
        if (!rooms.value.find(r => r.id === room.id)) {
            rooms.value.unshift({
              ...room,
              _is_pinned: room.is_pinned || false,
              _is_muted: room.is_muted || false,
              _avatar: room.avatar || '',
              _otherOnline: room.other_online || false,
              _otherUserId: room.other_user_id || teacherId || null,
              unread_count: room.unread_count || 0,
            })
          }
        selectRoom(room)
        // 新建会话后通过WS动态加入room组，无需刷新即可接收presence等广播事件
        if (isConnected()) {
          send({ type: 'join_room', data: { room_id: room.id } })
        }
        return
      }
    }
    loadRooms()
  }
})

onUnmounted(() => {
  currentRoomId.value = null
  off('message', handleChatMessage)
  off('recall', handleRecallEvent)
  off('error', handleError)
  off('force_disconnect', handleForceDisconnect)
  off('presence', handlePresence)
  off('read_event', handleReadEvent)
  off('pin_result', handlePinResult)
  off('mute_result', handleMuteResult)
  off('mute_notification', handleMuteNotification)
  off('report_result', handleReportResult)
  document.removeEventListener('click', closeAllMenus)
  document.removeEventListener('visibilitychange', onVisibilityChange)
  window.removeEventListener('focus', onWindowFocus)
  if (refreshTimer) { clearInterval(refreshTimer); refreshTimer = null }
  if (autoReadTimer) { clearTimeout(autoReadTimer); autoReadTimer = null }
})

</script>


<style scoped>
.messages-page {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  width: 100%;
  height: 100vh;
  background: #F5F5F5;
  overflow: hidden;
  padding: 4px;
  padding-top: 120px;
  margin: 0;
  z-index: 50;
  box-sizing: border-box;
}

.messages-container {
  display: grid;
  grid-template-columns: 300px 1fr;
  height: 100%;
  width: 100%;
  max-width: 1200px;
  margin: 0 auto;
  background: transparent;
  gap: 4px;
  box-sizing: border-box;
}

.rooms-sidebar {
  display: flex;
  flex-direction: column;
  background: #fff;
  height: 100%;
  overflow: hidden;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}

.sidebar-header {
  height: 52px;
  display: flex;
  align-items: center;
  padding: 0 16px;
  border-bottom: 1px solid #F0F0F0;
  background: #fff;
  flex-shrink: 0;
  border-radius: 10px 10px 0 0;
}

.header-title {
  font-size: 18px;
  font-weight: 600;
  color: #1A1A1A;
}

.rooms-list {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
}

.room-item {
  display: flex;
  align-items: center;
  padding: 8px 12px;
  cursor: pointer;
  transition: all 0.2s;
  margin: 0 4px;
  border-radius: 8px;
}

.room-item:hover { background: #FFF0F0; }
.room-item.active {
  background: #FFF0F0;
  box-shadow: inset 3px 0 0 #E62129;
}

.room-avatar {
  position: relative;
  width: 44px;
  height: 44px;
  border-radius: 10px;
  background: #E62129;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  font-weight: 600;
  overflow: hidden;
  flex-shrink: 0;
  margin-right: 12px;
}

.room-avatar .avatar-img { width: 100%; height: 100%; object-fit: cover; }

.pin-icon { font-size: 12px; display: block; margin-bottom: 2px; }

.room-info { flex: 1; min-width: 0; }

.room-name {
  font-size: 15px;
  font-weight: 600;
  color: #1A1A1A;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  display: flex;
  align-items: center;
  gap: 4px;
}

.mute-icon { font-size: 10px; opacity: 0.5; }

.room-preview {
  font-size: 13px;
  color: #8C8C8C;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-top: 2px;
}

.room-meta {
  text-align: right;
  flex-shrink: 0;
  margin-left: 6px;
}

.room-time { font-size: 12px; color: #b0b0b0; }

.unread-badge {
  background: #E62129;
  color: #fff;
  font-size: 11px;
  min-width: 18px;
  height: 18px;
  line-height: 18px;
  border-radius: 9px;
  padding: 0 5px;
  text-align: center;
  margin-bottom: 2px;
}

.sidebar-resizer {
  width: 6px;
  cursor: col-resize;
  background: #e8e8e8;
  height: 100%;
  transition: background 0.15s;
  flex-shrink: 0;
}

.sidebar-resizer:hover { background: #E62129; }

.chat-area {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: transparent;
  overflow: hidden;
  gap: 4px;
}

.chat-header {
  height: 52px;
  display: flex;
  align-items: center;
  padding: 0 16px;
  border-bottom: 1px solid #F0F0F0;
  background: #fff;
  flex-shrink: 0;
  border-radius: 10px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}

.chat-avatar {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: #E62129;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 15px;
  font-weight: 600;
  overflow: hidden;
  margin-right: 12px;
  flex-shrink: 0;
}

.chat-avatar .avatar-img { width: 100%; height: 100%; object-fit: cover; }

.chat-info { flex: 1; min-width: 0; display: flex; flex-direction: column; justify-content: center; }
.chat-info-top { display: flex; align-items: center; gap: 12px; min-width: 0; }
.chat-name { font-size: 16px; font-weight: 600; color: #1A1A1A; flex-shrink: 0; }
.chat-status { font-size: 12px; margin-top: 2px; }
.chat-status.online { color: #E62129; }
.chat-status.offline { color: #b0b0b0; }

.profile-marquee-link {
  flex: 1;
  min-width: 0;
  display: block;
  color: #666;
  text-decoration: none;
  font-size: 14px;
  overflow: hidden;
}

.profile-marquee {
  position: relative;
  width: 100%;
  overflow: hidden;
  white-space: nowrap;
}

.profile-marquee-text {
  display: inline-block;
  padding-left: 100%;
  animation: marquee 12s linear infinite;
}

.profile-marquee-link:hover .profile-marquee-text {
  color: #E62129;
  animation-play-state: paused;
}

@keyframes marquee {
  0% { transform: translateX(0); }
  100% { transform: translateX(-100%); }
}

.chat-body {
  flex: 1 1 auto;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 8px;
  min-height: 0;
  background: #fff;
  border-radius: 10px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}

.loading-more, .load-more-btn {
  text-align: center;
  font-size: 12px;
  color: #999;
  padding: 8px;
  margin-bottom: 8px;
}

.load-more-btn { cursor: pointer; }
.load-more-btn:hover { color: #E62129; }

.msg-time-divider {
  text-align: center;
  margin: 12px 0;
}
.msg-time-divider span {
  font-size: 11px;
  color: #b0b0b0;
  background: #e8e8e8;
  padding: 2px 8px;
  border-radius: 4px;
}

.msg-status.sent { color: #b0b0b0; }
.msg-status.read { color: #E62129; }

.chat-message {
  display: flex;
  margin-bottom: 16px;
  align-items: flex-start;
}

.chat-message.self { flex-direction: row-reverse; justify-content: flex-start; }
.chat-message.system { justify-content: center; }
.chat-message.failed .msg-text { opacity: 0.6; }

.msg-avatar {
  width: 36px;
  height: 36px;
  border-radius: 6px;
  background: #E63946;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 600;
  overflow: hidden;
  flex-shrink: 0;
  margin: 0 10px;
}

.msg-avatar .avatar-img { width: 100%; height: 100%; object-fit: cover; }
.self .msg-avatar { background: #E62129; }

.msg-content {
  max-width: 65%;
  display: flex;
  flex-direction: column;
}

.msg-text {
  padding: 10px 14px;
  border-radius: 10px;
  font-size: 14px;
  line-height: 1.5;
  word-wrap: break-word;
  background: #F8F9FA;
  color: #1A1A1A;
  white-space: pre-wrap;
  border: 1px solid #F0F0F0;
}

.self .msg-text { background: #95ec69; color: #333; border-color: #95ec69; }

.msg-text.system-text {
  background: transparent;
  color: #b0b0b0;
  font-size: 12px;
  text-align: center;
}

.msg-image img {
  max-width: 200px;
  max-height: 200px;
  border-radius: 6px;
  cursor: pointer;
}

.video-player { max-width: 300px; border-radius: 6px; }

.msg-audio {
  display: flex;
  align-items: center;
  background: #fff;
  padding: 8px 12px;
  border-radius: 6px;
  min-width: 100px;
}

.self .msg-audio { background: #95ec69; flex-direction: row-reverse; color: #333; }

.audio-play-btn {
  background: none;
  border: none;
  cursor: pointer;
  color: #E62129;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
}

.self .audio-play-btn { color: #333; }
.audio-icon { width: 20px; height: 20px; }

.audio-duration {
  font-size: 12px;
  color: #999;
  margin-left: 8px;
  margin-right: 8px;
}

.self .audio-duration { color: #666; }

.msg-file {
  display: flex;
  align-items: center;
  background: #F8F9FA;
  padding: 12px;
  border-radius: 10px;
  cursor: pointer;
  min-width: 200px;
  border: 1px solid #F0F0F0;
}

.self .msg-file { background: #95ec69; color: #333; border-color: #95ec69; }

.file-icon {
  width: 36px;
  height: 36px;
  margin-right: 10px;
  color: #E62129;
  flex-shrink: 0;
}

.self .file-icon { color: #333; }
.file-info { flex: 1; min-width: 0; }

.file-name {
  font-size: 13px;
  color: #333;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.file-size { font-size: 11px; color: #999; margin-top: 2px; }

.msg-recalled {
  font-size: 12px;
  color: #b0b0b0;
  font-style: italic;
  padding: 4px 0;
}

.msg-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 4px;
  font-size: 11px;
}

.self .msg-meta { justify-content: flex-end; }
.msg-time { color: #b0b0b0; }
.msg-status { font-size: 11px; }
.msg-status.sending { color: #b0b0b0; }
.msg-status.failed { color: #dc2626; cursor: pointer; }
.msg-status.sent { color: #b0b0b0; }
.msg-status.read { color: #E62129; }

.chat-footer {
  border-top: 1px solid #F0F0F0;
  background: #fff;
  flex-shrink: 0;
  border-radius: 10px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
  overflow: hidden;
}

.chat-input-wrapper {
  display: flex;
  flex-direction: column;
  background: #fff;
  position: relative;
  height: 100%;
}

.chat-resizer {
  height: 6px;
  cursor: row-resize;
  background: #e0e0e0;
  transition: background 0.15s;
  flex-shrink: 0;
}

.chat-resizer:hover {
  background: #E62129;
}

.pending-attachments {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 8px 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.attachment-item {
  position: relative;
  display: flex;
  align-items: center;
  padding: 6px 8px;
  background: #f5f5f5;
  border-radius: 6px;
  min-width: 180px;
  max-width: 280px;
}

.attachment-thumb {
  width: 40px;
  height: 40px;
  border-radius: 4px;
  background: #e8e8e8;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-right: 8px;
  overflow: hidden;
}

.attachment-thumb img { width: 100%; height: 100%; object-fit: cover; }
.video-thumb, .file-thumb { color: #E62129; }
.video-thumb svg, .file-thumb svg { width: 22px; height: 22px; }

.attachment-info { flex: 1; min-width: 0; }

.attachment-name {
  font-size: 12px;
  color: #333;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.attachment-size { font-size: 11px; color: #999; margin-top: 2px; }

.attachment-remove {
  position: absolute;
  top: 2px;
  right: 2px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: rgba(0,0,0,0.5);
  border: none;
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
}

.attachment-remove svg { width: 12px; height: 12px; }

.chat-input {
  width: 100%;
  border: none;
  outline: none;
  padding: 8px 12px;
  font-size: 14px;
  resize: none;
  background: #F8F9FA;
  font-family: inherit;
  line-height: 1.5;
  min-height: 60px;
  box-sizing: border-box;
  flex: 1 1 auto;
  border-radius: 8px;
  overflow-y: auto;
}

.chat-input-toolbar {
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  box-sizing: border-box;
  background: #fff;
  flex-shrink: 0;
}

.input-icons { display: flex; gap: 8px; }

.input-icon-btn {
  width: 32px;
  height: 32px;
  border: none;
  background: #F8F9FA;
  border-radius: 8px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #666;
  padding: 0;
  transition: all 0.2s;
}

.input-icon-btn:hover { background: #FFF0F0; color: #E62129; }
.input-icon-btn.recording { color: #dc2626; background: rgba(220,38,38,0.1); }
.input-icon-btn svg { width: 20px; height: 20px; }

.chat-send {
  padding: 8px 20px;
  background: #E62129;
  color: #fff;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
  transition: all 0.2s;
}

.chat-send:hover { background: #c41c1f; }

.chat-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #b0b0b0;
  background: #f5f5f5;
}

.empty-icon { margin-bottom: 16px; opacity: 0.4; }
.empty-icon svg { width: 64px; height: 64px; }
.empty-text { font-size: 14px; }

.image-preview-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.9);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  cursor: zoom-out;
}

.image-preview-overlay img {
  max-width: 90%;
  max-height: 90%;
  object-fit: contain;
}

.context-menu {
  position: fixed;
  background: #fff;
  border-radius: 6px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.15);
  z-index: 1001;
  overflow: hidden;
  min-width: 120px;
}

.context-item {
  padding: 8px 16px;
  font-size: 14px;
  color: #333;
  cursor: pointer;
  transition: all 0.2s;
}

.context-item:hover { background: #f5f5f5; }
.context-item.danger { color: #dc2626; }
.context-item.danger:hover { background: #fef2f2; }

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1002;
}

.modal-content {
  background: #fff;
  border-radius: 8px;
  min-width: 360px;
  max-width: 480px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.2);
  overflow: hidden;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid #eee;
}

.modal-header h3 { margin: 0; font-size: 16px; font-weight: 600; }
.modal-close { font-size: 24px; cursor: pointer; color: #999; line-height: 1; }
.modal-body { padding: 16px 20px; max-height: 400px; overflow-y: auto; }

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 12px 20px;
  border-top: 1px solid #eee;
}

.btn {
  padding: 8px 20px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  border: none;
}

.btn-secondary { background: #F8F9FA; color: #333; }
.btn-primary { background: #E62129; color: #fff; }

.forward-msg-preview {
  background: #f5f5f5;
  padding: 10px;
  border-radius: 6px;
  font-size: 13px;
  color: #666;
  margin-bottom: 12px;
}

.forward-room-list { display: flex; flex-direction: column; gap: 4px; }

.forward-room-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px;
  cursor: pointer;
  border-radius: 6px;
}

.forward-room-item:hover, .forward-room-item.selected { background: #f5f5f5; }
.forward-room-name { font-size: 14px; }

.room-avatar.small {
  width: 32px;
  height: 32px;
  font-size: 14px;
  margin-right: 0;
}

.report-reasons {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.report-reason {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  cursor: pointer;
  padding: 6px 0;
}

.report-textarea {
  width: 100%;
  border: 1px solid #e8e8e8;
  border-radius: 4px;
  padding: 8px;
  font-size: 14px;
  resize: vertical;
  font-family: inherit;
  box-sizing: border-box;
}
</style>

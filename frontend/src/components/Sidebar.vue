<template>
  <div class="sidebar-float">
    <div class="sidebar-item sidebar-consult" @click="handleConsult">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
        <circle cx="12" cy="7" r="4"/>
      </svg>
      <span>客服</span>
    </div>
    <div class="sidebar-item" @click="handleFavorite">
      <div class="fav-icon-wrap">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
        </svg>
        <span v-if="favCount > 0" class="fav-badge">{{ favCount }}</span>
      </div>
      <span>收藏</span>
    </div>
    <div class="sidebar-item" @click="handleShortlist">
      <div class="shortlist-icon-wrap">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="9" cy="21" r="1"/>
          <circle cx="20" cy="21" r="1"/>
          <path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/>
        </svg>
        <span v-if="shortlistCount > 0" class="shortlist-badge">{{ shortlistCount }}</span>
      </div>
      <span>备选</span>
    </div>
    <div class="sidebar-item" @click="handleChat">
      <div class="chat-icon-wrap">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>
        </svg>
        <span v-if="unreadCount > 0" class="chat-badge">{{ unreadCount }}</span>
      </div>
      <span>沟通</span>
    </div>
    <div class="sidebar-item sidebar-backtop" @click="scrollToTop">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <polyline points="18 15 12 9 6 15"/>
      </svg>
      <span>顶部</span>
    </div>

    <!-- 收藏夹弹窗 -->
    <div v-if="showFavPanel" class="fav-panel">
      <div class="fav-panel-header">
        <span>我的收藏</span>
        <span class="fav-panel-close" @click="showFavPanel = false">✕</span>
      </div>
      <div class="fav-panel-body">
        <div v-if="favList.length === 0" class="fav-empty">暂无收藏</div>
        <div v-for="item in favList" :key="item.id" class="fav-item" @click="goToTeacher(item.teacher_id)">
          <div class="fav-item-avatar">{{ (item.teacher_display_name || item.teacher_name)?.[0] || '师' }}</div>
          <div class="fav-item-info">
            <div class="fav-item-name">{{ item.teacher_display_name || item.teacher_name }}</div>
            <div class="fav-item-meta">{{ item.subject || '教师' }} · ¥{{ item.price_min || 0 }}~{{ item.price_max || 0 }}/时</div>
          </div>
          <span class="fav-item-remove" @click.stop="removeFavorite(item.teacher_id)">✕</span>
        </div>
      </div>
    </div>

    <!-- 备选夹弹窗 -->
    <div v-if="showShortlistPanel" class="shortlist-panel">
      <div class="shortlist-panel-header">
        <span>我的备选</span>
        <span class="shortlist-panel-close" @click="showShortlistPanel = false">✕</span>
      </div>
      <div class="shortlist-panel-body">
        <div v-if="shortlistList.length === 0" class="shortlist-empty">暂无备选</div>
        <div v-for="item in shortlistList" :key="item.id" class="shortlist-item" @click="goToTeacher(item.teacher_id)">
          <div class="shortlist-item-avatar">{{ (item.teacher_display_name || item.teacher_name)?.[0] || '师' }}</div>
          <div class="shortlist-item-info">
            <div class="shortlist-item-name">{{ item.teacher_display_name || item.teacher_name }}</div>
            <div class="shortlist-item-meta">{{ item.subject || '教师' }} · ¥{{ item.price_min || 0 }}~{{ item.price_max || 0 }}/时</div>
          </div>
          <span class="shortlist-item-remove" @click.stop="removeShortlist(item.teacher_id)">✕</span>
        </div>
      </div>
    </div>

    <!-- 客服弹窗 -->
    <div v-if="showConsultPanel" class="consult-panel">
      <div class="consult-panel-header">
        <span>联系客服</span>
        <span class="consult-panel-close" @click="showConsultPanel = false">✕</span>
      </div>
      <div class="consult-panel-body">
        <div class="consult-qrcode">
          <img :src="wechatQr" alt="微信客服" @error="qrError.wechat = true" />
          <p v-if="qrError.wechat" class="qr-error">请添加微信二维码图片</p>
          <p v-else>微信客服</p>
        </div>
        <div class="consult-qrcode">
          <img :src="qqQr" alt="QQ客服" @error="qrError.qq = true" />
          <p v-if="qrError.qq" class="qr-error">请添加 QQ 二维码图片</p>
          <p v-else>QQ 客服</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { favoriteApi, shortlistApi } from '@/api/order'
import { useWebSocket } from '@/composables/useWebSocket'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const store = useUserStore()
const { on, off, isConnected } = useWebSocket()
const showFavPanel = ref(false)
const showShortlistPanel = ref(false)
const showConsultPanel = ref(false)
const wechatQr = '/wechat-qr.png'
const qqQr = '/qq-qr.png'
const qrError = reactive({ wechat: false, qq: false })
const favCount = ref(0)
const favList = ref<any[]>([])
const shortlistCount = ref(0)
const shortlistList = ref<any[]>([])
const unreadCount = ref(0)

async function loadUnreadCount() {
  const userId = store.user?.id
  if (!userId) return
  try {
    const res = await fetch('/api/im/unread-count/', {
      headers: { 'X-User-Id': String(userId) },
    })
    const data = await res.json()
    unreadCount.value = data.data?.total || 0
  } catch {}
}

function handleUnreadCount(data: any) {
  if (data.data) {
    unreadCount.value = data.data.total || 0
  }
}

function handleConsult() {
  showFavPanel.value = false
  showShortlistPanel.value = false
  showConsultPanel.value = !showConsultPanel.value
}

async function handleFavorite() {
  showShortlistPanel.value = false
  showFavPanel.value = !showFavPanel.value
  if (showFavPanel.value) {
    await loadFavorites()
  }
}

async function handleShortlist() {
  showFavPanel.value = false
  showShortlistPanel.value = !showShortlistPanel.value
  if (showShortlistPanel.value) {
    await loadShortlists()
  }
}

async function loadFavorites() {
  if (!store.isLoggedIn) return
  try {
    const res = await favoriteApi.list()
    favList.value = res.results || []
    favCount.value = res.count || favList.value.length
  } catch {}
}

async function loadShortlists() {
  if (!store.isLoggedIn) return
  try {
    const res = await shortlistApi.list()
    shortlistList.value = res.results || []
    shortlistCount.value = res.count || shortlistList.value.length
  } catch {}
}

async function removeFavorite(teacherId: string) {
  try {
    await favoriteApi.remove(teacherId)
    favList.value = favList.value.filter(f => f.teacher_id !== teacherId)
    favCount.value = favList.value.length
  } catch {}
}

async function removeShortlist(teacherId: string) {
  try {
    await shortlistApi.remove(teacherId)
    shortlistList.value = shortlistList.value.filter(s => s.teacher_id !== teacherId)
    shortlistCount.value = shortlistList.value.length
  } catch {}
}

function goToTeacher(teacherId: string) {
  showFavPanel.value = false
  showShortlistPanel.value = false
  router.push(`/teachers/${teacherId}`)
}

function handleChat() {
  unreadCount.value = 0
  router.push('/messages')
}

function scrollToTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function onDocClick(e: MouseEvent) {
  const target = e.target as HTMLElement
  if (showFavPanel.value && !target.closest('.fav-panel') && !target.closest('.sidebar-item')) {
    showFavPanel.value = false
  }
  if (showShortlistPanel.value && !target.closest('.shortlist-panel') && !target.closest('.sidebar-item')) {
    showShortlistPanel.value = false
  }
  if (showConsultPanel.value && !target.closest('.consult-panel') && !target.closest('.sidebar-item')) {
    showConsultPanel.value = false
  }
}

function onFavoriteChange() {
  loadFavorites()
}

function onShortlistChange() {
  loadShortlists()
}

let listenersRegistered = false

function registerWsListeners() {
  if (listenersRegistered) return
  on('unread_count', handleUnreadCount)
  on('message', handleNewMessage)
  listenersRegistered = true
}

function refreshUnreadCount() {
  if (listenersRegistered) {
    loadUnreadCount()
  }
}

onMounted(() => {
  document.addEventListener('click', onDocClick)
  window.addEventListener('favorite-change', onFavoriteChange)
  window.addEventListener('shortlist-change', onShortlistChange)
  if (store.isLoggedIn) {
    loadFavorites()
    loadShortlists()
    registerWsListeners()
    if (store.user?.id) {
      loadUnreadCount()
    }
  }
})

// 监听登录状态变化：用户登录后注册WS监听，连接建立后自动推送未读数
watch(() => store.isLoggedIn, (loggedIn) => {
  if (loggedIn) {
    loadFavorites()
    loadShortlists()
    registerWsListeners()
  }
})

// 监听用户信息变化，确保user.id可用后再获取未读数
watch(() => store.user?.id, (userId) => {
  if (userId) {
    loadUnreadCount()
  }
})

function handleNewMessage(data: any) {
  if (data.data && data.data.sender_id !== undefined) {
    // 收到新消息时刷新未读数
    loadUnreadCount()
  }
}

onUnmounted(() => {
  document.removeEventListener('click', onDocClick)
  window.removeEventListener('favorite-change', onFavoriteChange)
  window.removeEventListener('shortlist-change', onShortlistChange)
  off('unread_count', handleUnreadCount)
  off('message', handleNewMessage)
})
</script>

<style scoped>
.sidebar-float {
  position: fixed;
  right: 20px;
  top: 50%;
  transform: translateY(-50%);
  display: flex;
  flex-direction: column;
  gap: 1px;
  z-index: 1000;
}

.sidebar-item {
  width: 50px;
  height: 50px;
  background: #fff;
  border: 1px solid #e5e5e5;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.3s ease;
  position: relative;
}

.sidebar-item svg {
  width: 22px;
  height: 22px;
  color: #666;
}

.sidebar-item span {
  font-size: 11px;
  color: #666;
  margin-top: 2px;
}

.sidebar-item:hover {
  background: #f5f5f5;
}

.sidebar-consult {
  background: #E62129 !important;
  border-color: #E62129 !important;
}

.sidebar-consult svg {
  color: #fff !important;
}

.sidebar-consult span {
  color: #fff !important;
}

.sidebar-consult:hover {
  background: #DC2626 !important;
}



/* 收藏角标 */
.fav-icon-wrap {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}
.fav-badge {
  position: absolute;
  top: -8px;
  right: -10px;
  background: #EF4444;
  color: #fff;
  font-size: 10px;
  min-width: 16px;
  height: 16px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 4px;
  font-weight: 600;
  border: 1.5px solid #fff;
}

/* 备选角标 */
.shortlist-icon-wrap {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}
.shortlist-badge {
  position: absolute;
  top: -8px;
  right: -10px;
  background: #EF4444;
  color: #fff;
  font-size: 10px;
  min-width: 16px;
  height: 16px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 4px;
  font-weight: 600;
  border: 1.5px solid #fff;
}

.chat-icon-wrap {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}
.chat-badge {
  position: absolute;
  top: -8px;
  right: -10px;
  background: #EF4444;
  color: #fff;
  font-size: 10px;
  min-width: 16px;
  height: 16px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 4px;
  font-weight: 600;
  border: 1.5px solid #fff;
}

/* 收藏夹面板 */
.fav-panel {
  position: absolute;
  right: 55px;
  top: 50px;
  width: 300px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.15);
  overflow: hidden;
  z-index: 1001;
}
.fav-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid #f0f0f0;
  font-size: 15px;
  font-weight: 600;
  color: #1F2937;
}
.fav-panel-close {
  cursor: pointer;
  color: #9CA3AF;
  font-size: 16px;
}
.fav-panel-close:hover { color: #EF4444; }
.fav-panel-body {
  max-height: 360px;
  overflow-y: auto;
}
.fav-empty {
  padding: 40px 0;
  text-align: center;
  color: #9CA3AF;
  font-size: 14px;
}
.fav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 16px;
  cursor: pointer;
  transition: background 0.2s;
}
.fav-item:hover { background: #F9FAFB; }
.fav-item-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, #2563EB, #3B82F6);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 600;
  flex-shrink: 0;
}
.fav-item-info { flex: 1; min-width: 0; }
.fav-item-name { font-size: 14px; font-weight: 500; color: #1F2937; }
.fav-item-meta { font-size: 12px; color: #9CA3AF; margin-top: 2px; }
.fav-item-remove {
  color: #D1D5DB;
  font-size: 14px;
  cursor: pointer;
  padding: 4px;
}
.fav-item-remove:hover { color: #EF4444; }

/* 备选夹面板 */
.shortlist-panel {
  position: absolute;
  right: 55px;
  top: 100px;
  width: 300px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.15);
  overflow: hidden;
  z-index: 1001;
}
.shortlist-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid #f0f0f0;
  font-size: 15px;
  font-weight: 600;
  color: #1F2937;
}
.shortlist-panel-close {
  cursor: pointer;
  color: #9CA3AF;
  font-size: 16px;
}
.shortlist-panel-close:hover { color: #EF4444; }
.shortlist-panel-body {
  max-height: 360px;
  overflow-y: auto;
}
.shortlist-empty {
  padding: 40px 0;
  text-align: center;
  color: #9CA3AF;
  font-size: 14px;
}
.shortlist-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 16px;
  cursor: pointer;
  transition: background 0.2s;
}
.shortlist-item:hover { background: #F9FAFB; }
.shortlist-item-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, #2563EB, #3B82F6);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 600;
  flex-shrink: 0;
}
.shortlist-item-info { flex: 1; min-width: 0; }
.shortlist-item-name { font-size: 14px; font-weight: 500; color: #1F2937; }
.shortlist-item-meta { font-size: 12px; color: #9CA3AF; margin-top: 2px; }
.shortlist-item-remove {
  color: #D1D5DB;
  font-size: 14px;
  cursor: pointer;
  padding: 4px;
}
.shortlist-item-remove:hover { color: #EF4444; }

/* 客服弹窗 */
.consult-panel {
  position: absolute;
  right: 55px;
  top: 0;
  width: 220px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.15);
  overflow: hidden;
  z-index: 1001;
}
.consult-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid #f0f0f0;
  font-size: 15px;
  font-weight: 600;
  color: #1F2937;
}
.consult-panel-close {
  cursor: pointer;
  color: #9CA3AF;
  font-size: 16px;
}
.consult-panel-close:hover { color: #EF4444; }
.consult-panel-body {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.consult-qrcode {
  text-align: center;
}
.consult-qrcode img {
  width: 160px;
  height: 160px;
  object-fit: contain;
  border-radius: 8px;
  border: 1px solid #F3F4F6;
}
.consult-qrcode p {
  margin: 8px 0 0;
  font-size: 13px;
  color: #6B7280;
}
.consult-qrcode .qr-error {
  color: #EF4444;
}
</style>

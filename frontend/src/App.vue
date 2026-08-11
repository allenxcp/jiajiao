<template>
  <div id="app" class="app-container">
    <Header />
    <main class="main-content">
      <router-view />
    </main>
    <Footer v-if="!isMessagesPage" />
    <Sidebar />
    <LoginModal :visible="showLoginModal" @close="closeLoginModal" />
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, watch, ref } from 'vue'
import Header from '@/components/Header.vue'
import Footer from '@/components/Footer.vue'
import Sidebar from '@/components/Sidebar.vue'
import LoginModal from '@/components/LoginModal.vue'
import { useUserStore } from '@/stores/user'
import { useWebSocket } from '@/composables/useWebSocket'
import { useRoute } from 'vue-router'
import { useLoginModal } from '@/composables/useLoginModal'

const route = useRoute()
const userStore = useUserStore()
const { showLoginModal, closeLoginModal } = useLoginModal()
const { connect, disconnect, on, off } = useWebSocket()

const isMessagesPage = ref(false)

function checkMessagesPage() {
  isMessagesPage.value = window.location.pathname.startsWith('/messages')
}

checkMessagesPage()

watch(() => route.path, () => {
  checkMessagesPage()
})

let handlersRegistered = false

function handleGlobalMessage(data: any) {
  if (data.data && !window.location.pathname.startsWith('/messages')) {
    const msg = data.data
    if (
      typeof Notification !== 'undefined' &&
      msg.sender_id !== userStore.user?.id &&
      Notification.permission === 'granted'
    ) {
      new Notification('新消息', { body: msg.content || '[消息]' })
    }
  }
}

function handleGlobalUnreadCount(_data: any) {
  // Sidebar组件自己监听处理
}

function registerHandlers() {
  if (handlersRegistered) return
  on('message', handleGlobalMessage)
  on('unread_count', handleGlobalUnreadCount)
  handlersRegistered = true
}

function unregisterHandlers() {
  if (!handlersRegistered) return
  off('message', handleGlobalMessage)
  off('unread_count', handleGlobalUnreadCount)
  handlersRegistered = false
}

function connectWs() {
  const userId = userStore.user?.id
  if (userId) {
    connect(String(userId))
    registerHandlers()
  }
}

function disconnectWs() {
  disconnect()
  unregisterHandlers()
}

// 监听用户ID变化统一管理WS连接
watch(() => userStore.user?.id, (newUserId, oldUserId) => {
  if (newUserId && newUserId !== oldUserId) {
    // 登录或切换用户：断开旧连接，用新userId重连
    disconnect()
    connectWs()
  } else if (!newUserId && oldUserId) {
    // 退出登录：断开WS
    disconnectWs()
  }
})

onMounted(() => {
  if (userStore.isLoggedIn) {
    // 页面刷新：先fetchUser拉取最新用户信息，再connect WS
    userStore.fetchUser().finally(() => {
      connectWs()
    })
  }

  if (typeof Notification !== 'undefined' && Notification.permission === 'default') {
    Notification.requestPermission()
  }
})

onUnmounted(() => {
  unregisterHandlers()
})
</script>

<style>
.app-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}
.main-content {
  flex: 1;
}
</style>

<template>
  <header :class="['header', { 'scrolled': isScrolled, 'home-page': isHomePage }]">
    <div class="header-content">
      <div class="logo" @click="$router.push('/')">
        <img :src="isScrolled || !isHomePage ? '/logo_white.png' : '/logo_red.png'" alt="高迪家教1对1" class="logo-image" />
      </div>
      <nav class="nav">
        <a href="/" :class="['nav-item', currentPath === '/' ? 'active' : '']">首页</a>
        <a href="/teachers" :class="['nav-item', currentPath.includes('/teachers') ? 'active' : '']">找学伴</a>
        <a href="/demands" :class="['nav-item', currentPath.includes('/demands') ? 'active' : '']">需求广场</a>
      </nav>
      <div class="header-actions">
        <button v-if="!isLoggedIn" class="btn-auth" @click="openLoginModal">登录/注册</button>
        <div v-else class="user-actions">
          <a href="#" :class="['nav-item', currentPath.includes('/profile') ? 'active' : '']" @click.prevent="goToProfile">个人中心</a>
          <a href="#" class="nav-item text-red" @click.prevent="logout">退出登录</a>
          <div class="user-avatar">
            <img v-if="userInfo?.avatar" :src="userInfo.avatar" />
            <span v-else>{{ displayName?.[0] || '用' }}</span>
          </div>
        </div>
      </div>
    </div>
    
  </header>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { useLoginModal } from '@/composables/useLoginModal'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const { openLoginModal } = useLoginModal()
const isScrolled = ref(false)

const currentPath = computed(() => route.path)
const isHomePage = computed(() => currentPath.value === '/')
const isLoggedIn = computed(() => userStore.token)
const userInfo = computed(() => userStore.user)
const displayName = computed(() => userInfo.value?.username || userInfo.value?.phone || '')

function navigateTo(path: string) {
  router.push(path)
}

function goToProfile() {
  const role = userStore.user?.role || 'student'
  if (role === 'teacher') {
    router.push('/profile/teacher')
  } else {
    router.push('/profile/student')
  }
}

function logout() {
  userStore.logout()
  router.push('/')
}

function handleScroll() {
  isScrolled.value = window.scrollY > 50
}

onMounted(() => {
  window.addEventListener('scroll', handleScroll)
})

onUnmounted(() => {
  window.removeEventListener('scroll', handleScroll)
})
</script>

<style scoped>
.header {
  position: sticky;
  top: 0;
  z-index: 100;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
  transition: box-shadow 0.3s ease;
  min-height: 60px;
}
.header.home-page {
  background: rgba(249,246,229,0.55);
  backdrop-filter: blur(0);
  box-shadow: none;
}
.header.home-page.scrolled {
  background: rgba(255,255,255,0.88);
  backdrop-filter: blur(16px);
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
.header.scrolled {
  background: #fff;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
.header-content {
  max-width: 1200px;
  margin: 0 auto;
  padding: 16px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}
.logo-image {
  height: 84px;
  width: auto;
}
.nav {
  display: flex;
  gap: 40px;
}
.nav-item {
  font-size: 18px;
  color: #333;
  text-decoration: none;
  padding: 8px 0;
  position: relative;
  transition: color 0.3s ease;
}
.header.home-page:not(.scrolled) .nav-item {
  color: #4B5563;
}
.header.home-page:not(.scrolled) .nav-item:hover {
  color: #EB4743;
}
.header.scrolled .nav-item {
  color: #333;
}
.nav-item:hover { opacity: 0.8; }
.nav-item.active {
  font-weight: 600;
}
.nav-item.active::after {
  content: '';
  position: absolute;
  bottom: -8px;
  left: 50%;
  transform: translateX(-50%);
  width: 20px;
  height: 3px;
  background: #EB4743;
  border-radius: 2px;
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 20px;
}
.user-actions {
  display: flex;
  align-items: center;
  gap: 20px;
}
.btn-auth {
  background: #E62129;
  color: #fff;
  border: none;
  padding: 6px 24px;
  border-radius: 20px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.3s ease;
}
.btn-auth:hover { 
  background: #DC2626;
}
.header.home-page:not(.scrolled) .btn-auth {
  background: #EB4743;
  color: #fff;
  border: none;
}
.header.home-page:not(.scrolled) .btn-auth:hover {
  background: #D63F3B;
}
.header.scrolled .btn-auth {
  background: #E62129;
  color: #fff;
  border: none;
}
.header.scrolled .btn-auth:hover {
  background: #DC2626;
}
.user-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, #E62129, #DC2626);
  border: none;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
  box-shadow: 0 2px 8px rgba(230, 33, 41, 0.3);
}
.user-avatar img {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  object-fit: cover;
}
.header.scrolled .user-avatar {
  background: linear-gradient(135deg, #E62129, #DC2626);
  border: none;
}
</style>
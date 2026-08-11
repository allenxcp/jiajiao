<template>
  <div class="redirect-page"></div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const store = useUserStore()

onMounted(() => {
  const role = store.user?.role || 'student'
  if (role === 'teacher') {
    router.replace('/profile/teacher')
  } else {
    router.replace('/profile/student')
  }
})
</script>

<style scoped>
.redirect-page { min-height: 100vh; background: #F5F5F5; }
</style>

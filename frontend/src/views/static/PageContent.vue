<template>
  <div class="page-content">
    <div class="page-header">
      <h1>{{ title }}</h1>
    </div>
    <div class="page-body" v-html="formattedContent"></div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import DOMPurify from 'dompurify'
import request from '@/api/request'

const route = useRoute()
const title = ref('')
const content = ref('')

const PATH_TO_KEY: Record<string, string> = {
  '/guide': 'guide',
  '/faq': 'faq',
  '/contact': 'contact',
  '/feedback': 'feedback',
  '/about': 'about',
  '/teacher-join': 'teacher_join',
  '/partner': 'partner',
  '/careers': 'careers',
}

const formattedContent = computed(() => {
  if (!content.value) return '<p>暂无内容</p>'
  return DOMPurify.sanitize(content.value, {
    ALLOWED_TAGS: [
      'p', 'br', 'strong', 'em', 'u', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
      'ul', 'ol', 'li', 'a', 'img', 'blockquote',
      'div', 'span', 'section', 'table', 'thead', 'tbody', 'tr', 'td', 'th',
    ],
    ALLOWED_ATTR: [
      'href', 'title', 'src', 'alt',
      'class', 'style', 'colspan', 'rowspan',
    ],
  })
})

onMounted(async () => {
  const pageKey = PATH_TO_KEY[route.path]
  if (!pageKey) return

  try {
    const res = await request.get('/page-content/', { params: { page: pageKey } })
    title.value = res.title || ''
    content.value = res.content || ''
  } catch {
    content.value = '加载失败，请稍后重试'
  }
})
</script>

<style scoped>
.page-content {
  max-width: 900px;
  margin: 0 auto;
  padding: 40px 20px;
  min-height: calc(100vh - 60px);
}

.page-header {
  margin-bottom: 32px;
}

.page-header h1 {
  font-size: 28px;
  font-weight: 700;
  color: #1F2937;
  margin: 0;
}

.page-body {
  font-size: 16px;
  line-height: 1.8;
  color: #4B5563;
}

.page-body h2 {
  font-size: 22px;
  font-weight: 600;
  color: #1F2937;
  margin: 32px 0 20px;
}

.page-body h3 {
  font-size: 18px;
  font-weight: 600;
  color: #374151;
  margin: 20px 0 10px;
}

.page-body p {
  margin: 12px 0 18px;
}

.page-body ul, .page-body ol {
  margin: 12px 0;
  padding-left: 24px;
}

.page-body li {
  margin: 8px 0;
}

.page-body a {
  color: #2563EB;
  text-decoration: underline;
}

.page-body a:hover {
  color: #1D4ED8;
}

/* 流程图样式 */
:deep(.flow-two-columns) {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 32px;
  margin-top: 16px;
}

:deep(.flow-section-header) {
  font-size: 20px;
  font-weight: 700;
  color: #1F2937;
  padding: 16px 20px;
  background: #FFFFFF;
  border: 1px solid #E5E7EB;
  border-radius: 12px 12px 0 0;
  border-bottom: 2px solid #FEE2E2;
  display: flex;
  align-items: center;
  gap: 10px;
}

:deep(.flow-step) {
  display: flex;
  align-items: center;
  background: #FFFFFF;
  border-left: 1px solid #E5E7EB;
  border-right: 1px solid #E5E7EB;
  padding: 16px 20px;
  min-height: 86px;
}

:deep(.flow-step-icon) {
  width: 40px;
  height: 40px;
  min-width: 40px;
  border-radius: 50%;
  background: linear-gradient(135deg, #EF4444 0%, #DC2626 100%);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  font-weight: 700;
  margin-right: 14px;
}

:deep(.flow-step-body) {
  flex: 1;
}

:deep(.flow-step-title) {
  font-weight: 600;
  color: #1F2937;
  font-size: 15px;
  margin: 0 0 4px;
}

:deep(.flow-step-desc) {
  color: #6B7280;
  font-size: 13px;
  margin: 0;
  line-height: 1.5;
}

:deep(.flow-arrow-cell) {
  text-align: center;
  color: #9CA3AF;
  font-size: 18px;
  line-height: 1;
  padding: 4px 0;
  background: #FFFFFF;
  border-left: 1px solid #E5E7EB;
  border-right: 1px solid #E5E7EB;
}

:deep(.flow-two-columns) .flow-step:last-of-type,
:deep(.flow-two-columns) .flow-arrow-cell:last-of-type {
  border-bottom: 1px solid #E5E7EB;
  border-radius: 0 0 12px 12px;
}

@media (max-width: 768px) {
  :deep(.flow-two-columns) {
    grid-template-columns: 1fr;
    gap: 12px;
  }
}
</style>

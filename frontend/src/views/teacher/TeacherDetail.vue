<template>
  <div class="teacher-detail-page">
    <div v-if="loading" class="loading-overlay">
      <div class="loading-spinner"></div>
      <p>加载中...</p>
    </div>
    <template v-else-if="teacher">
    <!-- Hero Section -->
    <div class="hero-section">
      <div class="hero-bg"></div>
      <div class="container hero-content">
        <div class="teacher-main">
          <div class="favorite-btn" :class="{ 'star-active': isFavorited }" @click="toggleFavorite">
            <svg v-if="!isFavorited" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
            </svg>
            <svg v-else width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
              <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
            </svg>
            <span>{{ isFavorited ? '已收藏' : '收藏' }}</span>
          </div>
          <div class="teacher-avatar">
            <img v-if="teacher.avatar" :src="teacher.avatar" />
            <span v-else class="avatar-placeholder">{{ (teacher.display_name || teacher.username)?.[0] }}</span>
          </div>
          <div class="teacher-title">
            <h1 class="teacher-name">
              {{ teacher.display_name || teacher.username }}
            </h1>
            <div class="teacher-title">{{ (teacher.subjects || []).join(' · ') }} 教师</div>
            <div class="teacher-meta">
              <span v-if="teacher.graduate_school" class="meta-item">
                🎓 {{ teacher.education }} · {{ teacher.graduate_school }}
              </span>
              <span v-if="teacher.major" class="meta-item">
                📚 {{ teacher.major }}
              </span>
              <span v-if="teacher.graduation_year" class="meta-item">
                📅 {{ teacher.graduation_year }}届
              </span>
              <span class="meta-item">
                ⏳ {{ teacher.teaching_years || 0 }}年教学经验
              </span>
              <span v-if="teacher.province || teacher.city" class="meta-item">
                📍 {{ teacher.province }}{{ teacher.city ? ' · ' + teacher.city : '' }}
              </span>
              <span v-if="teacher.gender" class="meta-item">
                👤 {{ teacher.gender === 'male' ? '男' : '女' }}
              </span>
            </div>
            <div class="teacher-rating">
              <span class="star">⭐</span>
              <span class="rating-value">{{ teacher.avg_rating || 4.5 }}</span>
              <span class="review-count">({{ teacher.review_count || 0 }}条评价)</span>
              <span class="price-info">¥{{ teacher.price_min || 0 }}~{{ teacher.price_max || 0 }}/时</span>
            </div>
          </div>
          <div class="teacher-actions">
            <button class="btn btn-primary btn-large" :class="{ 'shortlisted': isShortlisted }" @click="toggleShortlist">
              {{ isShortlisted ? '已加入备选' : '加入备选' }}
            </button>
            <button class="btn btn-primary btn-large" @click="openBookingModal">
              立即预约
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Content Section -->
    <div class="content-section">
      <div class="container">
        <div class="content-wrapper">
          <!-- Left Side -->
          <main class="main-content">
            <!-- Introduction -->
            <section class="section-card">
              <h2 class="section-title">教师简介</h2>
              <p class="intro-text">
                {{ teacher.introduction || teacher.bio || '暂无简介，欢迎咨询了解更多' }}
              </p>
            </section>

            <!-- Subjects -->
            <section class="section-card">
              <h2 class="section-title">擅长科目</h2>
              <div class="subjects-grid">
                <span 
                  v-for="subject in (teacher.subjects || [])" 
                  :key="subject" 
                  class="subject-tag"
                >
                  {{ subject }}
                </span>
              </div>
            </section>

            <!-- Grade Levels -->
            <section class="section-card">
              <h2 class="section-title">适合年级</h2>
              <div class="subjects-grid">
                <span 
                  v-for="grade in (teacher.grade_levels || [])" 
                  :key="grade" 
                  class="subject-tag"
                >
                  {{ grade }}
                </span>
              </div>
            </section>

            <!-- Teach Type -->
            <section class="section-card" v-if="teacher.teach_type">
              <h2 class="section-title">授课方式</h2>
              <p class="intro-text">{{ teacher.teach_type }}</p>
            </section>

            <!-- Teaching Experience -->
            <section class="section-card" v-if="teacher.teaching_experience">
              <h2 class="section-title">教学经验</h2>
              <p class="intro-text">{{ teacher.teaching_experience }}</p>
            </section>

            <!-- Teaching Cases -->
            <section class="section-card" v-if="teacher.teaching_cases">
              <h2 class="section-title">教学案例</h2>
              <p class="intro-text">{{ teacher.teaching_cases }}</p>
            </section>

            <!-- Experience Images -->
            <section class="section-card" v-if="teacher.exp_images && teacher.exp_images.length">
              <h2 class="section-title">教学成果</h2>
              <el-carousel
                :interval="4000"
                arrow="always"
                indicator-position="outside"
                height="320px"
                class="exp-carousel"
                trigger="click"
              >
                <el-carousel-item v-for="(img, index) in teacher.exp_images" :key="index">
                  <img
                    :src="img"
                    class="exp-carousel-image"
                    :alt="'教学成果' + (index + 1)"
                    @click="openImagePreview(index)"
                  />
                </el-carousel-item>
              </el-carousel>
            </section>

            <!-- Schedule -->
            <section class="section-card" v-if="teacher.available_times && teacher.available_times.length">
              <h2 class="section-title">可上课时间</h2>
              <div class="time-table-wrapper">
                <table class="time-table">
                  <thead>
                    <tr>
                      <th class="time-header">时间</th>
                      <th>周一</th>
                      <th>周二</th>
                      <th>周三</th>
                      <th>周四</th>
                      <th>周五</th>
                      <th>周六</th>
                      <th>周日</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="period in periods" :key="period">
                      <td class="period-cell">{{ period }}</td>
                      <td v-for="day in days" :key="day" :class="['time-cell', isTeacherTimeSelected(day, period) ? 'selected' : '']">
                        <span v-if="isTeacherTimeSelected(day, period)">✓</span>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </section>

            <!-- Reviews -->
            <section class="section-card">
              <h2 class="section-title">学生评价</h2>
              <div class="reviews-list">
                <div v-for="review in reviews" :key="review.id" class="review-item">
                  <div class="review-header">
                    <div class="reviewer-info">
                      <span class="reviewer-name">{{ review.student_name || '匿名学生' }}</span>
                      <span class="review-time">{{ review.created_at?.replace('T',' ').substring(0,19) }}</span>
                    </div>
                    <div class="review-rating">
                      <span class="star">⭐</span>
                      <span>{{ review.rating }}</span>
                    </div>
                  </div>
                  <p class="review-content">{{ review.content }}</p>
                </div>
                <div v-if="!reviews.length" class="empty-reviews">
                  暂无评价，成为第一位评价的学生吧！
                </div>
              </div>
            </section>
          </main>

          <!-- Right Sidebar -->
          <aside class="sidebar">
            <div class="contact-card">
              <h3>联系教师</h3>
              <p>预约试课后可与教师沟通详细教学计划</p>
              <button class="btn btn-primary w-full" @click="openChat">
                立即沟通
              </button>
            </div>
            <div class="tips-card">
              <h3>平台保障</h3>
              <ul>
                <li>✅ 实名认证教师</li>
                <li>✅ 课程不满意可退款</li>
                <li>✅ 第三方支付保障</li>
                <li>✅ 客服全程支持</li>
              </ul>
            </div>
          </aside>
        </div>
      </div>
    </div>

    <!-- Booking Modal -->
    <div v-if="showBookingModal" class="modal-overlay">
      <div class="modal-content">
        <div class="modal-header">
          <h3>预约上课</h3>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label>选择日期（可多选）</label>
            <el-date-picker
              v-model="selectedDates"
              type="dates"
              placeholder="选择日期"
              value-format="YYYY-MM-DD"
              :disabled-date="disabledDate"
              popper-class="booking-date-picker"
              :popper-options="{ placement: 'right-start', strategy: 'fixed', modifiers: [{ name: 'offset', options: { offset: [12, 0] } }] }"
              style="width: 100%;"
            />
          </div>
          <div class="form-group">
            <label>选择时间段（可多选）<span class="label-tip">（选择多天时，取公共时间段）</span></label>
            <div class="time-slots" v-if="!loadingSlots">
              <template v-if="availableTimeSlots.length">
                <button
                  v-for="slot in availableTimeSlots"
                  :key="slot"
                  :class="[
                    'time-slot',
                    selectedTimes.includes(slot) ? 'active' : '',
                    bookedSlots.includes(slot) ? 'disabled' : ''
                  ]"
                  :disabled="bookedSlots.includes(slot)"
                  @click="handleSlotClick(slot)"
                >
                  {{ slot }}
                  <span v-if="bookedSlots.includes(slot)" class="slot-status">已预约</span>
                </button>
              </template>
              <div v-else class="no-slots">
                所选日期教师暂无可用时间段，请选择其他日期
              </div>
            </div>
            <div v-else class="loading-slots">
              加载中...
            </div>
          </div>
          <div class="form-group">
            <label>备注（选填）</label>
            <textarea v-model="note" placeholder="请输入您的需求或备注..."></textarea>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="closeBookingModal">取消预约</button>
          <button class="btn btn-primary" @click="makeAppointment" :disabled="booking">
            {{ booking ? '提交中...' : '确认预约' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Image Preview Modal -->
    <div v-if="showImagePreview" class="image-preview-overlay" @click.self="closeImagePreview" @wheel.prevent="handlePreviewWheel">
      <button class="preview-close" @click="closeImagePreview">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
      </button>
      <button v-if="teacher.exp_images.length > 1" class="preview-nav preview-prev" @click.stop="prevPreviewImage">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"></polyline></svg>
      </button>
      <div class="preview-content" @mousedown.prevent="startPan" @mousemove="onPan" @mouseup="endPan" @mouseleave="endPan">
        <img
          :src="teacher.exp_images[previewIndex]"
          class="preview-image"
          :alt="'教学成果' + (previewIndex + 1)"
          :style="previewImageStyle"
          @click.stop="toggleZoom"
          draggable="false"
        />
        <div class="preview-toolbar">
          <button class="toolbar-btn" @click.stop="zoomOut" title="缩小">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line><line x1="8" y1="11" x2="14" y2="11"></line></svg>
          </button>
          <span class="zoom-level">{{ Math.round(previewScale * 100) }}%</span>
          <button class="toolbar-btn" @click.stop="zoomIn" title="放大">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line><line x1="11" y1="8" x2="11" y2="14"></line><line x1="8" y1="11" x2="14" y2="11"></line></svg>
          </button>
          <button class="toolbar-btn" @click.stop="toggleFullscreen" title="全屏">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3"></path></svg>
          </button>
        </div>
        <div class="preview-counter">{{ previewIndex + 1 }} / {{ teacher.exp_images.length }}</div>
      </div>
      <button v-if="teacher.exp_images.length > 1" class="preview-nav preview-next" @click.stop="nextPreviewImage">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"></polyline></svg>
      </button>
    </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { teacherApi } from '@/api/user'
import { appointmentApi } from '@/api/appointment'
import { favoriteApi, shortlistApi } from '@/api/order'
import { useUserStore } from '@/stores/user'
import { handleError } from '@/utils/error'

const route = useRoute()
const router = useRouter()
const store = useUserStore()

const loading = ref(true)
const teacher = ref<any>(null)
const schedules = ref<any[]>([])
const reviews = ref<any[]>([])
const isFavorited = ref(false)
const isShortlisted = ref(false)

const showBookingModal = ref(false)
const selectedDates = ref<string[]>([])
const selectedTimes = ref<string[]>([])
const note = ref('')
const booking = ref(false)
const bookedSlots = ref<string[]>([])
const loadingSlots = ref(false)

const showImagePreview = ref(false)
const previewIndex = ref(0)
const previewScale = ref(1)
const previewOffsetX = ref(0)
const previewOffsetY = ref(0)
const isPanning = ref(false)
const panStartX = ref(0)
const panStartY = ref(0)
const panLastX = ref(0)
const panLastY = ref(0)

const periods = ['上午', '下午', '晚上']
const days = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']

const periodTimeMap: Record<string, string[]> = {
  '上午': ['08:00-09:00', '09:00-10:00', '10:00-11:00', '11:00-12:00'],
  '下午': ['13:00-14:00', '14:00-15:00', '15:00-16:00', '16:00-17:00', '17:00-18:00'],
  '晚上': ['18:00-19:00', '19:00-20:00', '20:00-21:00', '21:00-22:00'],
}

const dayNames = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']

function getDayName(dateValue: string | Date): string {
  const date = typeof dateValue === 'string' ? new Date(dateValue) : dateValue
  const dayIndex = date.getDay()
  return dayNames[dayIndex]
}

function openImagePreview(index: number) {
  previewIndex.value = index
  previewScale.value = 1
  previewOffsetX.value = 0
  previewOffsetY.value = 0
  showImagePreview.value = true
}

function closeImagePreview() {
  showImagePreview.value = false
  previewScale.value = 1
  previewOffsetX.value = 0
  previewOffsetY.value = 0
  exitFullscreen()
}

function prevPreviewImage() {
  if (!teacher.value?.exp_images?.length) return
  previewIndex.value = (previewIndex.value - 1 + teacher.value.exp_images.length) % teacher.value.exp_images.length
  resetZoom()
}

function nextPreviewImage() {
  if (!teacher.value?.exp_images?.length) return
  previewIndex.value = (previewIndex.value + 1) % teacher.value.exp_images.length
  resetZoom()
}

function resetZoom() {
  previewScale.value = 1
  previewOffsetX.value = 0
  previewOffsetY.value = 0
}

function zoomIn() {
  previewScale.value = Math.min(previewScale.value * 1.25, 5)
}

function zoomOut() {
  previewScale.value = Math.max(previewScale.value / 1.25, 0.5)
  if (previewScale.value <= 1) {
    previewOffsetX.value = 0
    previewOffsetY.value = 0
  }
}

function toggleZoom() {
  if (previewScale.value > 1) {
    resetZoom()
  } else {
    previewScale.value = 2
  }
}

function handlePreviewWheel(e: WheelEvent) {
  if (e.deltaY < 0) {
    zoomIn()
  } else {
    zoomOut()
  }
}

function startPan(e: MouseEvent) {
  if (previewScale.value <= 1) return
  isPanning.value = true
  panStartX.value = e.clientX - previewOffsetX.value
  panStartY.value = e.clientY - previewOffsetY.value
}

function onPan(e: MouseEvent) {
  if (!isPanning.value) return
  previewOffsetX.value = e.clientX - panStartX.value
  previewOffsetY.value = e.clientY - panStartY.value
}

function endPan() {
  isPanning.value = false
}

function toggleFullscreen() {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen().catch(() => {})
  } else {
    document.exitFullscreen().catch(() => {})
  }
}

function exitFullscreen() {
  if (document.fullscreenElement) {
    document.exitFullscreen().catch(() => {})
  }
}

const previewImageStyle = computed(() => ({
  transform: `translate(${previewOffsetX.value}px, ${previewOffsetY.value}px) scale(${previewScale.value})`,
  cursor: previewScale.value > 1 ? (isPanning.value ? 'grabbing' : 'grab') : 'zoom-in'
}))

const availableTimeSlots = computed(() => {
  const dates = selectedDates.value || []
  if (!dates.length || !teacher.value?.available_times) {
    return []
  }

  const teacherAvailableTimes = (teacher.value.available_times as string[]).map(t => t.trim())

  // 取所有选中日期共有的可用时间段（交集）
  let commonSlots: string[] | null = null
  for (const date of dates) {
    const dayName = getDayName(date)
    const daySlots: string[] = []
    for (const period of periods) {
      const key = `${dayName}${period}`
      if (teacherAvailableTimes.includes(key)) {
        daySlots.push(...periodTimeMap[period])
      }
    }
    if (commonSlots === null) {
      commonSlots = daySlots
    } else {
      commonSlots = commonSlots.filter(slot => daySlots.includes(slot))
    }
  }

  return commonSlots || []
})

async function loadBookedSlots() {
  const dates = selectedDates.value || []
  if (!dates.length || !teacher.value?.id) return

  loadingSlots.value = true
  try {
    const allBooked = new Set<string>()
    for (const date of dates) {
      const dateParam = typeof date === 'string' ? date : date.toISOString().split('T')[0]
      const res: any = await appointmentApi.getTeacherBookedSlots(teacher.value.id, dateParam)
      const booked = res.booked_slots || []
      booked.forEach((s: any) => allBooked.add(`${s.start_time}-${s.end_time}`))
    }
    bookedSlots.value = Array.from(allBooked)
  } catch (err) {
    console.error('加载已预约时段失败:', err)
    bookedSlots.value = []
  } finally {
    loadingSlots.value = false
  }
}

watch(selectedDates, () => {
  const dates = selectedDates.value || []
  selectedTimes.value = []
  bookedSlots.value = []
  if (dates.length) {
    loadBookedSlots()
  }
})

function isTeacherTimeSelected(day: string, period: string) {
  if (!teacher.value?.available_times) return false
  return teacher.value.available_times.includes(`${day}${period}`)
}

const minDate = computed(() => {
  const today = new Date()
  return today.toISOString().split('T')[0]
})

onMounted(async () => {
  const id = route.params.id
  try {
    teacher.value = await teacherApi.getDetail(id)
    const revRes = await teacherApi.getReviews(id)
    reviews.value = revRes.results || []
    // 检查收藏状态
    if (store.isLoggedIn) {
      try {
        const favRes = await favoriteApi.check(id)
        isFavorited.value = favRes.is_favorited || false
      } catch {}
      // 检查备选状态
      try {
        const shortRes = await shortlistApi.check(id)
        isShortlisted.value = shortRes.is_shortlisted || false
      } catch {}
    }
  } catch (err) { handleError(err, '加载教师信息失败') }
  finally { loading.value = false }
})

async function toggleFavorite() {
  if (!store.isLoggedIn) {
    router.push('/')
    return
  }
  const id = route.params.id as string
  try {
    if (isFavorited.value) {
      await favoriteApi.remove(id)
      isFavorited.value = false
    } else {
      await favoriteApi.add(id)
      isFavorited.value = true
    }
    window.dispatchEvent(new CustomEvent('favorite-change'))
  } catch (e: any) {
    alert(e?.response?.data?.message || '操作失败')
  }
}

async function toggleShortlist() {
  if (!store.isLoggedIn) {
    router.push('/')
    return
  }
  const id = route.params.id as string
  try {
    if (isShortlisted.value) {
      await shortlistApi.remove(id)
      isShortlisted.value = false
    } else {
      await shortlistApi.add(id)
      isShortlisted.value = true
    }
    window.dispatchEvent(new CustomEvent('shortlist-change'))
  } catch (e: any) {
    alert(e?.response?.data?.message || '操作失败')
  }
}

function openBookingModal() {
  if (!store.isLoggedIn) {
    router.push('/')
    return
  }
  const today = new Date()
  const y = today.getFullYear()
  const m = String(today.getMonth() + 1).padStart(2, '0')
  const d = String(today.getDate()).padStart(2, '0')
  selectedDates.value = [`${y}-${m}-${d}`]
  selectedTimes.value = []
  note.value = ''
  showBookingModal.value = true
}

function disabledDate(date: Date) {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return date < today
}

function handleSlotClick(slot: string) {
  if (bookedSlots.value.includes(slot)) return
  const index = selectedTimes.value.indexOf(slot)
  if (index > -1) {
    selectedTimes.value.splice(index, 1)
  } else {
    selectedTimes.value.push(slot)
  }
}

async function openChat() {
  if (!store.isLoggedIn) {
    router.push('/')
    return
  }
  
  const teacherUserId = teacher.value?.user_uuid
  if (!teacherUserId) {
    alert('无法获取教师信息')
    return
  }
  
  const teacherName = teacher.value?.display_name || teacher.value?.username || ''
  router.push(`/messages?teacher_id=${teacherUserId}&name=${encodeURIComponent(teacherName)}`)
}

function handleAuthError(error: any) {
  if (error.response?.status === 401) {
    store.logout()
    router.push('/')
  }
}

function closeBookingModal() {
  showBookingModal.value = false
}

async function makeAppointment() {
  if (!teacher.value?.id) {
    alert('教师信息未加载，请稍后重试')
    return
  }

  const dates = selectedDates.value || []
  const times = selectedTimes.value || []
  if (!dates.length || !times.length) {
    alert('请选择日期和时间')
    return
  }

  const slots: { date: string; start_time: string; end_time: string }[] = []
  for (const date of dates) {
    for (const timeSlot of times) {
      const [startTime, endTime] = timeSlot.split('-')
      slots.push({ date, start_time: startTime, end_time: endTime })
    }
  }

  booking.value = true
  try {
    const res: any = await appointmentApi.create({
      teacher_id: teacher.value.id,
      slots,
      is_trial: true,
      remark: note.value,
    })
    if (res && res.conflict) {
      alert(res.message || '时间冲突，请选择其他时间')
    } else {
      alert(`预约成功，共 ${slots.length} 个时段，等待教师确认`)
      showBookingModal.value = false
    }
  } catch (e: any) {
    const msg = e?.response?.data?.message || e?.response?.data?.detail || '预约失败'
    alert(typeof msg === 'string' ? msg : '预约失败')
  } finally {
    booking.value = false
  }
}
</script>

<style scoped>
.teacher-detail-page {
  min-height: 100vh;
  background: #F3F4F6;
}

/* Hero Section */
.hero-section {
  position: relative;
  padding: 40px 20px;
  color: #fff;
}
.hero-bg {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(135deg, #2563EB 0%, #3B82F6 50%, #60A5FA 100%);
}
.hero-content {
  position: relative;
}
.teacher-main {
  display: flex;
  gap: 24px;
  align-items: flex-start;
  background: #fff;
  border-radius: 20px;
  padding: 32px;
  box-shadow: 0 10px 40px rgba(0,0,0,0.15);
  position: relative;
  justify-content: flex-start;
}
.favorite-btn {
  position: absolute;
  top: 20px;
  right: 20px;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border: 1px solid #E5E7EB;
  border-radius: 20px;
  cursor: pointer;
  transition: all 0.2s;
  color: #6B7280;
  font-size: 14px;
  background: #fff;
}
.favorite-btn:hover {
  border-color: #FBBF24;
  color: #FBBF24;
}
.favorite-btn.star-active {
  background: #FEF3C7;
  border-color: #FBBF24;
  color: #D97706;
}
.teacher-avatar {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  background: linear-gradient(135deg, #E0F2FE, #DBEAFE);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.teacher-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 50%;
}
.avatar-placeholder {
  font-size: 48px;
  font-weight: 700;
  color: #2563EB;
}
.teacher-info {
  flex: 1;
}
.teacher-name {
  font-size: 28px;
  font-weight: 700;
  color: #1F2937;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.teacher-title {
  flex: 1;
  text-align: left;
  font-size: 16px;
  color: #2563EB;
  font-weight: 500;
  margin-bottom: 12px;
}
.teacher-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 12px;
}
.meta-item {
  font-size: 14px;
  color: #6B7280;
}
.teacher-rating {
  display: flex;
  align-items: center;
  gap: 8px;
}
.star {
  font-size: 20px;
}
.rating-value {
  font-size: 20px;
  font-weight: 700;
  color: #1F2937;
}
.review-count {
  font-size: 14px;
  color: #9CA3AF;
}
.price-info {
  font-size: 16px;
  font-weight: 600;
  color: #2563EB;
  margin-left: 12px;
  padding: 4px 10px;
  background: #EFF6FF;
  border-radius: 6px;
}
.btn-primary.shortlisted {
  background: #E5E7EB;
  color: #6B7280;
  border-color: #E5E7EB;
}
.btn-large {
  padding: 12px 32px;
  font-size: 15px;
}
.w-full {
  width: 100%;
}

/* Content Section */
.content-section {
  padding: 32px 20px;
}
.content-wrapper {
  display: flex;
  gap: 24px;
}
.main-content {
  flex: 1;
}
.section-card {
  background: #fff;
  border-radius: 16px;
  padding: 24px;
  margin-bottom: 20px;
}
.section-title {
  font-size: 18px;
  font-weight: 600;
  color: #1F2937;
  margin-bottom: 16px;
}
.intro-text {
  font-size: 15px;
  color: #4B5563;
  line-height: 1.8;
}
.subjects-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
.subject-tag {
  background: #EFF6FF;
  color: #2563EB;
  padding: 8px 16px;
  border-radius: 20px;
  font-size: 14px;
}
.exp-carousel {
  border-radius: 12px;
  overflow: hidden;
  background: #f9fafb;
}
.exp-carousel :deep(.el-carousel__arrow) {
  background: rgba(0, 0, 0, 0.4);
  color: #fff;
}
.exp-carousel :deep(.el-carousel__indicator) {
  padding: 6px 4px;
}
.exp-carousel :deep(.el-carousel__button) {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #d1d5db;
}
.exp-carousel :deep(.el-carousel__indicator.is-active .el-carousel__button) {
  background: #eb4743;
}
.exp-carousel-image {
   width: 100%;
   height: 100%;
   cursor: zoom-in;
   object-fit: contain;
 }
 .exp-carousel :deep(.el-carousel__container) {
   height: 320px;
 }
.time-table-wrapper {
  width: 100%;
  overflow-x: auto;
}
.time-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.time-table th, .time-table td {
  border: 1px solid #E5E7EB;
  padding: 8px 12px;
  text-align: center;
}
.time-table th {
  background: #F9FAFB;
  font-weight: 600;
  color: #374151;
}
.time-table th.time-header {
  background: #fff;
  color: #374151;
  font-weight: 600;
}
.time-table td.period-cell {
  background: #F9FAFB;
  font-weight: 500;
  color: #374151;
  text-align: left;
}
.time-table td.time-cell {
  height: 36px;
  cursor: default;
}
.time-table td.time-cell.selected {
  background: #10B981;
  color: #fff;
  font-weight: 600;
}
.empty-reviews {
  color: #9CA3AF;
  text-align: center;
  padding: 20px;
}
.reviews-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.review-item {
  padding-bottom: 20px;
  border-bottom: 1px solid #E5E7EB;
}
.review-item:last-child {
  border-bottom: none;
}
.review-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
}
.reviewer-info {
  display: flex;
  gap: 12px;
}
.reviewer-name {
  font-weight: 500;
  color: #1F2937;
}
.review-date {
  font-size: 13px;
  color: #9CA3AF;
}
.review-rating {
  display: flex;
  align-items: center;
  gap: 4px;
}
.review-content {
  color: #4B5563;
  line-height: 1.6;
}

/* Sidebar */
.sidebar {
  width: 280px;
  flex-shrink: 0;
}
.contact-card, .tips-card {
  background: #fff;
  border-radius: 16px;
  padding: 20px;
  margin-bottom: 16px;
}
.contact-card h3, .tips-card h3 {
  font-size: 15px;
  font-weight: 600;
  color: #1F2937;
  margin-bottom: 12px;
}
.contact-card p {
  font-size: 13px;
  color: #6B7280;
  margin-bottom: 16px;
}
.tips-card ul {
  list-style: none;
  padding: 0;
}
.tips-card li {
  font-size: 14px;
  color: #4B5563;
  padding: 6px 0;
}

/* Loading */
.loading-overlay { position: fixed; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; background: rgba(255,255,255,0.9); z-index: 1000; }
.loading-spinner { width: 40px; height: 40px; border: 4px solid #F0F0F0; border-top-color: #E62129; border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

/* Modal */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0,0,0,0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}
.modal-content {
  background: #fff;
  border-radius: 20px;
  width: 90%;
  max-width: 480px;
  max-height: 90vh;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: #D1D5DB transparent;
  padding-right: 4px;
}
.modal-content::-webkit-scrollbar {
  width: 6px;
}
.modal-content::-webkit-scrollbar-track {
  background: transparent;
}
.modal-content::-webkit-scrollbar-thumb {
  background: #D1D5DB;
  border-radius: 3px;
}
.modal-content::-webkit-scrollbar-thumb:hover {
  background: #9CA3AF;
}
.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px 10px;
  border-bottom: 1px solid #E5E7EB;
}
.modal-header h3 {
  font-size: 18px;
  font-weight: 600;
  color: #1F2937;
}
.close-btn {
  width: 32px;
  height: 32px;
  border: none;
  background: #F3F4F6;
  border-radius: 8px;
  font-size: 16px;
  cursor: pointer;
}
.modal-body {
  padding: 10px 24px 4px;
}
.form-group {
  margin-bottom: 14px;
}
.form-group:last-child {
  margin-bottom: 0;
}
.form-group label {
  display: block;
  font-size: 14px;
  font-weight: 500;
  color: #4B5563;
  margin-bottom: 6px;
}
.form-group label .label-tip {
  font-size: 12px;
  color: #9CA3AF;
  font-weight: 400;
  margin-left: 4px;
}
:deep(.booking-date-picker) {
  transform: none !important;
}
.form-group input {
  width: 100%;
  padding: 12px;
  border: 1px solid #E5E7EB;
  border-radius: 10px;
  font-size: 15px;
  outline: none;
}
.form-group input:focus {
  border-color: #2563EB;
}

:deep(.el-date-picker) {
  font-size: 14px;
}

:deep(.el-date-picker__input) {
  font-size: 14px;
}

:deep(.el-date-picker__input input) {
  font-size: 14px;
}

:deep(.el-picker__panel) {
  font-size: 14px;
}

:deep(.el-date-table th) {
  font-size: 14px;
}

:deep(.el-date-table td) {
  font-size: 14px;
}

:deep(.el-date-table td .el-date-cell) {
  font-size: 14px;
}
.form-group textarea {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #E5E7EB;
  border-radius: 10px;
  font-size: 14px;
  outline: none;
  resize: vertical;
  min-height: 60px;
}
.form-group textarea:focus {
  border-color: #2563EB;
}
.time-slots {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}
.time-slot {
  padding: 8px 12px;
  border: 1px solid #E5E7EB;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}
.time-slot:hover {
  border-color: #2563EB;
  color: #2563EB;
}
.time-slot.active {
  background: #2563EB;
  border-color: #2563EB;
  color: #fff;
}
.time-slot.disabled {
  background: #F9FAFB;
  border-color: #D1D5DB;
  color: #9CA3AF;
  cursor: not-allowed;
  opacity: 0.8;
  position: relative;
}
.time-slot.disabled::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 10%;
  right: 10%;
  height: 1px;
  background: #D1D5DB;
  transform: rotate(-15deg);
}
.time-slot.disabled:hover {
  border-color: #D1D5DB;
  color: #9CA3AF;
}
.time-slot.disabled .slot-status {
  font-size: 10px;
  display: block;
  margin-top: 2px;
}
.no-slots {
  grid-column: 1 / -1;
  color: #9CA3AF;
  padding: 16px;
  text-align: center;
  background: #F9FAFB;
  border-radius: 8px;
}
.loading-slots {
  color: #9CA3AF;
  padding: 16px;
  text-align: center;
}
.modal-footer {
  display: flex;
  gap: 12px;
  padding: 4px 24px 16px;
  border-top: 1px solid #E5E7EB;
}
.modal-footer .btn {
  flex: 1;
}

/* Teacher Actions */
.teacher-actions {
  display: flex;
  gap: 12px;
  align-self: flex-end;
}

/* Floating Chat Widget */
.chat-widget {
  position: fixed;
  right: 20px;
  bottom: 20px;
  width: 380px;
  height: 520px;
  background: #fff;
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  box-shadow: 0 20px 60px rgba(0,0,0,0.25);
  overflow: hidden;
  z-index: 2000;
  animation: slideUp 0.3s ease-out;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
.chat-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 20px;
  background: linear-gradient(135deg, #2563EB, #3B82F6);
  color: #fff;
}
.chat-avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: rgba(255,255,255,0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  font-weight: 600;
}
.chat-info {
  flex: 1;
}
.chat-name {
  font-size: 16px;
  font-weight: 600;
}
.chat-status {
  font-size: 12px;
  opacity: 0.8;
}
.chat-close {
  width: 32px;
  height: 32px;
  border: none;
  background: rgba(255,255,255,0.2);
  border-radius: 8px;
  color: #fff;
  font-size: 16px;
  cursor: pointer;
}
.chat-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  background: #F8FAFC;
}
.chat-welcome {
  display: flex;
  gap: 12px;
  padding: 16px;
  background: #fff;
  border-radius: 12px;
  margin-bottom: 16px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
.welcome-avatar {
  width: 50px;
  height: 50px;
  border-radius: 50%;
  background: linear-gradient(135deg, #2563EB, #3B82F6);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: 600;
  flex-shrink: 0;
}
.welcome-content {
  flex: 1;
}
.welcome-name {
  font-size: 16px;
  font-weight: 600;
  color: #1F2937;
  margin-bottom: 4px;
}
.welcome-text {
  font-size: 14px;
  color: #4B5563;
  margin-bottom: 10px;
}
.welcome-tips {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
.tip-item {
  font-size: 12px;
  color: #6B7280;
  padding: 4px 10px;
  background: #F3F4F6;
  border-radius: 4px;
}
.chat-message {
  display: flex;
  margin-bottom: 16px;
}
.chat-message.other {
  justify-content: flex-start;
}
.chat-message.self {
  justify-content: flex-end;
}
.msg-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 600;
  flex-shrink: 0;
  background: linear-gradient(135deg, #2563EB, #3B82F6);
  color: #fff;
}
.chat-message.self .msg-avatar {
  background: #E5E7EB;
  color: #6B7280;
}
.msg-content {
  max-width: 75%;
}
.chat-message.other .msg-content {
  margin-left: 10px;
}
.chat-message.self .msg-content {
  margin-right: 10px;
  text-align: right;
}
.msg-text {
  padding: 10px 14px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.5;
  word-break: break-word;
}
.chat-message.other .msg-text {
  background: #F5F5F5;
  color: #333;
  border-radius: 0 12px 12px 12px;
}
.chat-message.self .msg-text {
  background: #2563EB;
  color: #fff;
  border-radius: 12px 0 12px 12px;
}
.msg-time {
  font-size: 11px;
  color: #9CA3AF;
  margin-top: 4px;
}
.chat-footer {
  padding: 12px 16px;
  background: #fff;
  border-top: 1px solid #E5E7EB;
}
.chat-quick-replies {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}
.quick-reply {
  padding: 6px 14px;
  background: #F3F4F6;
  border-radius: 16px;
  font-size: 13px;
  color: #4B5563;
  cursor: pointer;
  transition: all 0.2s;
}
.quick-reply:hover {
  background: #EFF6FF;
  color: #2563EB;
}
.chat-input-area {
  display: flex;
  gap: 10px;
}
.chat-input {
  flex: 1;
  padding: 12px 16px;
  border: 1px solid #E5E7EB;
  border-radius: 24px;
  font-size: 14px;
  outline: none;
}
.chat-input:focus {
  border-color: #2563EB;
}
.chat-send {
  padding: 12px 24px;
  background: #2563EB;
  color: #fff;
  border: none;
  border-radius: 24px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}
.chat-send:hover {
  background: #1D4ED8;
}

@media (max-width: 992px) {
  .content-wrapper {
    flex-direction: column;
  }
  .sidebar {
    width: 100%;
  }
}

@media (max-width: 768px) {
  .teacher-main {
    flex-direction: column;
    align-items: center;
    text-align: center;
  }
  .teacher-rating {
    justify-content: center;
  }
  .teacher-meta {
    justify-content: center;
  }
  .teacher-price-box {
    width: 100%;
  }
}

/* Image Preview Modal */
.image-preview-overlay {
  position: fixed;
  inset: 0;
  z-index: 2000;
  background: rgba(0, 0, 0, 0.9);
  display: flex;
  align-items: center;
  justify-content: center;
}
.preview-content {
  position: relative;
  max-width: 90vw;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.preview-image {
  max-width: 90vw;
  max-height: 85vh;
  object-fit: contain;
  border-radius: 8px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
  transition: transform 0.15s ease-out;
  transform-origin: center center;
  user-select: none;
}
.preview-toolbar {
  position: relative;
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 14px;
  background: rgba(255, 255, 255, 0.15);
  border-radius: 24px;
  backdrop-filter: blur(4px);
  z-index: 10;
}
.toolbar-btn {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  border: none;
  background: rgba(255, 255, 255, 0.15);
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.2s;
}
.toolbar-btn:hover {
  background: rgba(255, 255, 255, 0.3);
}
.zoom-level {
  min-width: 48px;
  text-align: center;
  color: #fff;
  font-size: 13px;
  font-weight: 500;
}
.preview-counter {
  margin-top: 12px;
  color: rgba(255, 255, 255, 0.8);
  font-size: 14px;
}
.preview-close {
  position: absolute;
  top: 20px;
  right: 24px;
  width: 44px;
  height: 44px;
  border-radius: 50%;
  border: none;
  background: rgba(255, 255, 255, 0.15);
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.2s;
}
.preview-close:hover {
  background: rgba(255, 255, 255, 0.3);
}
.preview-nav {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 48px;
  height: 48px;
  border-radius: 50%;
  border: none;
  background: rgba(255, 255, 255, 0.15);
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.2s;
}
.preview-nav:hover {
  background: rgba(255, 255, 255, 0.3);
}
.preview-prev {
  left: 24px;
}
.preview-next {
  right: 24px;
}
@media (max-width: 768px) {
  .preview-prev { left: 12px; }
  .preview-next { right: 12px; }
  .preview-close { top: 12px; right: 12px; }
}
</style>
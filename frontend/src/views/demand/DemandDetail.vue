<template>
  <div class="demand-detail-page" v-if="demand">
    <!-- Hero Section (简洁标题栏) -->
    <div class="hero-section">
      <div class="hero-bg"></div>
      <div class="container hero-content">
        <h1 class="demand-title">{{ demand.title || `寻求${demand.subject}辅导` }}</h1>
        <div class="demand-tags">
          <span class="tag tag-subject">{{ demand.subject }}</span>
          <span class="tag tag-grade">{{ demand.grade_level }}</span>
          <span class="tag tag-type">{{ demand.work_type || '上门辅导' }}</span>
          <span class="tag tag-status" :class="demand.status">{{ statusMap[demand.status] || demand.status }}</span>
          <span v-if="demand.is_urgent" class="tag tag-urgent">🔥 紧急</span>
        </div>
      </div>
    </div>

    <!-- Content Section -->
    <div class="content-section">
      <div class="container">
        <div class="content-wrapper">
          <!-- Left Side -->
          <main class="main-content">
            <!-- 需求详情 -->
            <section class="section-card">
              <h2 class="section-title">需求详情</h2>
              <div class="demand-desc-full">
                {{ demand.description || '暂无详细描述，欢迎联系沟通' }}
              </div>
              <div class="detail-list">
                <div class="detail-item">
                  <span class="detail-label">科目</span>
                  <span class="detail-value">{{ demand.subject }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">年级</span>
                  <span class="detail-value">{{ demand.grade_level }}</span>
                </div>
                <div class="detail-item" v-if="demand.work_type">
                  <span class="detail-label">性质</span>
                  <span class="detail-value">{{ demand.work_type }}</span>
                </div>
                <div class="detail-item" v-if="demand.budget">
                  <span class="detail-label">预算</span>
                  <span class="detail-value">¥{{ demand.budget }}/时</span>
                </div>
                <div class="detail-item" v-if="demand.gender && demand.gender !== '不限'">
                  <span class="detail-label">性别要求</span>
                  <span class="detail-value">{{ demand.gender }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">浏览</span>
                  <span class="detail-value">{{ demand.view_count || 0 }}次</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">发布时间</span>
                  <span class="detail-value">{{ formatDate(demand.created_at) }}</span>
                </div>
                <div class="detail-item time-table-item" v-if="demand.preferred_time && demand.preferred_time.length">
                  <span class="detail-label">偏好时间</span>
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
                          <td v-for="day in days" :key="day" :class="['time-cell', isTimeSelected(day, period) ? 'selected' : '']">
                            <span v-if="isTimeSelected(day, period)">✓</span>
                          </td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </section>

            <!-- Recommended Teachers -->
            <section class="section-card">
              <h2 class="section-title">推荐教师</h2>
              <div v-if="recommendations.length" class="teacher-grid">
                <div v-for="r in recommendations" :key="r.id" class="teacher-card" @click="$router.push(`/teachers/${r.id}`)">
                  <div class="teacher-avatar">
                    <img v-if="r.avatar" :src="r.avatar" />
                    <span v-else class="avatar-placeholder">{{ (r.teacher_display_name || r.teacher_name)?.[0] }}</span>
                  </div>
                  <div class="teacher-info">
                    <div class="teacher-name">{{ r.teacher_display_name || r.teacher_name }}</div>
                    <div class="teacher-subject">{{ (r.subjects || []).slice(0, 2).join('、') }}</div>
                    <div class="teacher-meta">
                      <span>¥{{ r.price_min || 0 }}~{{ r.price_max || 0 }}/时</span>
                      <span>⭐ {{ r.avg_rating || 4.5 }}</span>
                    </div>
                    <div class="match-score">匹配度: {{ (r.score * 100).toFixed(0) }}%</div>
                  </div>
                </div>
              </div>
              <div v-else class="empty-state">
                暂无推荐教师，试试调整筛选条件
              </div>
            </section>

            <!-- Teacher Responses -->
            <section class="section-card">
              <h2 class="section-title">教师响应 ({{ responses.length }})</h2>
              <div class="responses-list">
                <div v-for="r in responses" :key="r.id" class="response-item">
                  <div class="response-header">
                    <div class="responder-info">
                      <span class="responder-name">{{ r.teacher_display_name || r.teacher_name }}</span>
                      <span class="response-date">{{ formatDate(r.created_at) }}</span>
                    </div>
                  </div>
                  <p class="response-content">{{ r.message || '愿意为您提供辅导服务' }}</p>
                </div>
                <div v-if="!responses.length" class="empty-state">
                  暂无教师响应，成为第一位响应的教师吧！
                </div>
              </div>
            </section>
          </main>

          <!-- Right Sidebar -->
          <aside class="sidebar">
            <div class="contact-card">
              <h3>响应此需求</h3>
              <p v-if="!isLoggedIn">登录后即可响应需求</p>
              <p v-else-if="role !== 'teacher'">仅教师角色可响应需求</p>
              <template v-if="isLoggedIn && role === 'teacher'">
                <p>如果您有合适的教师资源，可以响应此需求</p>
                <button class="btn btn-primary w-full" @click="openResponseModal">
                  响应需求
                </button>
                <button class="btn btn-outline w-full" style="margin-top: 10px;" @click="contactStudent">
                  立即沟通
                </button>
              </template>
              <button v-else-if="!isLoggedIn" class="btn btn-primary w-full" @click="goLogin">
                登录/注册
              </button>
            </div>
            <div class="tips-card">
              <h3>平台保障</h3>
              <ul>
                <li>✅ 实名认证用户</li>
                <li>✅ 双方互评机制</li>
                <li>✅ 第三方支付保障</li>
                <li>✅ 客服全程支持</li>
              </ul>
            </div>
          </aside>
        </div>
      </div>
    </div>

    <!-- Response Modal -->
    <div v-if="showResponseModal" class="modal-overlay" @click="closeResponseModal">
      <div class="modal-content" @click.stop>
        <div class="modal-header">
          <h3>响应需求</h3>
          <button class="close-btn" @click="closeResponseModal">✕</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label>留言给需求方</label>
            <textarea v-model="responseMessage" placeholder="请输入您的留言或报价..."></textarea>
          </div>
          <div class="form-group">
            <label class="checkbox-label">
              <input type="checkbox" v-model="responseIsPublic" />
              <span>公开响应（勾选后将在需求页面的"教师响应"中展示，否则仅需求发布者可见）</span>
            </label>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="closeResponseModal">取消</button>
          <button class="btn btn-primary" @click="submitResponse" :disabled="submitting">
            {{ submitting ? '提交中...' : '确认响应' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { demandApi } from '@/api/demand'
import request from '@/api/request'
import { useUserStore } from '@/stores/user'
import { useLoginModal } from '@/composables/useLoginModal'

const route = useRoute()
const router = useRouter()
const store = useUserStore()
const { openLoginModal } = useLoginModal()

const isLoggedIn = computed(() => store.isLoggedIn)
const role = computed(() => store.user?.role || '')

const demand = ref<any>(null)
const recommendations = ref<any[]>([])
const responses = ref<any[]>([])
const statusMap: any = {
  '暂存': '暂存', '审核中': '审核中', '拒绝': '已拒绝',
  '寻找中': '寻找中', '上课中': '上课中', '结束': '已结束'
}

const days = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const periods = ['上午', '下午', '晚上']

function isTimeSelected(day: string, period: string) {
  if (!demand.value?.preferred_time) return false
  return demand.value.preferred_time.includes(`${day}${period}`)
}

const showResponseModal = ref(false)
const responseMessage = ref('')
const responseIsPublic = ref(true)
const submitting = ref(false)

function formatDate(dateStr: string) {
  if (!dateStr) return ''
  return dateStr.substring(0, 19).replace('T', ' ')
}

onMounted(async () => {
  const id = route.params.id as string
  try {
    demand.value = await demandApi.getDetail(id)
    const rec = await demandApi.getRecommendations(id)
    recommendations.value = rec.results || []
    responses.value = demand.value.responses || []
  } catch (e) {
    console.error('Failed to load demand details:', e)
  }
})

function goLogin() {
  openLoginModal(route.fullPath)
}

function contactStudent() {
  if (!demand.value?.user_uuid) {
    alert('无法获取学生信息')
    return
  }
  const studentName = demand.value?.username || ''
  router.push(`/messages?teacher_id=${demand.value.user_uuid}&name=${encodeURIComponent(studentName)}`)
}

function openResponseModal() {
  showResponseModal.value = true
}

function closeResponseModal() {
  showResponseModal.value = false
  responseMessage.value = ''
  responseIsPublic.value = true
}

async function submitResponse() {
  if (!demand.value) return
  submitting.value = true
  try {
    await request.post(`/demands/${demand.value.id}/respond/`, {
      message: responseMessage.value,
      is_public: responseIsPublic.value
    })
    alert('响应成功！')
    closeResponseModal()
    const resp = await demandApi.getDetail(demand.value.id)
    responses.value = resp.responses || []
  } catch (e: any) {
    alert(e?.response?.data?.message || '响应失败')
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.demand-detail-page {
  min-height: 100vh;
  background: #F3F4F6;
}

/* Hero Section */
.hero-section {
  position: relative;
  padding: 32px 20px;
  color: #fff;
}
.hero-bg {
  position: absolute;
  top: 0; left: 0; right: 0; bottom: 0;
  background: linear-gradient(135deg, #059669 0%, #10B981 50%, #34D399 100%);
}
.hero-content {
  position: relative;
}
.demand-title {
  font-size: 24px;
  font-weight: 700;
  color: #fff;
  margin-bottom: 12px;
}
.demand-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.tag {
  padding: 6px 14px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 500;
  background: rgba(255,255,255,0.2);
  color: #fff;
}
.tag-urgent {
  background: #DC2626;
  color: #fff;
}

/* Content Section */
.content-section {
  padding: 24px 20px;
}
.container {
  max-width: 1200px;
  margin: 0 auto;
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
  padding-bottom: 12px;
  border-bottom: 2px solid #F3F4F6;
}
.demand-desc-full {
  font-size: 15px;
  color: #4B5563;
  line-height: 1.8;
  margin-bottom: 20px;
  padding: 16px;
  background: #F9FAFB;
  border-radius: 10px;
  white-space: pre-wrap;
}
.detail-list {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}
.detail-item {
  display: flex;
  padding: 12px 16px;
  background: #F9FAFB;
  border-radius: 10px;
}
.detail-label {
  font-weight: 500;
  color: #6B7280;
  margin-right: 12px;
  min-width: 60px;
}
.detail-value {
  color: #1F2937;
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
}
.time-table td.period-cell {
  background: #F9FAFB;
  font-weight: 500;
  text-align: left;
}
.time-table td.time-cell {
  height: 36px;
}
.time-table td.time-cell.selected {
  background: #10B981;
  color: #fff;
  font-weight: 600;
}
.time-table-item {
  grid-column: 1 / -1;
  flex-direction: column;
  gap: 8px;
}
.time-table-item .detail-label {
  min-width: auto;
  margin-bottom: 4px;
}

/* Teacher Grid */
.teacher-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}
.teacher-card {
  display: flex;
  gap: 12px;
  padding: 16px;
  background: #F9FAFB;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s;
}
.teacher-card:hover {
  background: #EFF6FF;
  transform: translateY(-2px);
}
.teacher-avatar {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: linear-gradient(135deg, #E0F2FE, #DBEAFE);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  overflow: hidden;
}
.teacher-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.avatar-placeholder {
  font-size: 24px;
  font-weight: 700;
  color: #2563EB;
}
.teacher-info {
  flex: 1;
  min-width: 0;
}
.teacher-name {
  font-size: 15px;
  font-weight: 600;
  color: #1F2937;
  margin-bottom: 4px;
}
.teacher-subject {
  font-size: 13px;
  color: #6B7280;
  margin-bottom: 6px;
}
.teacher-meta {
  display: flex;
  gap: 12px;
  font-size: 13px;
  color: #4B5563;
  margin-bottom: 4px;
}
.match-score {
  font-size: 13px;
  color: #059669;
  font-weight: 500;
}

/* Responses */
.responses-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.response-item {
  padding: 16px;
  background: #F9FAFB;
  border-radius: 12px;
}
.response-header {
  margin-bottom: 10px;
}
.responder-info {
  display: flex;
  gap: 12px;
}
.responder-name {
  font-weight: 500;
  color: #1F2937;
}
.response-date {
  font-size: 13px;
  color: #9CA3AF;
}
.response-content {
  color: #4B5563;
  line-height: 1.6;
}
.empty-state {
  text-align: center;
  padding: 32px;
  color: #9CA3AF;
  font-size: 14px;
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
  margin: 0;
}
.tips-card li {
  font-size: 14px;
  color: #4B5563;
  padding: 6px 0;
}

/* Buttons */
.btn {
  display: inline-block;
  padding: 12px 24px;
  border-radius: 10px;
  font-size: 15px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  border: none;
}
.btn-primary {
  background: linear-gradient(135deg, #059669, #10B981);
  color: #fff;
}
.btn-primary:hover {
  opacity: 0.9;
  transform: translateY(-1px);
}
.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.btn-secondary {
  background: #F3F4F6;
  color: #4B5563;
}
.btn-secondary:hover {
  background: #E5E7EB;
}
.btn-outline {
  background: transparent;
  color: #059669;
  border: 2px solid #059669;
}
.btn-outline:hover {
  background: #059669;
  color: #fff;
}
.w-full {
  width: 100%;
}

/* Modal */
.modal-overlay {
  position: fixed;
  top: 0; left: 0; right: 0; bottom: 0;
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
}
.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px;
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
  padding: 24px;
}
.form-group {
  margin-bottom: 20px;
}
.form-group label {
  display: block;
  font-size: 14px;
  font-weight: 500;
  color: #4B5563;
  margin-bottom: 8px;
}
.form-group textarea {
  width: 100%;
  padding: 12px;
  border: 1px solid #E5E7EB;
  border-radius: 10px;
  font-size: 15px;
  outline: none;
  resize: vertical;
  min-height: 100px;
}
.form-group textarea:focus {
  border-color: #059669;
}
.checkbox-label {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  cursor: pointer;
  font-size: 14px;
  color: #4B5563;
  font-weight: 400;
}
.checkbox-label input {
  margin-top: 3px;
  width: 16px;
  height: 16px;
  accent-color: #10B981;
}
.modal-footer {
  display: flex;
  gap: 12px;
  padding: 24px;
  border-top: 1px solid #E5E7EB;
}
.modal-footer .btn {
  flex: 1;
}

/* Responsive */
@media (max-width: 992px) {
  .content-wrapper {
    flex-direction: column;
  }
  .sidebar {
    width: 100%;
  }
  .detail-list {
    grid-template-columns: 1fr;
  }
  .teacher-grid {
    grid-template-columns: 1fr;
  }
}
</style>

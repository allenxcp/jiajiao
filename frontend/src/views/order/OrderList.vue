<template>
  <div class="order-page">
    <header class="page-header">
      <div class="container">
        <div class="header-info">
          <h1>我的订单</h1>
          <p>管理您的课程订单</p>
        </div>
      </div>
    </header>

    <div class="container">
      <div class="tabs">
        <button 
          v-for="tab in tabs" 
          :key="tab.key"
          :class="['tab-btn', activeTab === tab.key ? 'active' : '']"
          @click="activeTab = tab.key"
        >
          {{ tab.label }}
          <span v-if="getCount(tab.key) > 0" class="tab-badge">{{ getCount(tab.key) }}</span>
        </button>
      </div>

      <div class="order-list">
        <div v-if="filteredOrders.length === 0" class="empty-state">
          <span class="empty-icon">📋</span>
          <p>暂无{{ tabs.find(t => t.key === activeTab)?.label }}订单</p>
        </div>
        
        <div v-for="order in filteredOrders" :key="order.id" class="order-card">
          <div class="order-header">
            <div class="order-id">订单号: {{ order.order_id }}</div>
            <span :class="['order-status', order.status]">{{ statusMap[order.status] }}</span>
          </div>
          
          <div class="order-content">
            <div class="order-info">
              <div class="course-info">
                <div class="teacher-avatar">
                  <span>{{ (order.teacher_display_name || order.teacher_name)?.[0] || '教' }}</span>
                </div>
                <div class="course-detail">
                  <h3>{{ order.course_name || order.subject || '课程' }}</h3>
                  <p>{{ formatTime(order.appointment_time) }}</p>
                </div>
              </div>
            </div>
            
            <div class="order-price">
              <div class="price-label">订单金额</div>
              <div class="price-value">¥{{ order.amount }}</div>
            </div>
          </div>
          
          <div class="order-footer">
            <div class="order-time">下单时间: {{ formatTime(order.created_at) }}</div>
            <div class="order-actions">
              <button 
                v-if="order.status === 'pending'" 
                class="action-btn pay"
                @click="payOrder(order.id)"
              >
                立即支付
              </button>
              <button 
                v-if="order.status === 'payed'" 
                class="action-btn detail"
                @click="viewOrder(order.id)"
              >
                查看详情
              </button>
              <button 
                v-if="order.status === 'completed'" 
                class="action-btn review"
                @click="goReview(order.teacher_id)"
              >
                评价教师
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { orderApi } from '@/api/order'

const activeTab = ref('all')

const tabs = [
  { key: 'all', label: '全部' },
  { key: 'pending', label: '待支付' },
  { key: 'payed', label: '已支付' },
  { key: 'completed', label: '已完成' },
  { key: 'refunded', label: '已退款' },
]

const statusMap: any = { 
  pending: '待支付', 
  payed: '已支付', 
  completed: '已完成', 
  refunded: '已退款' 
}

const orders = ref<any[]>([])

const filteredOrders = computed(() => {
  if (activeTab.value === 'all') return orders.value
  return orders.value.filter(o => o.status === activeTab.value)
})

function getCount(key: string) {
  if (key === 'all') return orders.value.length
  return orders.value.filter(o => o.status === key).length
}

function formatTime(time: string) {
  if (!time) return ''
  return time.substring(0, 19).replace('T', ' ')
}

async function loadOrders() {
  try {
    const res = await orderApi.getList()
    orders.value = res.results || res || []
  } catch (e) {
    console.error('加载订单失败', e)
  }
}

async function payOrder(id: string) {
  try {
    await orderApi.pay(id)
    alert('支付成功')
    loadOrders()
  } catch (e: any) {
    alert(e?.response?.data?.message || '支付失败')
  }
}

function viewOrder(id: string) {
  alert(`查看订单详情: ${id}`)
}

function goReview(teacherId: number) {
  window.location.href = `/teachers/${teacherId}`
}

onMounted(() => {
  loadOrders()
})
</script>

<style scoped>
.order-page {
  min-height: 100vh;
  background: #F3F4F6;
}

.page-header {
  background: linear-gradient(135deg, #2563EB 0%, #3B82F6 100%);
  padding: 40px 0;
}
.page-header .header-info h1 {
  color: #fff;
  font-size: 28px;
  margin: 0;
}
.page-header .header-info p {
  color: rgba(255,255,255,0.8);
  font-size: 14px;
  margin: 8px 0 0;
}

.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}

.tabs {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}
.tab-btn {
  padding: 10px 24px;
  background: #fff;
  border: none;
  border-radius: 20px;
  font-size: 14px;
  color: #6B7280;
  cursor: pointer;
  position: relative;
  transition: all 0.2s;
}
.tab-btn:hover {
  background: #F3F4F6;
}
.tab-btn.active {
  background: #2563EB;
  color: #fff;
}
.tab-badge {
  position: absolute;
  top: -6px;
  right: -6px;
  background: #EF4444;
  color: #fff;
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 10px;
}

.order-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.order-card {
  background: #fff;
  border-radius: 16px;
  padding: 20px;
  box-shadow: 0 2px 10px rgba(0,0,0,0.05);
}

.order-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #F3F4F6;
}

.order-id {
  font-size: 13px;
  color: #9CA3AF;
}

.order-status {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}
.order-status.pending {
  background: #FEF3C7;
  color: #D97706;
}
.order-status.payed {
  background: #D1FAE5;
  color: #059669;
}
.order-status.completed {
  background: #DBEAFE;
  color: #2563EB;
}
.order-status.refunded {
  background: #F3F4F6;
  color: #6B7280;
}

.order-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.course-info {
  display: flex;
  gap: 12px;
}

.teacher-avatar {
  width: 48px;
  height: 48px;
  background: linear-gradient(135deg, #2563EB, #3B82F6);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 18px;
  font-weight: 600;
}

.course-detail h3 {
  margin: 0;
  font-size: 16px;
  color: #1F2937;
}
.course-detail p {
  margin: 4px 0 0;
  font-size: 13px;
  color: #6B7280;
}

.order-price {
  text-align: right;
}
.price-label {
  font-size: 12px;
  color: #9CA3AF;
}
.price-value {
  font-size: 20px;
  font-weight: 700;
  color: #EF4444;
}

.order-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 12px;
  border-top: 1px solid #F3F4F6;
}

.order-time {
  font-size: 12px;
  color: #9CA3AF;
}

.order-actions {
  display: flex;
  gap: 12px;
}

.action-btn {
  padding: 8px 20px;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}
.action-btn.pay {
  background: #EF4444;
  color: #fff;
}
.action-btn.pay:hover {
  background: #DC2626;
}
.action-btn.detail {
  background: #F3F4F6;
  color: #6B7280;
}
.action-btn.detail:hover {
  background: #E5E7EB;
}
.action-btn.review {
  background: #2563EB;
  color: #fff;
}
.action-btn.review:hover {
  background: #1D4ED8;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  background: #fff;
  border-radius: 16px;
}
.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}
.empty-state p {
  color: #6B7280;
  font-size: 14px;
}
</style>
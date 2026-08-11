import { createRouter, createWebHistory } from 'vue-router'
import { logAccess, logAction } from '@/api/accessLog'

const routes = [
  { path: '/login', component: () => import('@/views/auth/Login.vue'), meta: { title: '登录' } },
  { path: '/', component: () => import('@/views/dashboard/Dashboard.vue'), meta: { title: '仪表盘' } },
  { path: '/users', component: () => import('@/views/user/UserList.vue'), meta: { title: '用户管理' } },
  { path: '/users/:id', component: () => import('@/views/user/UserDetail.vue'), meta: { title: '用户详情' } },
  { path: '/teachers', component: () => import('@/views/teacher/TeacherAudit.vue'), meta: { title: '教师审核' } },
  { path: '/teachers/:id', component: () => import('@/views/teacher/TeacherDetail.vue'), meta: { title: '教师详情' } },
  { path: '/orders', component: () => import('@/views/order/OrderList.vue'), meta: { title: '订单管理' } },
  { path: '/demands', component: () => import('@/views/demand/DemandList.vue'), meta: { title: '需求管理' } },
  { path: '/appointments', component: () => import('@/views/appointment/AppointmentList.vue'), meta: { title: '预约管理' } },
  { path: '/reviews', component: () => import('@/views/review/ReviewList.vue'), meta: { title: '评价管理' } },
  { path: '/settlements', component: () => import('@/views/settlement/SettlementList.vue'), meta: { title: '结算提现' } },
  { path: '/announcements', component: () => import('@/views/announcement/AnnouncementList.vue'), meta: { title: '公告管理' } },
  { path: '/logs', component: () => import('@/views/log/LogList.vue'), meta: { title: '操作日志' } },
  { path: '/config', component: () => import('@/views/system/Config.vue'), meta: { title: '系统配置' } },
  { path: '/sms-stats', component: () => import('@/views/system/SmsStats.vue'), meta: { title: '短信统计' } },
  { path: '/backup', component: () => import('@/views/system/Backup.vue'), meta: { title: '备份升级' } },
  { path: '/feedback', component: () => import('@/views/feedback/FeedbackList.vue'), meta: { title: '意见反馈' } },

  // IM 管理路由
  { path: '/im/dashboard', component: () => import('@/views/im/Dashboard.vue'), meta: { title: 'IM仪表盘' } },
  { path: '/im/rooms', component: () => import('@/views/im/RoomList.vue'), meta: { title: 'IM会话管理' } },
  { path: '/im/messages', component: () => import('@/views/im/MessageList.vue'), meta: { title: 'IM消息管理' } },
  { path: '/im/reports', component: () => import('@/views/im/ReportList.vue'), meta: { title: 'IM举报处理' } },
  { path: '/im/knowledge', component: () => import('@/views/im/KnowledgeBase.vue'), meta: { title: 'IM知识库' } },
  { path: '/im/files', component: () => import('@/views/im/FileList.vue'), meta: { title: 'IM文件管理' } },
  { path: '/im/config', component: () => import('@/views/im/Config.vue'), meta: { title: 'IM系统配置' } },
  { path: '/im/sensitive-words', component: () => import('@/views/im/SensitiveWords.vue'), meta: { title: 'IM敏感词管理' } },
]

const router = createRouter({ history: createWebHistory('/admin/'), routes })

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('admin_token')
  if (to.path !== '/login' && !token) return next('/login')
  if (to.meta.requiresAdmin && token) {
    const adminUser = JSON.parse(localStorage.getItem('admin_user') || '{}')
    if (adminUser.role !== 'admin') {
      return next('/login')
    }
  }
  next()
})

router.afterEach((to) => {
  logAccess(to.fullPath)
  // 记录管理员操作日志（排除登录页）
  if (to.path !== '/login') {
    logAction('page_view', '', to.fullPath, { title: to.meta.title })
  }
})

export default router

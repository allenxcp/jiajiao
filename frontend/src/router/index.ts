import { createRouter, createWebHistory } from 'vue-router'
import { useLoginModal } from '@/composables/useLoginModal'
import { logAccess } from '@/api/accessLog'

const routes = [
  { path: '/', component: () => import('@/views/home/Home.vue'), meta: { title: '首页' } },
  { path: '/register', component: () => import('@/views/register/Register.vue'), meta: { title: '注册' } },
  { path: '/login', redirect: '/' },
  { path: '/teachers', component: () => import('@/views/teacher/TeacherList.vue'), meta: { title: '教师列表' } },
  { path: '/teachers/:id', component: () => import('@/views/teacher/TeacherDetail.vue'), meta: { title: '教师详情', requiresAuth: true } },
  { path: '/teachers/favorites', component: () => import('@/views/teacher/TeacherFavorites.vue'), meta: { title: '收藏教师', requiresAuth: true } },
  { path: '/courses/:id', component: () => import('@/views/course/CourseDetail.vue'), meta: { title: '课程详情' } },
  { path: '/demands', component: () => import('@/views/demand/DemandList.vue'), meta: { title: '需求广场' } },
  { path: '/demands/create', component: () => import('@/views/demand/DemandCreate.vue'), meta: { title: '发布需求' } },
  { path: '/demands/:id', component: () => import('@/views/demand/DemandDetail.vue'), meta: { title: '需求详情', requiresAuth: true } },

  { path: '/orders', component: () => import('@/views/order/OrderList.vue'), meta: { title: '我的订单' } },
  { path: '/orders/:id', component: () => import('@/views/order/OrderDetail.vue'), meta: { title: '订单详情', requiresAuth: true } },
  { path: '/review/create', component: () => import('@/views/review/ReviewForm.vue'), meta: { title: '评价教师', requiresAuth: true } },
  { path: '/notifications', component: () => import('@/views/notification/NotificationCenter.vue'), meta: { title: '消息中心', requiresAuth: true } },
  { path: '/calendar', component: () => import('@/views/calendar/CalendarView.vue'), meta: { title: '课表日历', requiresAuth: true } },
  { path: '/children', component: () => import('@/views/child/ChildList.vue'), meta: { title: '孩子管理', requiresAuth: true } },
  { path: '/profile', component: () => import('@/views/profile/Profile.vue'), meta: { title: '个人中心' } },
  { path: '/profile/student', component: () => import('@/views/profile/StudentProfile.vue'), meta: { title: '个人中心' } },
  { path: '/profile/teacher', component: () => import('@/views/profile/TeacherProfile.vue'), meta: { title: '个人中心' } },
  { path: '/teacher/dashboard', component: () => import('@/views/teacher/TeacherDashboard.vue'), meta: { title: '教师中心' } },
  { path: '/messages', component: () => import('@/views/message/Messages.vue'), meta: { title: '消息中心', requiresAuth: true } },
  { path: '/guide', component: () => import('@/views/static/Guide.vue'), meta: { title: '使用指南' } },
  { path: '/faq', component: () => import('@/views/static/PageContent.vue'), meta: { title: '常见问题' } },
  { path: '/contact', component: () => import('@/views/static/PageContent.vue'), meta: { title: '联系客服' } },
  { path: '/feedback', component: () => import('@/views/static/Feedback.vue'), meta: { title: '意见反馈', requiresAuth: true } },
  { path: '/about', component: () => import('@/views/static/PageContent.vue'), meta: { title: '平台介绍' } },
  { path: '/teacher-join', component: () => import('@/views/static/PageContent.vue'), meta: { title: '教师入驻' } },
  { path: '/partner', component: () => import('@/views/static/PageContent.vue'), meta: { title: '合作伙伴' } },
  { path: '/careers', component: () => import('@/views/static/PageContent.vue'), meta: { title: '加入我们' } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach((to, _from) => {
  const token = localStorage.getItem('token')
  if (to.meta.requiresAuth && !token) {
    const { openLoginModal } = useLoginModal()
    openLoginModal(to.fullPath)
    return false
  }
})

router.afterEach((to) => {
  logAccess(to.fullPath)
})

export default router

import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import router from './router'
import App from './App.vue'
import 'vant/lib/index.css'
import './styles/global.css'
import './styles/shared.css'
import { initActionTracking } from './api/actionLog'

const app = createApp(App)

// 注册 Element Plus 图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

// 全局错误处理
app.config.errorHandler = (err, vm, info) => {
  console.error('[Vue Error]', err, info)
  alert('Vue渲染错误: ' + (err as Error).message + '\nInfo: ' + info)
}

// 捕获未处理的Promise错误
window.addEventListener('unhandledrejection', (event) => {
  console.error('[Unhandled Promise]', event.reason)
})

// 捕获全局JS错误
window.addEventListener('error', (event) => {
  console.error('[Global Error]', event.error)
})

app.use(createPinia())
app.use(router)
app.use(ElementPlus, { locale: zhCn })
app.mount('#app')

// 初始化用户行为追踪
initActionTracking()

console.log('[App] Vue应用已挂载')

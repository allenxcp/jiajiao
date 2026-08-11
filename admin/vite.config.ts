import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  base: '/admin/',
  resolve: { alias: { '@': resolve(__dirname, 'src') } },
  server: {
    port: 5174,
    proxy: {
      // IM 系统（已合并到主系统，统一走 8000）
      '/api/im': { target: 'http://127.0.0.1:8000', changeOrigin: true },
      // IM 媒体文件
      '/media': { target: 'http://127.0.0.1:8000', changeOrigin: true },
      // 主业务系统
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
})

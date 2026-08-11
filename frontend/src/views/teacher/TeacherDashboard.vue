<template>
  <div class="page">
    <van-nav-bar title="教师中心" left-arrow @click-left="$router.back()" />
    <div v-if="loading" class="loading-overlay">
      <div class="loading-spinner"></div>
      <p>加载中...</p>
    </div>
    <div v-else class="stats">
      <div class="stat"><div class="num">¥{{ income.total_income }}</div><div class="label">总收入</div></div>
      <div class="stat"><div class="num">¥{{ income.pending_withdraw }}</div><div class="label">待提现</div></div>
      <div class="stat"><div class="num">{{ income.completed_orders }}</div><div class="label">完成订单</div></div>
    </div>
    <van-cell-group inset style="margin-top:16px;">
      <van-cell title="课表日历" is-link to="/calendar" />
      <van-cell title="需求广场" is-link to="/demands" />
      <van-cell title="消息中心" is-link to="/notifications" />
      <van-cell title="我的资料" is-link to="/profile/teacher" />
    </van-cell-group>
    <div style="padding:16px;">
      <van-button round block type="primary" @click="withdraw">申请提现</van-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { showToast } from 'vant'
import request from '@/api/request'
import { handleError } from '@/utils/error'

const loading = ref(true)
const income = ref({ total_income: 0, pending_withdraw: 0, completed_orders: 0 })

onMounted(async () => {
  try {
    income.value = await request.get('/teacher/income/')
  } catch (err) { handleError(err, '加载数据失败') }
  finally { loading.value = false }
})

async function withdraw() {
  try { await request.post('/teacher/withdraw/'); showToast('提现申请已提交') } catch (e: any) { showToast(e?.response?.data?.message || '操作失败') }
}
</script>

<style scoped>
.page { min-height: 100vh; background: #F5F6FA; }
.loading-overlay { position: fixed; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; background: rgba(255,255,255,0.8); z-index: 100; }
.loading-spinner { width: 32px; height: 32px; border: 3px solid #F0F0F0; border-top-color: #E62129; border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.stats { display: flex; background: linear-gradient(135deg, #FF6B35, #FF8C5A); padding: 24px 16px; color: #fff; justify-content: space-around; }
.stat { text-align: center; }
.num { font-size: 22px; font-weight: 700; }
.label { font-size: 12px; opacity: 0.8; margin-top: 4px; }
</style>

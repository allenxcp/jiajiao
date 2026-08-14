<template>
  <div class="skeleton-wrap">
    <div class="skeleton-tip">
      <span class="spinner"></span>
      <span>正在加载，请稍候…</span>
    </div>
    <div class="goods-grid skeleton-grid">
      <div v-for="i in count" :key="i" class="goods-card skeleton-card">
        <div class="goods-img skeleton-img"></div>
        <div class="goods-info">
          <div class="skeleton-line price-line"></div>
          <div class="skeleton-line title-line"></div>
          <div class="skeleton-line tags-line"></div>
          <div class="skeleton-line meta-line"></div>
          <div class="skeleton-line store-line"></div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{ count?: number }>()
</script>

<style scoped>
.skeleton-wrap { width: 100%; }
.skeleton-tip {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 24px 0 12px;
  color: #999;
  font-size: 14px;
}
.spinner {
  width: 18px;
  height: 18px;
  border: 2px solid #E5E7EB;
  border-top-color: #E2231A;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

.skeleton-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  pointer-events: none;
}
.skeleton-card {
  background: #fff;
  border: 1px solid #E8E8E8;
}
.skeleton-card .goods-info {
  padding: 12px;
}
.skeleton-img {
  width: 100%;
  height: 180px;
  background: linear-gradient(90deg, #F0F0F0 25%, #F8F8F8 50%, #F0F0F0 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
}
.skeleton-line {
  height: 12px;
  border-radius: 4px;
  background: linear-gradient(90deg, #F0F0F0 25%, #F8F8F8 50%, #F0F0F0 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
  margin-bottom: 10px;
}
.price-line { width: 45%; height: 20px; }
.title-line { width: 80%; }
.tags-line { width: 60%; }
.meta-line { width: 55%; }
.store-line { width: 70%; margin-bottom: 0; }

@keyframes shimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}

@media (max-width: 1024px) { .skeleton-grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 768px) { .skeleton-grid { grid-template-columns: repeat(2, 1fr); } .skeleton-img { height: 140px; } }
</style>

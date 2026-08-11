<template>
  <div class="home-page">
    <!-- Hero Section -->
    <section class="hero-section">
      <div class="hero-content">
        <h1 class="hero-title">
          <span class="title-line">高迪 1 对 1</span>
          <span class="title-line">AI 帮你轻松找学伴</span>
        </h1>
        <p class="hero-subtitle">一对一在线陪伴，个性化定制方案，让每个孩子都能遇见适合自己的学习伙伴</p>
        <div class="hero-actions">
          <button class="btn btn-primary btn-large" @click="$router.push('/teachers')">
            找学伴
          </button>
          <button class="btn btn-outline btn-large" @click="openLoginModal('', 'teacher')">
            成为老师
          </button>
        </div>
      </div>
    </section>

    <!-- Quick Guide -->
    <section class="guide-cards-section">
      <div class="container">
        <div class="guide-cards-grid">
          <div class="guide-card guide-parent">
            <div class="guide-card-main">
              <div class="guide-star">✦</div>
              <h3>我是家长</h3>
            </div>
            <div class="guide-card-links">
              <a @click="$router.push('/teachers')">快速请家教</a>
              <a @click="$router.push('/teachers')">挑选老师</a>
              <a @click="$router.push('/guide')">请家教常见问题</a>
            </div>
          </div>
          <div class="guide-card guide-teacher">
            <div class="guide-card-main">
              <div class="guide-star">✦</div>
              <h3>我是老师</h3>
            </div>
            <div class="guide-card-links">
              <a @click="openLoginModal('', 'teacher')">我要做家教</a>
              <a @click="$router.push('/orders')">家教订单</a>
              <a @click="$router.push('/guide')">做家教常见问题</a>
            </div>
          </div>
          <div class="guide-card guide-hotline">
            <div class="guide-card-main">
              <div class="guide-star">✦</div>
              <h3>咨询热线</h3>
            </div>
            <div class="guide-card-contacts">
              <p><span>请家教：</span>赵老师 400-xxx-xxxx</p>
              <p><span>做家教：</span>洪老师 400-xxx-xxxx</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Core Process -->
    <section class="process-section">
      <div class="container">
        <h2 class="section-title">先试课，满意再付款</h2>
        <p class="section-subtitle">0 风险开启 1 对 1 学习，让每一分投入都物超所值</p>
        <div class="process-timeline">
          <div class="process-line"></div>
          <div class="process-steps">
            <div class="process-step">
              <div class="process-circle">1</div>
              <h3 class="process-title">预约老师</h3>
              <p class="process-desc">按科目、年级、时间筛选，一键预约心仪老师</p>
            </div>
            <div class="process-step">
              <div class="process-circle">2</div>
              <h3 class="process-title">免费多次试课</h3>
              <p class="process-desc">不收取任何费用，可多次试听，找到最合适的老师</p>
            </div>
            <div class="process-step">
              <div class="process-circle">3</div>
              <h3 class="process-title">满意正式上课</h3>
              <p class="process-desc">试课满意后，再安排正式课程，学习更安心</p>
            </div>
            <div class="process-step">
              <div class="process-circle">4</div>
              <h3 class="process-title">课后付款</h3>
              <p class="process-desc">每次课程结束，确认满意后再付款，零预付压力</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Trust Badges -->
    <section class="trust-section">
      <div class="container">
        <div class="trust-grid">
          <div class="trust-item">
            <div class="trust-icon">🛡️</div>
            <div class="trust-title">无押金</div>
            <div class="trust-desc">无需任何保证金，零门槛开始</div>
          </div>
          <div class="trust-item">
            <div class="trust-icon">💳</div>
            <div class="trust-title">不用预交费</div>
            <div class="trust-desc">不充值、不办卡，没有预存压力</div>
          </div>
          <div class="trust-item">
            <div class="trust-icon">🔄</div>
            <div class="trust-title">一次一付款</div>
            <div class="trust-desc">每节课结束后再付费，安全放心</div>
          </div>
        </div>
      </div>
    </section>

    <!-- Course Categories -->
    <section class="categories-section">
      <div class="container">
        <h2 class="section-title">热门课程</h2>
        <div class="categories-grid">
          <div 
            v-for="c in categories" 
            :key="c.name" 
            class="category-card"
            @click="$router.push(`/teachers?subject=${c.name}`)"
          >
            <div class="category-image">
              <div class="category-icon">{{ c.icon }}</div>
            </div>
            <div class="category-info">
              <h3 class="category-name">{{ c.name }}</h3>
              <p class="category-desc">{{ c.desc }}</p>
              <div class="category-meta">
                <span>{{ c.count }}位老师</span>
                <span class="arrow">→</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Stats Section -->
    <section class="stats-section">
      <div class="container">
        <div class="stats-grid">
          <div class="stat-item">
            <div class="stat-number">500+</div>
            <div class="stat-label">认证教师</div>
          </div>
          <div class="stat-item">
            <div class="stat-number">3000+</div>
            <div class="stat-label">服务学生</div>
          </div>
          <div class="stat-item">
            <div class="stat-number">98%</div>
            <div class="stat-label">好评率</div>
          </div>
          <div class="stat-item">
            <div class="stat-number">10000+</div>
            <div class="stat-label">授课课时</div>
          </div>
        </div>
      </div>
    </section>

  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useLoginModal } from '@/composables/useLoginModal'

const { openLoginModal } = useLoginModal()

const categories = [
  { name: '数学', icon: '📐', desc: '逻辑思维培养', count: 120 },
  { name: '英语', icon: '📖', desc: '听说读写全面提升', count: 150 },
  { name: '物理', icon: '🔬', desc: '科学探索能力', count: 80 },
  { name: '编程', icon: '💻', desc: '计算思维训练', count: 60 },
  { name: '美术', icon: '🎨', desc: '创意表达能力', count: 45 },
  { name: '音乐', icon: '🎹', desc: '艺术素养培养', count: 55 },
]


</script>

<style scoped>
.home-page {
  background: #fff;
}

/* Hero Section */
.hero-section {
  background: linear-gradient(135deg, #E62129 0%, #DC2626 50%, #B91C1C 100%);
  padding: 80px 20px;
  text-align: center;
  color: #fff;
}
.hero-content {
  max-width: 900px;
  margin: 0 auto;
}
.hero-title {
  font-size: 48px;
  font-weight: 700;
  margin-bottom: 16px;
  line-height: 1.3;
}
.title-line {
  display: block;
  text-align: center;
}
.hero-subtitle {
  font-size: 20px;
  opacity: 0.95;
  margin-bottom: 40px;
  line-height: 1.6;
}
.hero-actions {
  display: flex;
  gap: 16px;
  justify-content: center;
  flex-wrap: wrap;
}
.btn-large {
  padding: 16px 40px;
  font-size: 16px;
  border-radius: 8px;
  font-weight: 600;
}
.btn-outline {
  background: transparent;
  color: #fff;
  border: 2px solid #fff;
}
.btn-outline:hover {
  background: #fff;
  color: #E62129;
}

.process-section {
  padding: 70px 20px;
  background: #F9FAFB;
}
.process-timeline {
  position: relative;
  max-width: 1000px;
  margin: 0 auto;
}
.process-line {
  position: absolute;
  top: 28px;
  left: 12.5%;
  right: 12.5%;
  height: 2px;
  background: linear-gradient(90deg, #E62129 0%, #FCA5A5 100%);
}
.process-steps {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
  position: relative;
  z-index: 1;
}
.process-step {
  text-align: center;
  padding: 0 12px;
}
.process-circle {
  width: 56px;
  height: 56px;
  margin: 0 auto 20px;
  border-radius: 50%;
  background: #fff;
  border: 2px solid #E62129;
  color: #E62129;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  font-weight: 700;
  box-shadow: 0 2px 8px rgba(230, 33, 41, 0.12);
}
.process-title {
  font-size: 18px;
  font-weight: 700;
  color: #1F2937;
  margin-bottom: 8px;
}
.process-desc {
  font-size: 14px;
  color: #6B7280;
  line-height: 1.6;
  margin: 0;
}
@media (max-width: 768px) {
  .process-line {
    display: none;
  }
  .process-steps {
    grid-template-columns: 1fr;
    gap: 28px;
  }
  .process-step {
    display: flex;
    align-items: flex-start;
    text-align: left;
    gap: 16px;
    padding: 0;
  }
  .process-circle {
    margin: 0;
    flex-shrink: 0;
  }
}

.trust-section {
  padding: 40px 20px;
  background: #fff;
  border-top: 1px solid #F3F4F6;
  border-bottom: 1px solid #F3F4F6;
}
.trust-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 32px;
  max-width: 900px;
  margin: 0 auto;
}
.trust-item {
  text-align: center;
}
.trust-icon {
  font-size: 36px;
  margin-bottom: 10px;
}
.trust-title {
  font-size: 18px;
  font-weight: 700;
  color: #1F2937;
  margin-bottom: 4px;
}
.trust-desc {
  font-size: 13px;
  color: #6B7280;
}
@media (max-width: 768px) {
  .trust-grid {
    grid-template-columns: 1fr;
    gap: 24px;
  }
}

/* Categories Section */
.categories-section {
  padding: 60px 20px;
}
.section-title {
  font-size: 32px;
  font-weight: 700;
  color: #1F2937;
  margin-bottom: 12px;
  text-align: center;
}
.section-subtitle {
  font-size: 16px;
  color: #6B7280;
  text-align: center;
  margin-bottom: 40px;
}
.categories-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
}
.category-card {
  background: #fff;
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0,0,0,0.08);
  cursor: pointer;
  transition: all 0.3s;
}
.category-card:hover {
  box-shadow: 0 12px 30px rgba(37, 99, 235, 0.15);
  transform: translateY(-8px);
}
.category-image {
  height: 140px;
  background: linear-gradient(135deg, #E0F2FE, #DBEAFE);
  display: flex;
  align-items: center;
  justify-content: center;
}
.category-icon {
  font-size: 64px;
}
.category-info {
  padding: 20px;
}
.category-name {
  font-size: 20px;
  font-weight: 700;
  color: #1F2937;
  margin-bottom: 8px;
}
.category-desc {
  font-size: 14px;
  color: #6B7280;
  margin-bottom: 16px;
}
.category-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 14px;
  color: #2563EB;
  font-weight: 500;
}
.arrow {
  font-size: 18px;
}

.guide-cards-section {
  padding: 40px 20px;
  background: #F9FAFB;
}
.guide-cards-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  max-width: 1100px;
  margin: 0 auto;
}
.guide-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-radius: 16px;
  padding: 28px 24px;
  color: #fff;
  overflow: hidden;
  position: relative;
}
.guide-parent {
  background: linear-gradient(135deg, #10B981 0%, #84CC16 100%);
}
.guide-teacher {
  background: linear-gradient(135deg, #8B5CF6 0%, #06B6D4 100%);
}
.guide-hotline {
  background: linear-gradient(135deg, #F97316 0%, #FBBF24 100%);
}
.guide-card-main {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}
.guide-star {
  font-size: 20px;
  line-height: 1;
  opacity: 0.9;
}
.guide-card-main h3 {
  font-size: 28px;
  font-weight: 700;
  line-height: 1.3;
  margin: 0;
}
.guide-card-links {
  display: flex;
  flex-direction: column;
  gap: 8px;
  text-align: right;
}
.guide-card-links a {
  font-size: 14px;
  color: rgba(255,255,255,0.95);
  cursor: pointer;
  transition: all 0.2s;
}
.guide-card-links a:hover {
  color: #fff;
  text-decoration: underline;
}
.guide-card-contacts {
  display: flex;
  flex-direction: column;
  gap: 8px;
  text-align: right;
  font-size: 14px;
  color: rgba(255,255,255,0.95);
}
.guide-card-contacts p {
  margin: 0;
}
.guide-card-contacts span {
  opacity: 0.85;
}
@media (max-width: 1024px) {
  .guide-cards-grid {
    grid-template-columns: 1fr;
  }
  .guide-card {
    padding: 22px 20px;
  }
  .guide-card-main h3 {
    font-size: 24px;
  }
}
@media (max-width: 640px) {
  .guide-card {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }
  .guide-card-links,
  .guide-card-contacts {
    text-align: left;
  }
}

/* Stats Section */
.stats-section {
  padding: 60px 20px;
  background: #fff;
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 40px;
}
.stat-item {
  text-align: center;
}
.stat-number {
  font-size: 48px;
  font-weight: 700;
  color: #E62129;
  margin-bottom: 8px;
}
.stat-label {
  font-size: 16px;
  color: #6B7280;
}

@media (max-width: 1024px) {
  .categories-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .hero-title {
    font-size: 32px;
  }
  .hero-subtitle {
    font-size: 16px;
  }
  .categories-grid {
    grid-template-columns: 1fr;
  }
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 24px;
  }
  .stat-number {
    font-size: 36px;
  }
}
</style>
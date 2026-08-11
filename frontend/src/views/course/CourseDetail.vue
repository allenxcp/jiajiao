<template>
  <div class="course-detail-page">
    <!-- Hero Section -->
    <section class="hero-section">
      <div class="container">
        <div class="hero-content">
          <div class="course-breadcrumb">
            <span>首页</span>
            <span class="separator">/</span>
            <span>课程</span>
            <span class="separator">/</span>
            <span class="current">{{ courseData.name }}</span>
          </div>
          <h1 class="course-title">{{ courseData.name }}</h1>
          <p class="course-subtitle">{{ courseData.subtitle }}</p>
          <div class="course-tags">
            <span class="tag">{{ courseData.ageRange }}</span>
            <span class="tag">{{ courseData.duration }}</span>
            <span class="tag">{{ courseData.format }}</span>
          </div>
          <div class="course-actions">
            <button class="btn btn-primary btn-large" @click="bookTrial">
              免费试听
            </button>
            <button class="btn btn-outline btn-large" @click="consultTeacher">
              咨询老师
            </button>
          </div>
        </div>
      </div>
    </section>

    <!-- Course Overview -->
    <section class="overview-section">
      <div class="container">
        <h2 class="section-title">课程概述</h2>
        <p class="section-desc">{{ courseData.overview }}</p>
        
        <div class="stats-grid">
          <div class="stat-item">
            <div class="stat-number">{{ courseData.studentCount }}+</div>
            <div class="stat-label">学习学生</div>
          </div>
          <div class="stat-item">
            <div class="stat-number">{{ courseData.teacherCount }}+</div>
            <div class="stat-label">授课教师</div>
          </div>
          <div class="stat-item">
            <div class="stat-number">{{ courseData.satisfactionRate }}%</div>
            <div class="stat-label">满意度</div>
          </div>
          <div class="stat-item">
            <div class="stat-number">{{ courseData.classCount }}+</div>
            <div class="stat-label">授课课时</div>
          </div>
        </div>
      </div>
    </section>

    <!-- Course Levels -->
    <section class="levels-section">
      <div class="container">
        <h2 class="section-title">课程体系</h2>
        <p class="section-subtitle">科学分层，循序渐进</p>
        
        <div class="levels-grid">
          <div 
            v-for="(level, index) in courseData.levels" 
            :key="level.name"
            class="level-card"
            :class="{ active: selectedLevel === index }"
            @click="selectedLevel = index"
          >
            <div class="level-badge">{{ level.badge }}</div>
            <h3 class="level-name">{{ level.name }}</h3>
            <p class="level-stage">{{ level.stage }}</p>
            <div class="level-content">
              <div class="level-abilities">
                <h4>培养能力</h4>
                <div class="ability-tags">
                  <span v-for="ability in level.abilities" :key="ability" class="ability-tag">
                    {{ ability }}
                  </span>
                </div>
              </div>
              <div class="level-description">
                <h4>课程内容</h4>
                <p>{{ level.description }}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Teaching Services -->
    <section class="services-section">
      <div class="container">
        <h2 class="section-title">教学服务</h2>
        <p class="section-subtitle">全方位保障学习效果</p>
        
        <div class="services-grid">
          <div 
            v-for="service in courseData.services" 
            :key="service.title"
            class="service-card"
          >
            <div class="service-icon">{{ service.icon }}</div>
            <h3 class="service-title">{{ service.title }}</h3>
            <p class="service-desc">{{ service.description }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- Course Features -->
    <section class="features-section">
      <div class="container">
        <h2 class="section-title">课程特色</h2>
        <div class="features-list">
          <div 
            v-for="feature in courseData.features" 
            :key="feature.title"
            class="feature-item"
          >
            <div class="feature-icon">{{ feature.icon }}</div>
            <div class="feature-content">
              <h3 class="feature-title">{{ feature.title }}</h3>
              <p class="feature-desc">{{ feature.description }}</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Learning Outcomes -->
    <section class="outcomes-section">
      <div class="container">
        <h2 class="section-title">学习效果</h2>
        <div class="outcomes-grid">
          <div 
            v-for="outcome in courseData.outcomes" 
            :key="outcome.title"
            class="outcome-card"
          >
            <div class="outcome-icon">{{ outcome.icon }}</div>
            <h3 class="outcome-title">{{ outcome.title }}</h3>
            <p class="outcome-desc">{{ outcome.description }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- Suitable Students -->
    <section class="suitable-section">
      <div class="container">
        <h2 class="section-title">适合人群</h2>
        <div class="suitable-list">
          <div 
            v-for="student in courseData.suitableStudents" 
            :key="student"
            class="suitable-item"
          >
            <span class="check-icon">✓</span>
            <span>{{ student }}</span>
          </div>
        </div>
      </div>
    </section>

    <!-- CTA Section -->
    <section class="cta-section">
      <div class="container">
        <div class="cta-content">
          <h2>立即开始学习之旅</h2>
          <p>免费试听，满意后再付费</p>
          <button class="btn btn-primary btn-large" @click="bookTrial">
            免费预约试听
          </button>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showToast } from 'vant'

const route = useRoute()
const router = useRouter()
const selectedLevel = ref(0)

const courseData = ref({
  name: '魅力口才',
  subtitle: '提升表达能力，增强自信心，培养综合素质',
  ageRange: '4-12岁',
  duration: '45分钟/节',
  format: '1对1在线教学',
  overview: '通过系统化的口才训练，帮助孩子掌握语言表达技巧，提升逻辑思维能力，增强自信心和表现力。课程涵盖基础发音、语言表达、思维训练、舞台表现等多个维度，让孩子在各种场合都能自信表达。',
  studentCount: 5000,
  teacherCount: 200,
  satisfactionRate: 98,
  classCount: 50000,
  levels: [
    {
      badge: 'L1',
      name: '启蒙课程',
      stage: '思维启蒙期',
      abilities: ['想象能力', '判断能力', '转化能力'],
      description: '通过学习启蒙阶段的课程，让孩子准确掌握形体礼仪和发音技巧。通过儿歌、童谣、绕口令等简单有趣的课程形式，初步树立孩子在公众场合的自信心，激发他们开口表达的兴趣。'
    },
    {
      badge: 'L2',
      name: '培优课程',
      stage: '思维形成期',
      abilities: ['概括能力', '想象能力', '感悟能力'],
      description: '通过学习培优阶段的课程，让孩子初步掌握发音技巧。将诗歌、双簧、相声、快板、上镜主持等艺术形式融入课程中，锻炼孩子的语言表达能力、想象力和逻辑思维能力，增强他们的舞台表现力。'
    },
    {
      badge: 'L3',
      name: '进阶课程',
      stage: '思维发展期',
      abilities: ['预见能力', '转化能力', '感悟能力'],
      description: '通过学习进阶阶段的课程，让孩子掌握拼音的声调、拼写方法，和对汉字的象形记忆法。通过故事、戏曲、主持、采访等才艺表演，以及看图说话的形式，帮孩子掌握语言表达技巧。'
    },
    {
      badge: 'L4',
      name: '中级课程',
      stage: '综合运用期',
      abilities: ['转换能力', '适应能力', '创新能力'],
      description: '通过学习中级阶段的课程，通过思维力口语表达课、舞台魔术口才课、电视采访课等更高阶的课程学习，锻炼孩子的即兴表达能力，正确塑造他们的性格和价值观，提高他们的情商和舞台表达能力。'
    },
    {
      badge: 'L5',
      name: '高级课程',
      stage: '综合提升期',
      abilities: ['创新能力', '概括能力', '批判能力'],
      description: '通过学习高级阶段的课程，通过综艺模仿、上镜表演、配音秀等表现形式，让孩子在考试、比赛、班会等主题演讲中，会自主编写稿件、能够逻辑清晰、表达流畅地展示自我。'
    }
  ],
  services: [
    {
      icon: '📋',
      title: '一对一测评',
      description: '入学一对一测评，了解孩子特点、能力水平，设置学习目标'
    },
    {
      icon: '👨‍🏫',
      title: '课后辅导',
      description: '专业教师课后辅导，及时解答疑问，巩固学习效果'
    },
    {
      icon: '🎤',
      title: '朗诵分享会',
      description: '为孩子搭建学习交流平台，让更多孩子有机会上台锻炼'
    },
    {
      icon: '🏆',
      title: '比赛活动',
      description: '举办各类主持人选拔大赛，给孩子提供实践锻炼的平台'
    },
    {
      icon: '🎯',
      title: '定制教学',
      description: '围绕艺术与成长双目标及年龄特点定制教学方案'
    },
    {
      icon: '📹',
      title: '成长记录',
      description: '用镜头记录孩子成长的点点滴滴，见证进步'
    },
    {
      icon: '🌟',
      title: '系列实践活动',
      description: '定期组织电视台演播厅录制体验、户外采访主持实践活动'
    },
    {
      icon: '🎭',
      title: '结业实践活动',
      description: '每学期最后一堂课，集体汇报演出，将所学专业技能学以致用'
    }
  ],
  features: [
    {
      icon: '🎯',
      title: '科学分层教学',
      description: '根据孩子年龄和认知水平，科学划分课程级别，循序渐进'
    },
    {
      icon: '👨‍🏫',
      title: '专业教师团队',
      description: '5层严格筛选，百里挑一，精通教学技巧'
    },
    {
      icon: '🎮',
      title: '趣味互动课堂',
      description: '游戏化教学，激发学习兴趣，让孩子爱上表达'
    },
    {
      icon: '📊',
      title: '学习效果追踪',
      description: '实时记录学习进度，定期生成学习报告'
    },
    {
      icon: '👨‍👩‍👧',
      title: '家长随时旁听',
      description: '家长可随时旁听课程，了解孩子学习情况'
    },
    {
      icon: '🔄',
      title: '灵活调整课程',
      description: '根据孩子学习情况，灵活调整教学方案'
    }
  ],
  outcomes: [
    {
      icon: '🗣️',
      title: '语言表达能力',
      description: '能够清晰、流畅地表达自己的想法和观点'
    },
    {
      icon: '🧠',
      title: '逻辑思维能力',
      description: '培养逻辑思维，提升分析和解决问题的能力'
    },
    {
      icon: '💪',
      title: '自信心',
      description: '增强自信心，敢于在公众场合表达自己'
    },
    {
      icon: '🎭',
      title: '舞台表现力',
      description: '提升舞台表现力，在各种场合都能从容应对'
    },
    {
      icon: '🤝',
      title: '社交能力',
      description: '提升沟通技巧，增强人际交往能力'
    },
    {
      icon: '✨',
      title: '综合素质',
      description: '全面提升综合素质，为未来发展奠定基础'
    }
  ],
  suitableStudents: [
    '希望提升语言表达能力的孩子',
    '性格内向，需要增强自信心的孩子',
    '想参加演讲比赛、主持活动的孩子',
    '希望培养逻辑思维能力的孩子',
    '需要提升社交沟通能力的孩子',
    '对语言艺术感兴趣的孩子'
  ]
})

function bookTrial() {
  showToast('试听预约成功！老师将尽快联系您')
}

function consultTeacher() {
  router.push('/teachers')
}

onMounted(() => {
  const courseId = route.params.id
  // 根据课程ID加载课程数据
  console.log('Course ID:', courseId)
})
</script>

<style scoped>
.course-detail-page {
  background: #F5F6FA;
}

/* Hero Section */
.hero-section {
  background: linear-gradient(135deg, #2563EB 0%, #3B82F6 50%, #60A5FA 100%);
  padding: 60px 20px;
  color: #fff;
}
.hero-content {
  max-width: 900px;
  margin: 0 auto;
}
.course-breadcrumb {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  opacity: 0.9;
  margin-bottom: 20px;
}
.separator {
  opacity: 0.6;
}
.current {
  font-weight: 600;
}
.course-title {
  font-size: 48px;
  font-weight: 700;
  margin-bottom: 12px;
  line-height: 1.3;
}
.course-subtitle {
  font-size: 20px;
  opacity: 0.95;
  margin-bottom: 24px;
  line-height: 1.6;
}
.course-tags {
  display: flex;
  gap: 12px;
  margin-bottom: 32px;
  flex-wrap: wrap;
}
.tag {
  background: rgba(255,255,255,0.2);
  padding: 8px 20px;
  border-radius: 20px;
  font-size: 14px;
  font-weight: 500;
}
.course-actions {
  display: flex;
  gap: 16px;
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
  color: #2563EB;
}

/* Overview Section */
.overview-section {
  padding: 60px 20px;
  background: #fff;
}
.section-title {
  font-size: 32px;
  font-weight: 700;
  color: #1F2937;
  margin-bottom: 16px;
  text-align: center;
}
.section-desc {
  font-size: 16px;
  color: #6B7280;
  text-align: center;
  max-width: 800px;
  margin: 0 auto 40px;
  line-height: 1.8;
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 32px;
  max-width: 900px;
  margin: 0 auto;
}
.stat-item {
  text-align: center;
}
.stat-number {
  font-size: 48px;
  font-weight: 700;
  color: #2563EB;
  margin-bottom: 8px;
}
.stat-label {
  font-size: 14px;
  color: #6B7280;
}

/* Levels Section */
.levels-section {
  padding: 60px 20px;
}
.section-subtitle {
  font-size: 16px;
  color: #6B7280;
  text-align: center;
  margin-bottom: 40px;
}
.levels-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
  max-width: 1200px;
  margin: 0 auto;
}
.level-card {
  background: #fff;
  border-radius: 16px;
  padding: 24px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.08);
  cursor: pointer;
  transition: all 0.3s;
  border: 2px solid transparent;
}
.level-card:hover {
  box-shadow: 0 12px 30px rgba(37, 99, 235, 0.15);
  transform: translateY(-4px);
}
.level-card.active {
  border-color: #2563EB;
  box-shadow: 0 12px 30px rgba(37, 99, 235, 0.2);
}
.level-badge {
  display: inline-block;
  background: #2563EB;
  color: #fff;
  padding: 6px 16px;
  border-radius: 20px;
  font-size: 14px;
  font-weight: 700;
  margin-bottom: 12px;
}
.level-name {
  font-size: 20px;
  font-weight: 700;
  color: #1F2937;
  margin-bottom: 8px;
}
.level-stage {
  font-size: 14px;
  color: #6B7280;
  margin-bottom: 16px;
}
.level-abilities h4,
.level-description h4 {
  font-size: 14px;
  font-weight: 600;
  color: #1F2937;
  margin-bottom: 8px;
}
.ability-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}
.ability-tag {
  background: #EFF6FF;
  color: #2563EB;
  padding: 4px 12px;
  border-radius: 6px;
  font-size: 12px;
}
.level-description p {
  font-size: 14px;
  color: #6B7280;
  line-height: 1.6;
}

/* Services Section */
.services-section {
  padding: 60px 20px;
  background: #fff;
}
.services-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
}
.service-card {
  text-align: center;
  padding: 32px 20px;
}
.service-icon {
  font-size: 48px;
  margin-bottom: 16px;
}
.service-title {
  font-size: 18px;
  font-weight: 700;
  color: #1F2937;
  margin-bottom: 12px;
}
.service-desc {
  font-size: 14px;
  color: #6B7280;
  line-height: 1.6;
}

/* Features Section */
.features-section {
  padding: 60px 20px;
}
.features-list {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 24px;
  max-width: 900px;
  margin: 0 auto;
}
.feature-item {
  display: flex;
  gap: 16px;
  background: #fff;
  padding: 24px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}
.feature-icon {
  font-size: 32px;
  flex-shrink: 0;
}
.feature-title {
  font-size: 18px;
  font-weight: 700;
  color: #1F2937;
  margin-bottom: 8px;
}
.feature-desc {
  font-size: 14px;
  color: #6B7280;
  line-height: 1.6;
}

/* Outcomes Section */
.outcomes-section {
  padding: 60px 20px;
  background: #fff;
}
.outcomes-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
}
.outcome-card {
  text-align: center;
  padding: 32px 24px;
  background: linear-gradient(135deg, #EFF6FF, #DBEAFE);
  border-radius: 16px;
}
.outcome-icon {
  font-size: 48px;
  margin-bottom: 16px;
}
.outcome-title {
  font-size: 18px;
  font-weight: 700;
  color: #1F2937;
  margin-bottom: 12px;
}
.outcome-desc {
  font-size: 14px;
  color: #6B7280;
  line-height: 1.6;
}

/* Suitable Section */
.suitable-section {
  padding: 60px 20px;
}
.suitable-list {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  max-width: 800px;
  margin: 0 auto;
}
.suitable-item {
  display: flex;
  align-items: center;
  gap: 12px;
  background: #fff;
  padding: 16px 20px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}
.check-icon {
  color: #10B981;
  font-size: 20px;
  font-weight: 700;
  flex-shrink: 0;
}
.suitable-item span:last-child {
  font-size: 15px;
  color: #1F2937;
}

/* CTA Section */
.cta-section {
  padding: 80px 20px;
  background: linear-gradient(135deg, #2563EB 0%, #3B82F6 100%);
  text-align: center;
}
.cta-content h2 {
  font-size: 32px;
  font-weight: 700;
  color: #fff;
  margin-bottom: 12px;
}
.cta-content p {
  font-size: 18px;
  color: rgba(255,255,255,0.9);
  margin-bottom: 32px;
}

@media (max-width: 1024px) {
  .levels-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .services-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .course-title {
    font-size: 32px;
  }
  .course-subtitle {
    font-size: 16px;
  }
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 24px;
  }
  .levels-grid,
  .services-grid,
  .outcomes-grid {
    grid-template-columns: 1fr;
  }
  .features-list,
  .suitable-list {
    grid-template-columns: 1fr;
  }
  .stat-number {
    font-size: 36px;
  }
}
</style>
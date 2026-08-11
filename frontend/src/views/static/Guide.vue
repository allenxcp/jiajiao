<template>
  <div class="page-content">
    <div class="page-header">
      <h1>使用指南</h1>
    </div>
    <div class="page-body">
      <div class="flow-grid">
        <div class="flow-header">🎓 学生端流程</div>
        <div class="flow-header">👨‍🏫 教师端流程</div>

        <div class="flow-step">
          <div class="flow-step-icon">1</div>
          <div class="flow-step-body">
            <p class="flow-step-title">注册登录</p>
            <p class="flow-step-desc">手机号 + 短信验证码，一键完成注册登录</p>
          </div>
        </div>
        <div class="flow-step">
          <div class="flow-step-icon">1</div>
          <div class="flow-step-body">
            <p class="flow-step-title">注册登录</p>
            <p class="flow-step-desc">使用手机号快速注册，完善个人基础信息</p>
          </div>
        </div>

        <div class="flow-arrow">⬇</div>
        <div class="flow-arrow">⬇</div>

        <div class="flow-step">
          <div class="flow-step-icon">2</div>
          <div class="flow-step-body">
            <p class="flow-step-title">发布辅导需求</p>
            <p class="flow-step-desc">填写年级、科目、期望价格、上课时间、地点</p>
          </div>
        </div>
        <div class="flow-step">
          <div class="flow-step-icon">2</div>
          <div class="flow-step-body">
            <p class="flow-step-title">完善教学资料</p>
            <p class="flow-step-desc">填写擅长科目、可教年级、授课经验、简介</p>
          </div>
        </div>

        <div class="flow-arrow">⬇</div>
        <div class="flow-arrow">⬇</div>

        <div class="flow-step">
          <div class="flow-step-icon">3</div>
          <div class="flow-step-body">
            <p class="flow-step-title">挑选合适老师</p>
            <p class="flow-step-desc">按科目、年级、价格筛选，查看老师评分与经验</p>
          </div>
        </div>
        <div class="flow-step">
          <div class="flow-step-icon">3</div>
          <div class="flow-step-body">
            <p class="flow-step-title">提交资质认证</p>
            <p class="flow-step-desc">上传学历证明、教师资格证等，等待审核</p>
          </div>
        </div>

        <div class="flow-arrow">⬇</div>
        <div class="flow-arrow">⬇</div>

        <div class="flow-step">
          <div class="flow-step-icon">4</div>
          <div class="flow-step-body">
            <p class="flow-step-title">预约并试课</p>
            <p class="flow-step-desc">选择上课时间，先进行试课体验，满意后再正式报名</p>
          </div>
        </div>
        <div class="flow-step">
          <div class="flow-step-icon">4</div>
          <div class="flow-step-body">
            <p class="flow-step-title">查看并接单</p>
            <p class="flow-step-desc">在需求广场筛选符合自己专长的学生订单</p>
          </div>
        </div>

        <div class="flow-arrow">⬇</div>
        <div class="flow-arrow">⬇</div>

        <div class="flow-step">
          <div class="flow-step-icon">5</div>
          <div class="flow-step-body">
            <p class="flow-step-title">在线上课</p>
            <p class="flow-step-desc">按约定时间进入在线教室，与老师互动学习</p>
          </div>
        </div>
        <div class="flow-step">
          <div class="flow-step-icon">5</div>
          <div class="flow-step-body">
            <p class="flow-step-title">授课服务</p>
            <p class="flow-step-desc">按约定时间上课，专业辅导，保证教学质量</p>
          </div>
        </div>

        <div class="flow-arrow">⬇</div>
        <div class="flow-arrow">⬇</div>

        <div class="flow-step">
          <div class="flow-step-icon">6</div>
          <div class="flow-step-body">
            <p class="flow-step-title">评价反馈</p>
            <p class="flow-step-desc">课后对老师进行评价，帮助其他学生选择</p>
          </div>
        </div>
        <div class="flow-step">
          <div class="flow-step-icon">6</div>
          <div class="flow-step-body">
            <p class="flow-step-title">获得收入</p>
            <p class="flow-step-desc">课程完成后获得课时费，可随时申请提现</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.page-content {
  max-width: 900px;
  margin: 0 auto;
  padding: 40px 20px;
  min-height: calc(100vh - 60px);
}

.page-header {
  margin-bottom: 32px;
}

.page-header h1 {
  font-size: 28px;
  font-weight: 700;
  color: #1F2937;
  margin: 0;
}

.page-body {
  font-size: 16px;
  line-height: 1.8;
  color: #4B5563;
}

.flow-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 24px;
}

.flow-header {
  padding: 18px 22px;
  background: #FFFFFF;
  border: 1px solid #E5E7EB;
  border-radius: 16px 16px 0 0;
  border-bottom: 2px solid #FEE2E2;
  font-size: 20px;
  font-weight: 700;
  color: #1F2937;
}

.flow-step {
  display: flex;
  align-items: center;
  background: #FFFFFF;
  border-left: 1px solid #E5E7EB;
  border-right: 1px solid #E5E7EB;
  padding: 16px 20px;
  min-height: 90px;
}

.flow-step-icon {
  width: 44px;
  height: 44px;
  min-width: 44px;
  border-radius: 50%;
  background: linear-gradient(135deg, #EF4444 0%, #DC2626 100%);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  font-weight: 700;
  margin-right: 14px;
}

.flow-step-body {
  flex: 1;
}

.flow-step-title {
  font-weight: 600;
  color: #1F2937;
  font-size: 16px;
  margin: 0 0 4px;
}

.flow-step-desc {
  color: #6B7280;
  font-size: 13px;
  margin: 0;
  line-height: 1.5;
}

.flow-arrow {
  text-align: center;
  color: #9CA3AF;
  font-size: 18px;
  line-height: 1;
  padding: 4px 0;
  background: #FFFFFF;
  border-left: 1px solid #E5E7EB;
  border-right: 1px solid #E5E7EB;
}

.flow-step:last-of-type {
  border-bottom: 1px solid #E5E7EB;
  border-radius: 0 0 16px 16px;
}

.flow-arrow:nth-last-of-type(2),
.flow-arrow:last-of-type {
  border-bottom: 1px solid #E5E7EB;
  border-radius: 0 0 16px 16px;
}

.flow-arrow + .flow-step {
  border-top: none;
  border-radius: 16px 16px 0 0;
}

.flow-arrow + .flow-step:last-of-type {
  border-radius: 16px;
}

@media (max-width: 768px) {
  .flow-grid {
    grid-template-columns: 1fr;
    gap: 12px;
  }
}
</style>

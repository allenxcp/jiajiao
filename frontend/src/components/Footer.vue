<template>
  <footer class="footer">
    <div class="footer-content">
      <div class="footer-section">
        <div class="footer-logo">
          <img src="/logo_white.png" alt="高迪家教1对1" class="logo-image" />
        </div>
        <p class="footer-desc">连接优秀教师与学生，让学习更高效</p>
        <div class="footer-social">
          <span class="social-icon">📱</span>
          <span class="social-icon">💬</span>
          <span class="social-icon">📧</span>
        </div>
      </div>
      <div class="footer-section">
        <h4>快速链接</h4>
        <ul>
          <li><a href="/teachers">找学伴</a></li>
          <li><a href="/demands">发布需求</a></li>
          <li><a href="/contact">联系客服</a></li>
        </ul>
      </div>
      <div class="footer-section">
        <h4>帮助中心</h4>
        <ul>
          <li><a href="/guide">使用指南</a></li>
          <li><a href="/faq">常见问题</a></li>
          <li><a href="/feedback">意见反馈</a></li>
        </ul>
      </div>
      <div class="footer-section">
        <h4>关于我们</h4>
        <ul>
          <li><a href="/about">平台介绍</a></li>
          <li><a href="/partner">合作伙伴</a></li>
          <li><a href="/careers">加入我们</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <p>© 2026 高迪家教1对1 版权所有</p>
      <p><a href="#">隐私政策</a> | <a href="#">用户协议</a></p>
    </div>
  </footer>
</template>

<script setup lang="ts">
</script>

<style scoped>
.footer {
  background: #1F2937;
  color: #9CA3AF;
  padding: 40px 20px 20px;
  margin-top: 40px;
}
.footer-content {
  max-width: 1200px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 40px;
}
.footer-section h4 {
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 16px;
}
.footer-section ul {
  list-style: none;
  padding: 0;
}
.footer-section li {
  margin-bottom: 10px;
}
.footer-section a {
  color: #9CA3AF;
  text-decoration: none;
  font-size: 14px;
}
.footer-section a:hover { color: #fff; }
.footer-logo {
  margin-bottom: 12px;
}
.footer-logo .logo-image {
  height: 60px;
  width: auto;
}
.footer-desc {
  font-size: 14px;
  line-height: 1.6;
  margin-bottom: 16px;
}
.footer-social {
  display: flex;
  gap: 12px;
}
.social-icon {
  width: 32px;
  height: 32px;
  background: #374151;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
}
.footer-bottom {
  max-width: 1200px;
  margin: 30px auto 0;
  padding-top: 20px;
  border-top: 1px solid #374151;
  display: flex;
  justify-content: space-between;
  font-size: 13px;
}
.footer-bottom a {
  color: #9CA3AF;
  text-decoration: none;
}
.footer-bottom a:hover { color: #fff; }
@media (max-width: 768px) {
  .footer-content {
    grid-template-columns: repeat(2, 1fr);
    gap: 24px;
  }
  .footer-bottom {
    flex-direction: column;
    gap: 8px;
    text-align: center;
  }
}
</style>
<template>
  <div class="home-page">
    <!-- HERO -->
    <section class="hero">
      <div class="hero-bg">
        <div class="b1"></div>
        <div class="b2"></div>
        <div class="b3"></div>
        <div class="ring r1"></div>
        <div class="ring r2"></div>
        <div class="dot d1"></div>
        <div class="dot d2"></div>
        <div class="dot d3"></div>
        <div class="dot d4"></div>
      </div>
      <div class="wrap hero-in">
        <div class="hero-l">
          <h1>高迪1对1<br>AI帮你<span class="hl">轻松找老师</span></h1>
          <p>一对一在线陪伴，个性化定制方案，让每个孩子都能遇见适合自己的学习伙伴</p>
          <div class="hero-btns">
            <a class="btn btn-p btn-lg" @click="$router.push('/teachers')">
              立即匹配老师
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
            </a>
            <a class="btn btn-o btn-lg" @click="$router.push('/demands')">按需求找学生</a>
          </div>
          <div class="hero-feats">
            <div class="hero-ft">
              <div class="hero-ft-ic">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
              </div>
              <h5>无押金</h5>
              <p>无需任何保证金，零门槛开始</p>
            </div>
            <div class="hero-ft">
              <div class="hero-ft-ic">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="2"></rect><line x1="2" y1="10" x2="22" y2="10"></line></svg>
              </div>
              <h5>不用预交费</h5>
              <p>不充值、不办卡，没有预存压力</p>
            </div>
            <div class="hero-ft">
              <div class="hero-ft-ic">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path><path d="M3 3v5h5"></path><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"></path><path d="M16 16h5v5"></path></svg>
              </div>
              <h5>一次一付款</h5>
              <p>每节课结束后再付费，安全放心</p>
            </div>
          </div>
        </div>
        <div class="hero-r">
          <div class="match-stage">
            <div class="match-ring mr2"></div>
            <div class="match-ring mr1"></div>
            <div class="orbit orbit-student">
              <div class="match-line ml-1">
                <div class="match-line-glow"></div>
              </div>
              <div class="match-node-wrapper w-student">
                <div class="match-node mn-student">
                  <div class="mn-ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg></div>
                  <h4>学生</h4>
                  <p>发布需求</p>
                </div>
              </div>
            </div>
            <div class="orbit orbit-parent">
              <div class="match-line ml-2">
                <div class="match-line-glow"></div>
              </div>
              <div class="match-node-wrapper w-parent">
                <div class="match-node mn-parent">
                  <div class="mn-ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg></div>
                  <h4>家长</h4>
                  <p>筛选把关</p>
                </div>
              </div>
            </div>
            <div class="orbit orbit-teacher">
              <div class="match-line ml-3">
                <div class="match-line-glow"></div>
              </div>
              <div class="match-node-wrapper w-teacher">
                <div class="match-node mn-teacher">
                  <div class="mn-ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 10v6M2 10l10-5 10 5-10 5z"></path><path d="M6 12v5c3 3 9 3 12 0v-5"></path></svg></div>
                  <h4>老师</h4>
                  <p>在线接单</p>
                </div>
              </div>
            </div>
            <div class="match-ai">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a10 10 0 1 0 10 10H12V2z"></path><path d="M12 12 2.1 9.9"></path><path d="M12 12v9.9"></path></svg>
              <span>AI 匹配</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- HOW IT WORKS -->
    <section class="sec howto" id="howto">
      <div class="wrap">
        <div class="sec-h">
          <h2>先试课，满意再付款</h2>
          <p>0 风险开启 1 对 1 学习，让每一分投入都物超所值</p>
        </div>
        <div class="steps">
          <div v-for="(s, i) in steps" :key="i" class="step">
            <div class="step-ic-wrap">
              <div class="step-ic" v-html="s.icon"></div>
              <div class="step-num">{{ i + 1 }}</div>
            </div>
            <h4>{{ s.title }}</h4>
            <p>{{ s.desc }}</p>
            <div v-if="i < steps.length - 1" class="step-arrow">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- SUBJECTS -->
    <section class="sec subjects" id="subjects">
      <div class="wrap">
        <div class="sec-h">
          <h2>多元学科 覆盖全学段</h2>
          <p>选择学科，浏览认证老师，AI帮你精准匹配最合适的学伴</p>
        </div>
        <div class="sub-grid">
          <div v-for="c in categories" :key="c.name" class="scard" @click="$router.push(`/teachers?subject=${c.name}`)">
            <div class="scard-accent"></div>
            <div class="scard-ic" v-html="c.svg"></div>
            <h3>{{ c.name }}</h3>
            <p>{{ c.desc }}</p>
            <div class="scard-ft">
              <span class="scard-count"><b>{{ c.count }}</b> 位老师</span>
              <div class="scard-go">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- STATS -->
    <section class="stats" id="stats">
      <div class="stats-bg s1"></div>
      <div class="stats-bg s2"></div>
      <div class="stats-bg"><span class="wm wm1">500+</span></div>
      <div class="stats-bg"><span class="wm wm2">10000+</span></div>
      <div class="wrap">
        <div class="stats-in">
          <div v-for="s in stats" :key="s.label" class="stat">
            <div class="stat-num">{{ s.num }}<span class="stat-suf">{{ s.suf }}</span></div>
            <div class="stat-bar"></div>
            <div class="stat-lbl">{{ s.label }}</div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'

const router = useRouter()

const steps = [
  {
    title: '预约老师',
    desc: '按科目、年级、时间筛选，一键预约心仪老师',
    icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line><path d="M8 14h.01"></path><path d="M12 14h.01"></path><path d="M16 14h.01"></path><path d="M8 18h.01"></path><path d="M12 18h.01"></path></svg>`,
  },
  {
    title: '免费多次试课',
    desc: '不收取任何费用，可多次试听，找到最合适的老师',
    icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path><path d="M3 3v5h5"></path><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"></path><path d="M16 16h5v5"></path></svg>`,
  },
  {
    title: '满意正式上课',
    desc: '试课满意后，再安排正式课程，学习更安心',
    icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>`,
  },
  {
    title: '课后付款',
    desc: '每次课程结束，确认满意后再付款，零预付压力',
    icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="2"></rect><line x1="2" y1="10" x2="22" y2="10"></line></svg>`,
  },
]

const categories = [
  { name: '数学', desc: '逻辑思维培养', count: 120, svg: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"></path><path d="M7 14l4-4 4 4 6-6"></path></svg>` },
  { name: '英语', desc: '听说读写全面提升', count: 150, svg: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>` },
  { name: '物理', desc: '科学探索能力', count: 80, svg: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="2"></circle><path d="M16.24 7.76a6 6 0 0 1 0 8.49m-8.48-.01a6 6 0 0 1 0-8.49m11.31-2.82a10 10 0 0 1 0 14.14m-14.14 0a10 10 0 0 1 0-14.14"></path></svg>` },
  { name: '编程', desc: '计算思维训练', count: 60, svg: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"></polyline><polyline points="8 6 2 12 8 18"></polyline></svg>` },
  { name: '美术', desc: '创意表达能力', count: 45, svg: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="6.5" r="2.5"></circle><circle cx="19" cy="13" r="2.5"></circle><circle cx="6" cy="12" r="2.5"></circle><circle cx="10" cy="20" r="2.5"></circle></svg>` },
  { name: '音乐', desc: '艺术素养培养', count: 55, svg: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"></path><circle cx="6" cy="18" r="3"></circle><circle cx="18" cy="16" r="3"></circle></svg>` },
]

const stats = [
  { num: '500', suf: '+', label: '认证教师' },
  { num: '3000', suf: '+', label: '服务学生' },
  { num: '98', suf: '%', label: '匹配满意度' },
  { num: '10000', suf: '+', label: '授课课时' },
]
</script>

<style scoped>
.home-page {
  --p: #EB4743;
  --p5: #FEF6F6;
  --p10: #FDEDED;
  --p20: #FBDADA;
  --p30: #F8C5C3;
  --p50: #F2A09D;
  --p70: #EE6C68;
  --p100: #EB4743;
  --p600: #D63F3B;
  --p700: #B8332F;
  --p800: #8B2622;
  --p900: #6B1D1A;
  --c: #F9F6E5;
  --c5: #FCFAEF;
  --c10: #F9F6E5;
  --c20: #F3EFD6;
  --c30: #EDE8CC;
  --n0: #fff;
  --n50: #FAFAFA;
  --n100: #F4F4F5;
  --n200: #E5E7EB;
  --n300: #D1D5DB;
  --n400: #9CA3AF;
  --n500: #6B7280;
  --n600: #4B5563;
  --n700: #374151;
  --n800: #1F2937;
  --n900: #111827;
  --r: 14px;
  --r-lg: 20px;
  --r-xl: 28px;
  --sh: 0 1px 3px rgba(0,0,0,.05), 0 1px 2px rgba(0,0,0,.03);
  --sh-md: 0 4px 12px rgba(0,0,0,.07), 0 2px 4px rgba(0,0,0,.03);
  --sh-lg: 0 12px 32px rgba(0,0,0,.09), 0 4px 8px rgba(0,0,0,.04);
  --sh-xl: 0 24px 48px rgba(0,0,0,.11), 0 8px 16px rgba(0,0,0,.05);
  --sh-p: 0 4px 16px rgba(235,71,67,.22);
  --sh-p-lg: 0 8px 24px rgba(235,71,67,.30);
  color: var(--n800);
  background: var(--c);
  line-height: 1.6;
  overflow-x: hidden;
  min-height: 100vh;
}

a { text-decoration: none; color: inherit; cursor: pointer; }
ul { list-style: none; }
.wrap { max-width: 1180px; margin: 0 auto; padding: 0 24px; }

.btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 11px 28px;
  border: none;
  border-radius: 100px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all .25s ease;
  white-space: nowrap;
}
.btn-p {
  background: var(--p);
  color: #fff;
  box-shadow: var(--sh-p);
}
.btn-p:hover {
  background: var(--p600);
  transform: translateY(-2px);
  box-shadow: var(--sh-p-lg);
}
.btn-o {
  background: transparent;
  color: var(--p);
  border: 1.5px solid var(--p20);
}
.btn-o:hover {
  background: var(--p5);
  border-color: var(--p30);
}
.btn-lg { padding: 15px 36px; font-size: 15px; }

/* HERO */
.hero {
  position: relative;
  padding: 124px 0 40px;
  overflow: hidden;
  background: linear-gradient(180deg, var(--c5) 0%, var(--c) 35%, var(--c5) 100%);
}
.hero-bg {
  position: absolute;
  inset: 0;
  z-index: 0;
  overflow: hidden;
}
.hero-bg .b1 {
  position: absolute;
  top: -200px;
  right: -100px;
  width: 600px;
  height: 600px;
  border-radius: 50%;
  background: radial-gradient(circle at center, var(--p10), transparent 65%);
  opacity: .9;
}
.hero-bg .b2 {
  position: absolute;
  bottom: -200px;
  left: -100px;
  width: 500px;
  height: 500px;
  border-radius: 50%;
  background: radial-gradient(circle at center, var(--p5), transparent 65%);
  opacity: .7;
}
.hero-bg .b3 {
  position: absolute;
  top: 30%;
  left: 50%;
  width: 300px;
  height: 300px;
  border-radius: 50%;
  background: radial-gradient(circle at center, var(--c20), transparent 65%);
  opacity: .5;
}
.hero-bg .dot {
  position: absolute;
  border-radius: 50%;
  opacity: .35;
}
.hero-bg .d1 { top: 15%; left: 10%; width: 12px; height: 12px; background: var(--p); }
.hero-bg .d2 { top: 25%; right: 15%; width: 8px; height: 8px; background: var(--p70); }
.hero-bg .d3 { bottom: 20%; right: 8%; width: 10px; height: 10px; background: var(--p); }
.hero-bg .d4 { bottom: 30%; left: 12%; width: 6px; height: 6px; background: var(--p70); }
.hero-bg .ring {
  position: absolute;
  border-radius: 50%;
  border: 2px dashed var(--p20);
  opacity: .5;
}
.hero-bg .r1 { top: 10%; right: 5%; width: 120px; height: 120px; }
.hero-bg .r2 { bottom: 15%; left: 8%; width: 80px; height: 80px; border-color: var(--c30); }

.hero-in {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: 1.1fr .9fr;
  gap: 60px;
  align-items: center;
}
.hero-l { max-width: 560px; }
.hero h1 {
  font-size: 48px;
  font-weight: 900;
  line-height: 1.2;
  letter-spacing: -.02em;
  margin-bottom: 20px;
  color: var(--n900);
}
.hero h1 .hl { color: var(--p); }
.hero p {
  font-size: 17px;
  color: var(--n500);
  margin-bottom: 32px;
}
.hero-btns {
  display: flex;
  gap: 16px;
  margin-bottom: 36px;
  flex-wrap: wrap;
}
.hero-feats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  max-width: 560px;
}
.hero-ft {
  text-align: left;
  padding: 16px 18px;
  background: var(--n0);
  border: 1px solid var(--c20);
  border-radius: var(--r-lg);
  box-shadow: var(--sh);
  transition: all .3s ease;
}
.hero-ft:hover {
  transform: translateY(-4px);
  box-shadow: var(--sh-md);
  border-color: var(--p10);
}
.hero-ft-ic {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--p5);
  color: var(--p);
  margin-bottom: 12px;
  transition: all .3s;
}
.hero-ft:hover .hero-ft-ic {
  background: var(--p);
  color: #fff;
  transform: scale(1.08);
}
.hero-ft-ic svg { width: 22px; height: 22px; }
.hero-ft h5 {
  font-size: 15px;
  font-weight: 700;
  color: var(--n900);
  margin-bottom: 4px;
}
.hero-ft p {
  font-size: 13px;
  color: var(--n500);
  line-height: 1.5;
  margin: 0;
}

/* MATCH STAGE */
.hero-r {
  position: relative;
  min-height: 420px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.match-stage {
  position: relative;
  width: 100%;
  max-width: 420px;
  aspect-ratio: 1;
  --orbit-r: 130px;
  --line-w: 130px;
}
.match-ring {
  position: absolute;
  border-radius: 50%;
  border: 2px dashed var(--p20);
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
}
.mr1 { width: 70%; height: 70%; animation: spin 43s linear infinite; }
.mr2 { width: 100%; height: 100%; border-color: var(--c30); animation: spin 67s linear infinite reverse; }
@keyframes spin { to { transform: translate(-50%, -50%) rotate(360deg) } }

.orbit {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  animation: orbit-spin 29s linear infinite;
  will-change: transform;
}
.orbit-student { animation-duration: 25s; }
.orbit-parent { animation-duration: 35s; }
.orbit-teacher { animation-duration: 45s; }
@keyframes orbit-spin { from { transform: translate(-50%, -50%) rotate(0deg) } to { transform: translate(-50%, -50%) rotate(360deg) } }

.match-line {
  position: absolute;
  top: 0;
  left: 0;
  width: var(--line-w);
  height: 2px;
  transform-origin: left center;
}
.match-line-glow {
  position: absolute;
  top: 0; left: 0; right: 0; bottom: 0;
  background: linear-gradient(90deg, var(--p30), var(--c30));
  opacity: .5;
}
.ml-1 { transform: translate(0, -50%) rotate(225deg); }
.ml-2 { transform: translate(0, -50%) rotate(135deg); }
.ml-3 { transform: translate(0, -50%) rotate(45deg); }

.match-node-wrapper {
  position: absolute;
  top: 50%;
  left: 50%;
  z-index: 2;
}
.w-student { transform: translate(-50%, -50%) rotate(225deg) translateX(var(--orbit-r)); }
.w-parent { transform: translate(-50%, -50%) rotate(135deg) translateX(var(--orbit-r)); }
.w-teacher { transform: translate(-50%, -50%) rotate(45deg) translateX(var(--orbit-r)); }

.match-node {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  will-change: transform;
}
.orbit-student .match-node { animation: counter-student 25s linear infinite; }
.orbit-parent .match-node { animation: counter-parent 35s linear infinite; }
.orbit-teacher .match-node { animation: counter-teacher 45s linear infinite; }
@keyframes counter-student { from { transform: rotate(-225deg) } to { transform: rotate(-585deg) } }
@keyframes counter-parent { from { transform: rotate(-135deg) } to { transform: rotate(-495deg) } }
@keyframes counter-teacher { from { transform: rotate(-45deg) } to { transform: rotate(-405deg) } }

.mn-ic {
  width: 64px;
  height: 64px;
  border-radius: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: var(--sh-lg);
}
.mn-ic svg { width: 28px; height: 28px; }
.match-node h4 { font-size: 15px; font-weight: 700; color: var(--n800); }
.match-node p { font-size: 12px; color: var(--n500); margin: 0; }

.mn-student .mn-ic { background: linear-gradient(135deg, var(--p), var(--p800)); }
.mn-parent .mn-ic { background: linear-gradient(135deg, var(--n600), var(--n800)); }
.mn-teacher .mn-ic { background: linear-gradient(135deg, var(--n700), var(--n900)); }

.match-ai {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  z-index: 3;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}
.match-ai > svg {
  width: 36px;
  height: 36px;
  color: var(--p);
  animation: pulse 2s ease-in-out infinite;
}
@keyframes pulse { 0%,100% { transform: scale(1) } 50% { transform: scale(1.15) } }
.match-ai span {
  font-size: 12px;
  font-weight: 700;
  color: var(--p700);
  background: var(--p5);
  padding: 3px 12px;
  border-radius: 100px;
  border: 1px solid var(--p10);
}

/* SECTION HEAD */
.sec { padding: 80px 0; position: relative; overflow: hidden; }
.sec-h { text-align: center; margin-bottom: 56px; }
.sec-tag {
  display: inline-block;
  padding: 5px 18px;
  background: var(--p5);
  color: var(--p);
  font-size: 13px;
  font-weight: 700;
  border-radius: 100px;
  margin-bottom: 16px;
}
.sec-h h2 {
  font-size: 36px;
  font-weight: 900;
  letter-spacing: -.02em;
  margin-bottom: 12px;
  color: var(--n900);
}
.sec-h p { font-size: 16px; color: var(--n500); }

/* STEPS */
.howto { background: var(--c); padding: 40px 0; }
.howto::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--c30), transparent);
}
.steps {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
  position: relative;
  max-width: 1100px;
  margin: 0 auto;
}
.step {
  position: relative;
  text-align: center;
  background: var(--n0);
  border-radius: var(--r-xl);
  padding: 40px 24px 32px;
  border: 1px solid var(--c30);
  box-shadow: var(--sh);
  transition: all .3s ease;
}
.step:hover {
  transform: translateY(-6px);
  box-shadow: var(--sh-lg);
  border-color: var(--p10);
}
.step-ic-wrap {
  position: relative;
  display: inline-block;
  margin-bottom: 22px;
}
.step-ic {
  width: 64px;
  height: 64px;
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--p5);
  color: var(--p);
  transition: all .3s;
}
.step-ic :deep(svg) { width: 30px; height: 30px; }
.step:hover .step-ic {
  background: var(--p);
  color: #fff;
  transform: scale(1.08);
}
.step-num {
  position: absolute;
  top: -6px;
  right: -6px;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--n800);
  color: #fff;
  font-size: 13px;
  font-weight: 800;
  box-shadow: 0 0 0 3px var(--n0);
}
.step-arrow {
  position: absolute;
  top: 50%;
  right: -22px;
  transform: translateY(-50%);
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--c5);
  border: 1px solid var(--c30);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--p);
  z-index: 2;
}
.step-arrow svg { width: 16px; height: 16px; }
.step:last-child .step-arrow { display: none; }
.step h4 { font-size: 18px; font-weight: 700; margin-bottom: 10px; color: var(--n900); }
.step p { font-size: 14px; color: var(--n500); line-height: 1.7; max-width: 220px; margin: 0 auto; }

/* SUBJECTS */
.subjects { background: var(--c); padding: 40px 0; }
.subjects::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--c30), transparent);
}
.sub-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
}
.scard {
  position: relative;
  background: var(--n0);
  border-radius: var(--r-lg);
  padding: 32px 28px;
  border: 1px solid var(--c20);
  box-shadow: var(--sh);
  transition: all .3s ease;
  overflow: hidden;
  cursor: pointer;
}
.scard:hover {
  transform: translateY(-6px);
  box-shadow: var(--sh-lg);
  border-color: var(--p10);
}
.scard-accent {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: var(--p);
}
.scard-ic {
  width: 56px;
  height: 56px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 20px;
  transition: all .3s;
  background: var(--p5);
  color: var(--p);
}
.scard-ic :deep(svg) { width: 28px; height: 28px; }
.scard:hover .scard-ic {
  transform: scale(1.1);
  background: var(--p);
  color: #fff;
}
.scard h3 { font-size: 22px; font-weight: 800; margin-bottom: 6px; color: var(--n900); }
.scard p { font-size: 14px; color: var(--n500); margin-bottom: 20px; }
.scard-ft {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.scard-count { font-size: 14px; color: var(--n500); }
.scard-count b { font-size: 18px; font-weight: 800; color: var(--p); }
.scard-go {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--c5);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--p);
  transition: all .3s;
}
.scard-go svg { width: 18px; height: 18px; }
.scard:hover .scard-go {
  background: var(--p);
  color: #fff;
  transform: translateX(4px);
}

/* STATS */
.stats {
  position: relative;
  padding: 80px 0;
  background: linear-gradient(135deg, var(--p) 0%, var(--p800) 100%);
  overflow: hidden;
}
.stats-bg {
  position: absolute;
  border-radius: 50%;
}
.stats-bg.s1 {
  top: -100px;
  right: -100px;
  width: 400px;
  height: 400px;
  background: radial-gradient(circle, rgba(255,255,255,.08), transparent 70%);
}
.stats-bg.s2 {
  bottom: -150px;
  left: -100px;
  width: 350px;
  height: 350px;
  background: radial-gradient(circle, rgba(249,246,229,.06), transparent 70%);
}
.stats-bg .wm {
  position: absolute;
  font-size: 140px;
  font-weight: 900;
  color: rgba(255,255,255,.04);
  letter-spacing: -.05em;
  line-height: 1;
  white-space: nowrap;
  pointer-events: none;
}
.stats-bg .wm1 { top: 20px; right: 40px; }
.stats-bg .wm2 { bottom: 10px; left: 40px; }
.stats-in {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 40px;
  position: relative;
  z-index: 1;
}
.stat {
  text-align: center;
  position: relative;
}
.stat::after {
  content: '';
  position: absolute;
  top: 50%;
  right: -20px;
  transform: translateY(-50%);
  width: 1px;
  height: 60%;
  background: linear-gradient(180deg, transparent, rgba(255,255,255,.15), transparent);
}
.stat:last-child::after { display: none; }
.stat-num {
  font-size: 48px;
  font-weight: 900;
  color: #fff;
  letter-spacing: -.02em;
  line-height: 1;
}
.stat-suf { font-size: 28px; font-weight: 700; opacity: .8; }
.stat-bar {
  width: 40px;
  height: 3px;
  background: var(--c);
  margin: 16px auto;
  border-radius: 3px;
}
.stat-lbl { font-size: 15px; color: rgba(255,255,255,.75); font-weight: 500; }

/* RESPONSIVE */
@media (max-width: 1024px) {
  .hero-in { grid-template-columns: 1fr; gap: 48px; }
  .hero-r { order: -1; min-height: 340px; }
  .hero h1 { font-size: 40px; }
  .match-stage { max-width: 340px; --orbit-r: 110px; --line-w: 110px; }
  .steps { grid-template-columns: repeat(2, 1fr); gap: 20px; }
  .step-arrow { display: none; }
  .sub-grid { grid-template-columns: repeat(2, 1fr); }
  .stats-in { grid-template-columns: repeat(2, 1fr); gap: 36px; }
  .stat::after { display: none; }
}

@media (max-width: 768px) {
  .hero { padding: 90px 0 60px; }
  .hero h1 { font-size: 32px; }
  .hero p { font-size: 16px; }
  .hero-btns { flex-direction: column; }
  .hero-feats { grid-template-columns: 1fr; gap: 12px; }
  .sec { padding: 60px 0; }
  .sec-h h2 { font-size: 28px; }
  .steps { grid-template-columns: 1fr; gap: 20px; max-width: 400px; margin: 0 auto; }
  .step { padding: 32px 24px 28px; }
  .sub-grid { grid-template-columns: 1fr; }
  .stats-in { grid-template-columns: 1fr 1fr; gap: 28px; }
  .stat-num { font-size: 36px; }
  .hero-r { min-height: 280px; }
  .match-stage { max-width: 260px; --orbit-r: 80px; --line-w: 80px; }
  .mn-ic { width: 44px; height: 44px; border-radius: 12px; }
  .mn-ic svg { width: 20px; height: 20px; }
  .match-node h4 { font-size: 12px; }
  .match-node p { font-size: 10px; }
  .orbit-student, .orbit-student .match-node { animation-duration: 28s; }
  .orbit-parent, .orbit-parent .match-node { animation-duration: 38s; }
  .orbit-teacher, .orbit-teacher .match-node { animation-duration: 48s; }
}

@media (max-width: 480px) {
  .hero-r { min-height: 240px; }
  .match-stage { max-width: 220px; --orbit-r: 65px; --line-w: 65px; }
  .mn-ic { width: 40px; height: 40px; border-radius: 10px; }
  .mn-ic svg { width: 18px; height: 18px; }
}

@media (prefers-reduced-motion: reduce) {
  .orbit, .match-node, .match-ring, .match-ai > svg { animation: none !important; }
}
</style>

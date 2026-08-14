<template>
  <div class="jd-list-page">
    <div class="header-bar">
      <div class="header-inner">
        <div class="logo" @click="$router.push('/')">家教平台</div>
        <div class="search-box">
          <input v-model="keyword" placeholder="搜索科目、需求..." @keyup.enter="search" />
          <button @click="search" class="search-btn">搜索</button>
        </div>
      </div>
    </div>

    <div class="filter-bar">
      <div class="filter-row">
        <div class="filter-item" :class="{ 'filter-active': filters.subject }" @click="toggleDropdown('subject')">
          <span class="filter-text">{{ filters.subject || '科目' }}</span>
          <i class="filter-arrow">{{ dropdowns.subject ? '▲' : '▼' }}</i>
        </div>
        <div class="filter-item" :class="{ 'filter-active': filters.grade }" @click="toggleDropdown('grade')">
          <span class="filter-text">{{ filters.grade || '年级' }}</span>
          <i class="filter-arrow">{{ dropdowns.grade ? '▲' : '▼' }}</i>
        </div>
        <div class="filter-item" :class="{ 'filter-active': filters.work_type }" @click="toggleDropdown('work_type')">
          <span class="filter-text">{{ filters.work_type || '性质' }}</span>
          <i class="filter-arrow">{{ dropdowns.work_type ? '▲' : '▼' }}</i>
        </div>
        <div class="filter-item" :class="{ 'filter-active': filters.price }" @click="toggleDropdown('price')">
          <span class="filter-text">{{ getPriceLabel(filters.price) || '预算' }}</span>
          <i class="filter-arrow">{{ dropdowns.price ? '▲' : '▼' }}</i>
        </div>
        <span class="filter-divider">|</span>
        <div class="filter-tag" :class="{ 'tag-active': filters.urgent }" @click="setFilter('urgent', '1')">{{ filters.urgent ? '✓' : '' }}紧急</div>
        <div class="filter-tag" :class="{ 'tag-active': filters.has_reply }" @click="setFilter('has_reply', '1')">{{ filters.has_reply ? '✓' : '' }}有回复</div>
        <button v-if="showPublishButton" class="btn-publish" @click="handlePublishDemand">发布需求</button>
      </div>

      <div class="dropdown-panel" v-if="activeDropdown">
        <div class="dropdown-content" v-if="dropdowns.subject">
          <div class="dropdown-options">
            <div :class="['dropdown-option', !filters.subject ? 'option-active' : '']" @click="toggleFilter('subject', '')">全部</div>
            <div v-for="s in subjectOptions" :key="s" :class="['dropdown-option', filters.subject === s ? 'option-active' : '']" @click="toggleFilter('subject', s)">
              {{ s }}
            </div>
          </div>
        </div>
        <div class="dropdown-content" v-if="dropdowns.grade">
          <div class="dropdown-options">
            <div :class="['dropdown-option', !filters.grade ? 'option-active' : '']" @click="toggleFilter('grade', '')">全部</div>
            <div v-for="g in gradeOptions" :key="g" :class="['dropdown-option', filters.grade === g ? 'option-active' : '']" @click="toggleFilter('grade', g)">
              {{ g }}
            </div>
          </div>
        </div>
        <div class="dropdown-content" v-if="dropdowns.work_type">
          <div class="dropdown-options">
            <div :class="['dropdown-option', !filters.work_type ? 'option-active' : '']" @click="toggleFilter('work_type', '')">全部</div>
            <div v-for="w in workOptions" :key="w" :class="['dropdown-option', filters.work_type === w ? 'option-active' : '']" @click="toggleFilter('work_type', w)">
              {{ w }}
            </div>
          </div>
        </div>
        <div class="dropdown-content" v-if="dropdowns.price">
          <div class="dropdown-options">
            <div :class="['dropdown-option', !filters.price ? 'option-active' : '']" @click="toggleFilter('price', '')">全部</div>
            <div v-for="p in priceOptions" :key="p.value" :class="['dropdown-option', filters.price === p.value ? 'option-active' : '']" @click="toggleFilter('price', p.value)">
              {{ p.label }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="content-area">
      <ListSkeleton v-if="loading && list.length === 0" :count="12" />
      <div class="goods-grid" v-else-if="list.length > 0">
        <div v-for="d in list" :key="d.id" class="goods-card" @click="$router.push(`/demands/${d.id}`)">
          <div class="goods-img">
            <img v-if="d.images?.[0]" :src="d.images[0]" />
            <span v-else class="img-placeholder">{{ d.title?.[0] }}</span>
          </div>
          <div class="goods-info">
            <div class="goods-price"><em>¥</em><span>{{ d.budget_min || 0 }}~{{ d.budget_max || 0 }}</span><i>/时</i></div>
            <div class="goods-title">{{ d.title }}</div>
            <div class="goods-tags">
              <span
                v-for="s in getSubjectTags(d.subjects)"
                :key="s"
                class="tag-item"
                :class="{ 'tag-active': filters.subject && s === filters.subject }"
              >{{ s }}</span>
              <span v-if="d.is_urgent" class="tag-item urgent">紧急</span>
            </div>
            <div class="goods-meta">
              <span>{{ d.grade || '-' }}</span>
              <span>{{ d.work_type || '-' }}</span>
            </div>
            <div class="goods-store">回复数: {{ d.reply_count || 0 }} | 发布: {{ formatDate(d.created_at) }}</div>
          </div>
        </div>
      </div>
      <div v-else-if="!loading" class="empty-state">暂无符合条件的需求</div>
      <div v-if="!finished && list.length > 0" class="load-more">
        <button @click="loadMore" :disabled="loading">{{ loading ? '加载中...' : '加载更多' }}</button>
      </div>
      <div ref="sentinel" class="scroll-sentinel"></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { demandApi } from '@/api/demand'
import { useUserStore } from '@/stores/user'
import { useLoginModal } from '@/composables/useLoginModal'
import ListSkeleton from '@/components/ListSkeleton.vue'

const route = useRoute()
const router = useRouter()
const keyword = ref('')
const list = ref<any[]>([])
const loading = ref(false)
const finished = ref(false)
const page = ref(1)
const sentinel = ref<HTMLElement | null>(null)
let observer: IntersectionObserver | null = null

const store = useUserStore()
const { openLoginModal } = useLoginModal()
const isLoggedIn = computed(() => store.isLoggedIn)
const showPublishButton = computed(() => !store.isLoggedIn || (store.isLoggedIn && store.role !== 'teacher'))

const filters = reactive({ subject: '', grade: '', work_type: '', price: '', urgent: '', has_reply: '' })
const dropdowns = reactive({ subject: false, grade: false, work_type: false, price: false })

const subjectOptions = ['数学','英语','物理','化学','语文','编程','生物','历史','地理','政治']
const gradeOptions = [
  '小学一年级', '小学二年级', '小学三年级', '小学四年级', '小学五年级', '小学六年级',
  '初一', '初二', '初三',
  '高一', '高二', '高三',
]
const workOptions = ['兼职', '全职']
const priceOptions = [
  { label: '¥50以下', value: '0-50' },
  { label: '¥50-100', value: '50-100' }, { label: '¥100-200', value: '100-200' },
  { label: '¥200以上', value: '200-99999' },
]

const activeDropdown = computed(() => {
  return dropdowns.subject || dropdowns.grade || dropdowns.work_type || dropdowns.price
})

function getPriceLabel(value: string) {
  const found = priceOptions.find(p => p.value === value)
  return found ? found.label : ''
}

function getSubjectTags(subjects: string[] = []) {
  if (!filters.subject) return subjects.slice(0, 4)
  const rest = subjects.filter(s => s !== filters.subject)
  return [filters.subject, ...rest].slice(0, 4)
}

function formatDate(dateStr: string) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return `${date.getMonth() + 1}/${date.getDate()}`
}

function toggleDropdown(key: string) {
  const isOpen = key === 'subject' && dropdowns.subject ||
                 key === 'grade' && dropdowns.grade ||
                 key === 'work_type' && dropdowns.work_type ||
                 key === 'price' && dropdowns.price
  
  dropdowns.subject = false
  dropdowns.grade = false
  dropdowns.work_type = false
  dropdowns.price = false
  
  if (!isOpen) {
    if (key === 'subject') dropdowns.subject = true
    if (key === 'grade') dropdowns.grade = true
    if (key === 'work_type') dropdowns.work_type = true
    if (key === 'price') dropdowns.price = true
  }
}

function toggleFilter(key: string, value: string) { 
  const currentValue = filters[key as keyof typeof filters] as string
  if (currentValue === value) {
    (filters as any)[key] = ''
  } else {
    (filters as any)[key] = value
  }
  dropdowns.subject = false
  dropdowns.grade = false
  dropdowns.work_type = false
  dropdowns.price = false
  search()
}

function setFilter(key: string, value: string) { 
  const currentValue = filters[key as keyof typeof filters] as string
  if (currentValue === value) {
    (filters as any)[key] = ''
  } else {
    (filters as any)[key] = value
  }
  search()
}

async function search() { page.value = 1; list.value = []; finished.value = false; await fetchData() }

async function fetchData() {
  loading.value = true
  const params: any = { page: page.value, page_size: 12 }
  if (filters.subject) params.subject = filters.subject
  if (filters.grade) params.grade = filters.grade
  if (filters.work_type) params.work_type = filters.work_type
  if (filters.price) params.price_range = filters.price
  if (filters.urgent) params.urgent = filters.urgent
  if (filters.has_reply) params.has_reply = filters.has_reply
  if (keyword.value) params.keyword = keyword.value
  try {
    const res = await demandApi.getList(params) as any
    const data = res.results || []
    if (data.length < 12) finished.value = true
    list.value = [...list.value, ...data]
  } catch {} finally { loading.value = false }
}
async function loadMore() { page.value++; await fetchData() }

function handlePublishDemand() {
  if (!isLoggedIn.value) {
    openLoginModal('/profile/student?tab=demands')
  } else {
    router.push('/profile/student?tab=demands')
  }
}

onMounted(() => { 
  if (route.query.keyword) keyword.value = route.query.keyword as string
  search()
  if (sentinel.value && 'IntersectionObserver' in window) {
    observer = new IntersectionObserver((entries) => {
      const entry = entries[0]
      if (entry.isIntersecting && !loading.value && !finished.value) {
        loadMore()
      }
    }, { rootMargin: '0px 0px 200px 0px' })
    observer.observe(sentinel.value)
  }
})
onUnmounted(() => {
  if (observer && sentinel.value) {
    observer.unobserve(sentinel.value)
    observer.disconnect()
    observer = null
  }
})
</script>

<style scoped>
.jd-list-page { min-height: 100vh; background: #F4F4F4; }

.header-bar { background: #E2231A; padding: 12px 0; }
.header-inner { display: flex; align-items: center; gap: 20px; max-width: 1200px; margin: 0 auto; padding: 0 20px; }
.logo { color: #fff; font-size: 20px; font-weight: 700; cursor: pointer; white-space: nowrap; }
.search-box { display: flex; flex: 1; border: 2px solid #fff; border-radius: 4px; overflow: hidden; background: #fff; }
.search-box input { flex: 1; border: none; outline: none; padding: 8px 14px; font-size: 14px; }
.search-box input::placeholder { color: #ccc; }
.search-btn { background: #E2231A; color: #fff; border: none; padding: 8px 28px; font-size: 14px; cursor: pointer; font-weight: 600; }

.filter-bar { background: #fff; border-bottom: 1px solid #E8E8E8; position: relative; }
.filter-row { display: flex; align-items: center; gap: 8px; max-width: 1200px; margin: 0 auto; padding: 12px 20px; flex-wrap: wrap; }

.filter-item { display: flex; align-items: center; gap: 4px; padding: 6px 14px; font-size: 14px; color: #666; cursor: pointer; background: #F5F5F5; border-radius: 4px; transition: all 0.2s; }
.filter-item:hover { background: #EEE; }
.filter-active { background: #fff; color: #E2231A; border: 1px solid #E2231A; font-weight: 600; }
.filter-arrow { font-size: 10px; color: #999; }
.filter-active .filter-arrow { color: #E2231A; }

.filter-divider { color: #E8E8E8; margin: 0 4px; }

.dropdown-panel { position: absolute; top: 100%; left: 0; right: 0; background: #fff; border-top: 1px solid #E8E8E8; z-index: 100; box-shadow: 0 4px 12px rgba(0,0,0,0.08); animation: dropdownFade 0.18s ease; }
@keyframes dropdownFade { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: translateY(0); } }
.dropdown-content { padding: 10px 20px; }
.dropdown-options { display: flex; flex-wrap: wrap; gap: 8px; }
.dropdown-option { padding: 8px 16px; font-size: 14px; color: #333; cursor: pointer; background: #F5F5F5; border-radius: 4px; transition: all 0.2s; }
.dropdown-option:hover { background: #FFF5F5; color: #E2231A; }
.option-active { background: #E2231A; color: #fff; font-weight: 600; }

.filter-tag { padding: 6px 14px; font-size: 14px; color: #666; cursor: pointer; background: #F5F5F5; border-radius: 4px; transition: all 0.2s; }
.filter-tag:hover { background: #FFF5F5; color: #E2231A; }
.tag-active { background: #fff; color: #E2231A; border: 1px solid #E2231A; font-weight: 600; }

.btn-publish {
  margin-left: auto;
  padding: 6px 18px;
  font-size: 14px;
  font-weight: 600;
  color: #E2231A;
  background: transparent;
  border: 2px solid #E2231A;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}
.btn-publish:hover {
  background: #E2231A;
  color: #fff;
}

.content-area { max-width: 1200px; margin: 0 auto; padding: 12px 20px; }
.goods-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; grid-auto-rows: 1fr; }
.goods-card { background: #fff; border: 1px solid #E8E8E8; cursor: pointer; transition: border-color 0.2s, box-shadow 0.2s; will-change: transform; display: flex; flex-direction: column; min-width: 0; }
.goods-card:hover { border-color: #E2231A; box-shadow: 0 2px 12px rgba(226,35,26,0.15); }
.goods-img { width: 100%; height: 180px; background: #F5F5F5; display: flex; align-items: center; justify-content: center; overflow: hidden; flex-shrink: 0; }
.goods-img img { width: 100%; height: 100%; object-fit: cover; }
.img-placeholder { width: 64px; height: 64px; background: #E2231A; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 28px; font-weight: 700; color: #fff; }
.goods-info { padding: 12px; flex: 1; display: flex; flex-direction: column; min-width: 0; }
.goods-price { line-height: 1; margin-bottom: 8px; }
.goods-price em { font-size: 14px; color: #E2231A; font-style: normal; margin-right: 2px; }
.goods-price span { font-size: 24px; color: #E2231A; font-weight: 700; }
.goods-price i { font-size: 13px; color: #E2231A; font-style: normal; }
.goods-title { font-size: 14px; color: #333; line-height: 1.4; margin-bottom: 8px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.goods-tags { display: flex; flex-wrap: wrap; gap: 4px; margin-bottom: 8px; height: 22px; overflow: hidden; }
.tag-item { padding: 2px 8px; background: #FFF5F5; color: #E2231A; font-size: 12px; border-radius: 2px; }
.tag-item.urgent { background: #FFEBEB; }
.goods-meta { display: flex; align-items: center; gap: 10px; font-size: 12px; color: #999; margin-bottom: 6px; min-height: 18px; }
.goods-store { font-size: 12px; color: #B0B0B0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin-top: auto; }

.empty-state { text-align: center; padding: 60px 0; color: #999; font-size: 14px; }
.load-more { text-align: center; padding: 30px 0; }
.load-more button { padding: 8px 50px; background: #fff; border: 1px solid #DDD; border-radius: 2px; font-size: 14px; color: #666; cursor: pointer; }
.load-more button:hover { border-color: #E2231A; color: #E2231A; }
.load-more button:disabled { color: #ccc; cursor: default; }
.scroll-sentinel { height: 1px; }

@media (max-width: 1024px) { .goods-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 768px) { .goods-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .filter-item { padding: 4px 10px; font-size: 12px; } }
</style>

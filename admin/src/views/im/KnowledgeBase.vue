<template>
  <div>
    <div class="page-header">
      <h2 class="page-title">AI 知识库</h2>
      <div>
        <el-button @click="openImport">批量导入</el-button>
        <el-button type="primary" @click="openNew">+ 新增条目</el-button>
      </div>
    </div>

    <div class="search-bar">
      <el-input v-model="keyword" placeholder="搜索关键词/问题" style="width:240px;" clearable @clear="loadPage(1)" @keyup.enter="loadPage(1)" />
      <el-select v-model="category" placeholder="分类" style="width:150px;" clearable @change="loadPage(1)">
        <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
      </el-select>
      <el-button type="primary" @click="loadPage(1)">搜索</el-button>
    </div>

    <el-table :data="items" border stripe v-loading="loading">
      <el-table-column prop="keywords" label="关键词" width="180" show-overflow-tooltip resizable>
        <template #default="{ row }">
          <el-tag v-for="k in toArray(row.keywords)" :key="k" size="small" style="margin:2px;">{{ k }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="question" label="问题" min-width="200" show-overflow-tooltip  resizable/>
      <el-table-column prop="answer" label="答案" min-width="240" show-overflow-tooltip  resizable/>
      <el-table-column prop="category" label="分类" width="120" resizable>
        <template #default="{ row }">
          <el-tag size="small" type="info">{{ row.category || '-' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="快捷回复" width="200" show-overflow-tooltip resizable>
        <template #default="{ row }">{{ Array.isArray(row.quick_replies) ? row.quick_replies.join('、') : (row.quick_replies || '-') }}</template>
      </el-table-column>
      <el-table-column label="状态" width="80" resizable>
        <template #default="{ row }">
          <el-tag :type="row.is_active === false ? 'info' : 'success'" size="small">{{ row.is_active === false ? '停用' : '启用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right" resizable>
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="del(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新增/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑条目' : '新增条目'" width="600px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="关键词">
          <el-input v-model="form.keywords" placeholder="多个关键词用逗号分隔" />
        </el-form-item>
        <el-form-item label="问题">
          <el-input v-model="form.question" type="textarea" :rows="2" placeholder="匹配问题" />
        </el-form-item>
        <el-form-item label="答案">
          <el-input v-model="form.answer" type="textarea" :rows="4" placeholder="回复内容" />
        </el-form-item>
        <el-form-item label="快捷回复">
          <el-input v-model="form.quick_replies" placeholder="多个回复用逗号分隔" />
        </el-form-item>
        <el-form-item label="分类">
          <el-input v-model="form.category" placeholder="如：课程咨询、价格、约课" />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="form.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="save" :loading="saving">保存</el-button>
      </template>
    </el-dialog>

    <!-- 批量导入弹窗 -->
    <el-dialog v-model="importVisible" title="批量导入" width="600px">
      <p style="color:#909399;margin-bottom:12px;font-size:13px;">粘贴 JSON 数组，每项包含 keywords / question / answer / category 等字段</p>
      <el-input v-model="importText" type="textarea" :rows="12" placeholder='[{"keywords":"价格","question":"怎么收费","answer":"请咨询客服","category":"价格"}]' />
      <template #footer>
        <el-button @click="importVisible = false">取消</el-button>
        <el-button type="primary" @click="doImport" :loading="importing">导入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import request from '@/api/im'
import { ElMessage, ElMessageBox } from 'element-plus'

const items = ref<any[]>([])
const loading = ref(false)
const keyword = ref('')
const category = ref('')
const categories = ref<string[]>([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const dialogVisible = ref(false)
const editingId = ref<string | null>(null)
const saving = ref(false)
const form = reactive({
  keywords: '',
  question: '',
  answer: '',
  quick_replies: '',
  category: '',
  is_active: true,
})

const importVisible = ref(false)
const importText = ref('')
const importing = ref(false)

function toArray(v: any): string[] {
  if (Array.isArray(v)) return v
  if (typeof v === 'string') return v.split(/[,，]/).map((s) => s.trim()).filter(Boolean)
  return []
}

async function loadPage(p: number) {
  page.value = p
  loading.value = true
  try {
    const res: any = await request.get('/api/im/ai/knowledge/', {
      params: { page: p, page_size: pageSize.value, keyword: keyword.value, category: category.value },
    })
    items.value = res.results || res.items || []
    total.value = res.total || res.count || 0
    // 收集分类
    const set = new Set<string>()
    items.value.forEach((i) => { if (i.category) set.add(i.category) })
    categories.value = Array.from(set)
  } catch { }
  loading.value = false
}

function openNew() {
  editingId.value = null
  Object.assign(form, { keywords: '', question: '', answer: '', quick_replies: '', category: '', is_active: true })
  dialogVisible.value = true
}
function openEdit(row: any) {
  editingId.value = row.id
  Object.assign(form, {
    keywords: row.keywords ? row.keywords.join(', ') : '',
    question: row.question || '',
    answer: row.answer || '',
    quick_replies: row.quick_replies ? row.quick_replies.join(', ') : '',
    category: row.category || '',
    is_active: row.is_active !== false,
  })
  dialogVisible.value = true
}

async function save() {
  if (!form.question && !form.keywords) { ElMessage.warning('请填写关键词或问题'); return }
  saving.value = true
  const payload: any = {
    keywords: form.keywords.split(/[,，]/).map((s) => s.trim()).filter(Boolean),
    question: form.question,
    answer: form.answer,
    quick_replies: form.quick_replies.split(/[,，]/).map((s) => s.trim()).filter(Boolean),
    category: form.category,
    is_active: form.is_active,
  }
  try {
    if (editingId.value) {
      await request.put(`/api/im/ai/knowledge/${editingId.value}/`, payload)
      ElMessage.success('已更新')
    } else {
      await request.post('/api/im/ai/knowledge/', payload)
      ElMessage.success('已新增')
    }
    dialogVisible.value = false
    loadPage(page.value)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '保存失败')
  }
  saving.value = false
}

async function del(row: any) {
  try {
    await ElMessageBox.confirm('确认删除该知识条目？', '删除', { type: 'warning' })
    await request.delete(`/api/im/ai/knowledge/${row.id}/`)
    ElMessage.success('已删除')
    loadPage(page.value)
  } catch { }
}

function openImport() {
  importText.value = ''
  importVisible.value = true
}
async function doImport() {
  let data: any
  try {
    data = JSON.parse(importText.value)
    if (!Array.isArray(data)) throw new Error()
  } catch {
    ElMessage.error('JSON 格式错误，请输入有效的数组')
    return
  }
  importing.value = true
  try {
    const res: any = await request.post('/api/im/ai/knowledge/import/', data)
    ElMessage.success(`导入完成，成功 ${res.created ?? data.length} 条`)
    importVisible.value = false
    loadPage(1)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '导入失败')
  }
  importing.value = false
}

onMounted(() => loadPage())
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.page-title { font-size: 20px; font-weight: 600; color: #1A1A2E; margin: 0; }
.search-bar { display: flex; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.pagination { display: flex; justify-content: flex-end; margin-top: 16px; }
</style>

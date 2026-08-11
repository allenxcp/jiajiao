<template>
  <div>
    <div class="page-header">
      <h2 class="page-title">敏感词管理</h2>
      <el-button type="primary" @click="openNew">+ 新增敏感词</el-button>
    </div>

    <div class="search-bar">
      <el-input v-model="keyword" placeholder="搜索敏感词" style="width:220px;" clearable @clear="loadPage(1)" @keyup.enter="loadPage(1)" />
      <el-select v-model="category" placeholder="分类" style="width:150px;" clearable @change="loadPage(1)">
        <el-option label="政治" value="politics" />
        <el-option label="色情" value="porn" />
        <el-option label="广告" value="ad" />
        <el-option label="辱骂" value="abuse" />
        <el-option label="其他" value="other" />
      </el-select>
      <el-button type="primary" @click="loadPage(1)">搜索</el-button>
    </div>

    <el-table :data="words" border stripe v-loading="loading">
      <el-table-column prop="word" label="敏感词" min-width="180"  resizable/>
      <el-table-column prop="category" label="分类" width="120" resizable>
        <template #default="{ row }">
          <el-tag size="small" type="info">{{ categoryLabel(row.category) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90" resizable>
        <template #default="{ row }">
          <el-tag :type="row.is_active === false ? 'info' : 'success'" size="small">{{ row.is_active === false ? '停用' : '启用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="170" resizable>
        <template #default="{ row }">{{ fmt(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right" resizable>
        <template #default="{ row }">
          <el-button size="small" @click="toggle(row)">{{ row.is_active === false ? '启用' : '停用' }}</el-button>
          <el-button size="small" type="danger" @click="del(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        layout="total, prev, pager, next, sizes"
        :page-sizes="[20, 50, 100]"
        @current-change="loadPage"
        @size-change="() => loadPage(1)"
      />
    </div>

    <!-- 新增弹窗 -->
    <el-dialog v-model="dialogVisible" title="新增敏感词" width="480px">
      <el-form :model="form" label-width="70px">
        <el-form-item label="敏感词">
          <el-input v-model="form.word" placeholder="输入敏感词，多个可用换行" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="form.category" style="width:100%;">
            <el-option label="政治" value="politics" />
            <el-option label="色情" value="porn" />
            <el-option label="广告" value="ad" />
            <el-option label="辱骂" value="abuse" />
            <el-option label="其他" value="other" />
          </el-select>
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
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import request from '@/api/im'
import { ElMessage, ElMessageBox } from 'element-plus'

const words = ref<any[]>([])
const loading = ref(false)
const keyword = ref('')
const category = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const dialogVisible = ref(false)
const saving = ref(false)
const form = reactive({ word: '', category: 'other', is_active: true })

function categoryLabel(c: string) {
  return ({ politics: '政治', porn: '色情', ad: '广告', abuse: '辱骂', other: '其他' } as any)[c] || c
}
function fmt(t: string) {
  return t ? t.replace('T', ' ').substring(0, 19) : '-'
}

async function loadPage(p: number) {
  page.value = p
  loading.value = true
  try {
    const res: any = await request.get('/api/im/admin/sensitive-words/', {
      params: { page: p, page_size: pageSize.value, keyword: keyword.value, category: category.value },
    })
    words.value = res.results || res.items || []
    total.value = res.total || res.count || 0
  } catch { }
  loading.value = false
}

function openNew() {
  Object.assign(form, { word: '', category: 'other', is_active: true })
  dialogVisible.value = true
}

async function save() {
  if (!form.word.trim()) { ElMessage.warning('请输入敏感词'); return }
  saving.value = true
  // 支持换行批量录入
  const list = form.word.split(/\n/).map((s) => s.trim()).filter(Boolean)
  try {
    await request.post('/api/im/admin/sensitive-words/', { word: list.join('\n'), category: form.category, is_active: form.is_active })
    ElMessage.success('已新增')
    dialogVisible.value = false
    loadPage(page.value)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '新增失败')
  }
  saving.value = false
}

async function toggle(row: any) {
  try {
    await request.put(`/api/im/admin/sensitive-words/${row.id}/`, { is_active: row.is_active === false })
    row.is_active = row.is_active === false
    ElMessage.success(row.is_active ? '已启用' : '已停用')
  } catch { }
}

async function del(row: any) {
  try {
    await ElMessageBox.confirm(`确认删除敏感词「${row.word}」？`, '删除', { type: 'warning' })
    await request.delete(`/api/im/admin/sensitive-words/${row.id}/`)
    ElMessage.success('已删除')
    loadPage(page.value)
  } catch { }
}

onMounted(() => loadPage(1))
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.page-title { font-size: 20px; font-weight: 600; color: #1A1A2E; margin: 0; }
.search-bar { display: flex; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.pagination { display: flex; justify-content: flex-end; margin-top: 16px; }
</style>

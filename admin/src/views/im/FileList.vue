<template>
  <div>
    <h2 class="page-title">文件管理</h2>

    <div class="search-bar">
      <el-select v-model="type" placeholder="文件类型" style="width:150px;" clearable @change="loadPage(1)">
        <el-option label="图片" value="image" />
        <el-option label="文件" value="file" />
        <el-option label="语音" value="audio" />
        <el-option label="视频" value="video" />
      </el-select>
      <el-input v-model="keyword" placeholder="搜索文件名" style="width:220px;" clearable @clear="loadPage(1)" @keyup.enter="loadPage(1)" />
      <el-button type="primary" @click="loadPage(1)">搜索</el-button>
    </div>

    <el-table :data="files" border stripe v-loading="loading">
      <el-table-column label="预览" width="90" resizable>
        <template #default="{ row }">
          <div class="preview-item" @click="preview(row)">
            <el-image v-if="row.type === 'image'" :src="row.url" fit="cover" style="width:50px;height:50px;border-radius:6px;" hide-on-click-modal />
            <video v-else-if="row.type === 'video'" :src="row.url" style="width:50px;height:50px;border-radius:6px;object-fit:cover;cursor:pointer;" />
            <div v-else style="width:50px;height:50px;border-radius:6px;background:#f0f2f5;display:flex;align-items:center;justify-content:center;">
              <el-icon :size="28" color="#909399"><Document /></el-icon>
            </div>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="name" label="文件名" min-width="200" show-overflow-tooltip  resizable/>
      <el-table-column prop="type" label="类型" width="90" resizable>
        <template #default="{ row }">
          <el-tag size="small">{{ typeLabel(row.type) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="大小" width="100" resizable>
        <template #default="{ row }">{{ formatSize(row.size) }}</template>
      </el-table-column>
      <el-table-column label="修改时间" width="170" resizable>
        <template #default="{ row }">{{ fmt(row.modified_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right" resizable>
        <template #default="{ row }">
          <el-button size="small" @click="preview(row)">查看</el-button>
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
        :page-sizes="[10, 20, 50]"
        @current-change="loadPage"
        @size-change="() => loadPage(1)"
      />
    </div>

    <!-- 文件预览弹窗 -->
    <el-dialog v-model="previewVisible" :title="previewName" width="80%" top="5vh">
      <div style="text-align:center;">
        <img v-if="previewType === 'image'" :src="previewUrl" style="max-width:100%;max-height:70vh;" />
        <video v-else-if="previewType === 'video'" :src="previewUrl" controls style="max-width:100%;max-height:70vh;" />
        <div v-else-if="previewType === 'audio'" style="padding:40px 0;">
          <el-icon :size="64" color="#409EFF"><Microphone /></el-icon>
          <audio :src="previewUrl" controls style="margin-top:16px;" />
        </div>
        <div v-else style="padding:40px 0;">
          <el-icon :size="64" color="#909399"><Document /></el-icon>
          <p style="margin:16px 0;color:#606266;">此文件类型不支持在线预览</p>
          <el-button type="primary" @click="downloadFile(previewUrl)">下载文件</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import request from '@/api/im'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Document, Microphone } from '@element-plus/icons-vue'

const files = ref<any[]>([])
const loading = ref(false)
const type = ref('')
const keyword = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const previewVisible = ref(false)
const previewUrl = ref('')
const previewName = ref('')
const previewType = ref('')

function typeLabel(t: string) {
  return ({ image: '图片', file: '文件', audio: '语音', video: '视频' } as any)[t] || t
}
function fmt(t: string) {
  return t ? t.replace('T', ' ').substring(0, 19) : '-'
}
function formatSize(size: number) {
  if (!size && size !== 0) return '-'
  if (size < 1024) return `${size} B`
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`
  return `${(size / 1024 / 1024).toFixed(2)} MB`
}

async function loadPage(p: number) {
  page.value = p
  loading.value = true
  try {
    const res: any = await request.get('/api/im/admin/files/', {
      params: { page: p, page_size: pageSize.value, type: type.value, keyword: keyword.value },
    })
    files.value = res.results || []
    total.value = res.total || 0
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') {
      ElMessage.error(e?.response?.data?.message || '操作失败')
    }
  }
  loading.value = false
}

function preview(row: any) {
  previewUrl.value = row.url
  previewName.value = row.name || '文件预览'
  previewType.value = row.type
  previewVisible.value = true
}

function downloadFile(url: string) {
  const a = document.createElement('a')
  a.href = url
  a.download = ''
  a.click()
}

async function del(row: any) {
  try {
    await ElMessageBox.confirm(`确认删除文件「${row.name || row.file_id}」？`, '删除文件', { type: 'warning' })
    await request.delete(`/api/im/admin/files/${row.file_id}/`)
    ElMessage.success('文件已删除')
    loadPage(page.value)
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') {
      ElMessage.error(e?.response?.data?.message || '操作失败')
    }
  }
}

onMounted(() => loadPage(1))
</script>

<style scoped>
.page-title { font-size: 20px; font-weight: 600; color: #1A1A2E; margin-bottom: 16px; }
.search-bar { display: flex; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.pagination { display: flex; justify-content: flex-end; margin-top: 16px; }
.preview-item { display: inline-block; cursor: pointer; transition: transform 0.2s; }
.preview-item:hover { transform: scale(1.05); }
</style>

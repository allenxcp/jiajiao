<template>
  <div>
    <h2 style="margin-bottom:16px;">系统备份与升级</h2>

    <el-card shadow="never" style="margin-bottom:16px;">
      <template #header><span style="font-weight:600;">数据库操作</span></template>
      <div style="display:flex;gap:12px;flex-wrap:wrap;">
        <el-button type="primary" :loading="creating" @click="createBackup">
          <el-icon><Plus /></el-icon> 立即备份
        </el-button>
        <el-button type="success" :loading="upgrading" @click="runUpgrade">
          <el-icon><TopRight /></el-icon> 执行升级 (migrate)
        </el-button>
      </div>
      <el-alert
        v-if="lastNotice"
        :title="lastNotice"
        type="success"
        :closable="true"
        style="margin-top:12px;"
        @close="lastNotice = ''"
      />
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span style="font-weight:600;">备份列表</span>
          <el-upload
            :action="uploadAction"
            :headers="uploadHeaders"
            accept=".zip"
            :show-file-list="false"
            :before-upload="beforeUpload"
            :on-success="handleUploadSuccess"
            :on-error="handleUploadError"
          >
            <el-button size="small" type="info">
              <el-icon><Upload /></el-icon> 上传备份
            </el-button>
          </el-upload>
        </div>
      </template>
      <el-table :data="backups" border stripe v-loading="loading">
        <el-table-column type="index" label="序号" width="60" resizable />
        <el-table-column prop="name" label="文件名" show-overflow-tooltip resizable />
        <el-table-column label="大小" width="120" resizable>
          <template #default="{ row }">{{ formatSize(row.size) }}</template>
        </el-table-column>
        <el-table-column prop="source" label="来源" width="130" resizable />
        <el-table-column label="创建时间" width="170" resizable>
          <template #default="{ row }">{{ row.created_at?.replace('T',' ')?.substring(0,19) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="270" resizable>
          <template #default="{ row }">
            <el-button size="small" @click="downloadBackup(row.name)">下载</el-button>
            <el-button size="small" @click="openRename(row.name)">重命名</el-button>
            <el-button size="small" type="warning" @click="restoreBackup(row.name)">恢复</el-button>
            <el-button size="small" type="danger" @click="deleteBackup(row.name)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 备份结果 -->
    <el-dialog v-model="backupVisible" title="备份结果" width="600px">
      <el-alert
        :type="backupResult?.success ? 'success' : 'error'"
        :title="backupResult?.success ? '备份成功' : '备份失败'"
        style="margin-bottom:12px;"
      />
      <el-input v-model="backupOutput" type="textarea" :rows="10" readonly />
      <template #footer>
        <el-button @click="backupVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 重命名弹窗 -->
    <el-dialog v-model="renameVisible" title="重命名备份" width="400px">
      <el-form @submit.prevent="confirmRename">
        <el-form-item label="新文件名">
          <el-input v-model="renameValue" placeholder="请输入新文件名" clearable />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="renameVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmRename">确认</el-button>
      </template>
    </el-dialog>

    <!-- 升级结果 -->
    <el-dialog v-model="upgradeVisible" title="升级结果" width="600px">
      <el-alert
        :type="upgradeResult?.returncode === 0 ? 'success' : 'error'"
        :title="upgradeResult?.returncode === 0 ? '升级成功' : '升级失败'"
        style="margin-bottom:12px;"
      />
      <el-input v-model="upgradeOutput" type="textarea" :rows="10" readonly />
      <template #footer>
        <el-button @click="upgradeVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, TopRight, Upload } from '@element-plus/icons-vue'
import request from '@/api/request'

const backups = ref<any[]>([])
const loading = ref(false)
const creating = ref(false)
const upgrading = ref(false)
const backupVisible = ref(false)
const backupResult = ref<any>(null)
const backupOutput = ref('')
const renameVisible = ref(false)
const renameTarget = ref('')
const renameValue = ref('')
const upgradeVisible = ref(false)
const upgradeResult = ref<any>(null)
const upgradeOutput = ref('')
const lastNotice = ref('')

const uploadAction = `${request.defaults.baseURL}/admin/backups/upload/`
const uploadHeaders = {
  Authorization: `Bearer ${localStorage.getItem('admin_token') || ''}`,
}

function getErrorMessage(err: any) {
  return err?.response?.data?.message || err?.message || '请求失败'
}

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(2)} KB`
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`
}

async function loadBackups() {
  loading.value = true
  try {
    const res: any = await request.get('/admin/backups/')
    backups.value = res.items || []
  } catch (err: any) {
    ElMessage.error(`加载备份列表失败：${getErrorMessage(err)}`)
  }
  loading.value = false
}

async function createBackup() {
  creating.value = true
  try {
    const res: any = await request.post('/admin/backups/create/')
    ElMessage.success('备份成功')
    lastNotice.value = `已创建备份：${res.name}`
    backupResult.value = { success: true, ...res }
    backupOutput.value = [
      '✅ 备份成功',
      `文件名：${res.name}`,
      `源数据库：${res.source_db}`,
      `源大小：${formatSize(res.source_size)}`,
      `备份大小：${formatSize(res.size)}`,
      `耗时：${res.duration_ms}ms`,
      `创建时间：${res.created_at?.replace('T', ' ')?.substring(0, 19)}`,
    ].join('\n')
    backupVisible.value = true
    loadBackups()
  } catch (err: any) {
    const msg = getErrorMessage(err)
    ElMessage.error(`备份失败：${msg}`)
    backupResult.value = { success: false }
    backupOutput.value = `❌ 备份失败\n${msg}`
    backupVisible.value = true
  }
  creating.value = false
}

async function downloadBackup(name: string) {
  const token = localStorage.getItem('admin_token') || ''
  const url = `${request.defaults.baseURL}/admin/backups/${encodeURIComponent(name)}/download/`
  try {
    const res = await fetch(url, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!res.ok) throw new Error('下载失败')
    const blob = await res.blob()
    const blobUrl = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = blobUrl
    a.download = `${name.replace(/\.sqlite3$/i, '')}.zip`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(blobUrl)
  } catch {
    ElMessage.error('下载失败')
  }
}

async function restoreBackup(name: string) {
  try {
    await ElMessageBox.confirm(
      `确定要用 ${name} 恢复数据库吗？当前数据库会先被自动备份。`,
      '恢复确认',
      { confirmButtonText: '确认恢复', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }
  loading.value = true
  try {
    const res: any = await request.post(`/admin/backups/${encodeURIComponent(name)}/restore/`)
    ElMessage.success('恢复成功')
    lastNotice.value = [
      `✅ 已从 ${res.restored_from} 恢复数据库`,
      `自动备份：${res.auto_backup}`,
      `耗时：${res.duration_ms}ms`,
      res.restarted ? '后端服务已自动重启' : res.notice,
    ].join('；')
    loadBackups()
  } catch (err: any) {
    ElMessage.error(`恢复失败：${getErrorMessage(err)}`)
  }
  loading.value = false
}

async function deleteBackup(name: string) {
  try {
    await ElMessageBox.confirm(`确定删除 ${name} 吗？`, '删除确认', { type: 'warning' })
  } catch {
    return
  }
  try {
    const res: any = await request.post(`/admin/backups/${encodeURIComponent(name)}/delete/`)
    ElMessage.success(`删除成功：${res.deleted}`)
    loadBackups()
  } catch (err: any) {
    ElMessage.error(`删除失败：${getErrorMessage(err)}`)
  }
}

function beforeUpload(file: any) {
  const isZip = file.name.toLowerCase().endsWith('.zip')
  if (!isZip) {
    ElMessage.error('请上传由本系统导出的 .zip 备份包')
    return false
  }
  return true
}

function handleUploadSuccess(res: any) {
  const data = res?.data || res || {}
  ElMessage.success(`上传成功：${data.name || ''}`)
  lastNotice.value = `已上传备份：${data.name || ''}（${formatSize(data.size)}）`
  loadBackups()
}

function handleUploadError(err: any) {
  let msg = '上传失败'
  try {
    const data = JSON.parse(err.message)
    msg = data.message || data.data?.message || msg
  } catch {
    msg = err.message || msg
  }
  ElMessage.error(`上传失败：${msg}`)
}

function openRename(name: string) {
  renameTarget.value = name
  renameValue.value = name
  renameVisible.value = true
}

async function confirmRename() {
  if (!renameValue.value.trim()) {
    ElMessage.warning('新文件名不能为空')
    return
  }
  try {
    const res: any = await request.post(`/admin/backups/${encodeURIComponent(renameTarget.value)}/rename/`, {
      new_name: renameValue.value.trim(),
    })
    ElMessage.success(`重命名成功：${res.old_name} -> ${res.new_name}`)
    renameVisible.value = false
    loadBackups()
  } catch (err: any) {
    ElMessage.error(`重命名失败：${getErrorMessage(err)}`)
  }
}

function cleanStderr(stderr: string) {
  if (!stderr) return ''
  return stderr
    .split('\n')
    .filter(line =>
      line.trim() &&
      !line.includes('selector_events Using selector') &&
      !line.includes('rest_framework_simplejwt') &&
      !line.includes('pkg_resources is deprecated') &&
      !line.includes('setuptools.pypa.io')
    )
    .join('\n')
}

async function runUpgrade() {
  try {
    await ElMessageBox.confirm('确定执行数据库升级（migrate）吗？', '升级确认', { type: 'warning' })
  } catch {
    return
  }
  upgrading.value = true
  try {
    const res: any = await request.post('/admin/upgrade/')
    upgradeResult.value = res
    const isSuccess = res.returncode === 0
    const cleanErr = cleanStderr(res.stderr || '')
    upgradeOutput.value = [
      isSuccess ? '✅ 升级成功' : '❌ 升级失败',
      `return code: ${res.returncode}`,
      '',
      'stdout:',
      res.stdout || '(无输出)',
      ...(cleanErr ? ['', 'stderr:', cleanErr] : []),
    ].join('\n')
    upgradeVisible.value = true
  } catch (err: any) {
    ElMessage.error(`升级请求失败：${getErrorMessage(err)}`)
  }
  upgrading.value = false
}

onMounted(() => loadBackups())
</script>

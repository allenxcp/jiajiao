<template>
  <div>
    <h2 class="page-title">系统配置</h2>

    <el-card shadow="never" v-loading="loading">
      <el-form :model="config" label-width="160px" style="max-width:640px;">
        <el-divider content-position="left">基础配置</el-divider>
        <el-form-item label="AI 自动接待">
          <el-switch v-model="config.ai_auto_reply" />
          <span class="form-hint">开启后 AI 将自动接待新会话</span>
        </el-form-item>
        <el-form-item label="AI 接待超时(秒)">
          <el-input-number v-model="config.ai_timeout" :min="0" :max="3600" />
        </el-form-item>
        <el-form-item label="转人工关键词">
          <el-input v-model="config.transfer_keywords" placeholder="多个关键词用逗号分隔" />
        </el-form-item>

        <el-divider content-position="left">消息配置</el-divider>
        <el-form-item label="单条消息最大长度">
          <el-input-number v-model="config.max_message_length" :min="100" :max="10000" />
        </el-form-item>
        <el-form-item label="消息发送频率(条/分)">
          <el-input-number v-model="config.message_rate_limit" :min="1" :max="1000" />
        </el-form-item>
        <el-form-item label="文件最大大小(MB)">
          <el-input-number v-model="config.max_file_size" :min="1" :max="500" />
        </el-form-item>

        <el-divider content-position="left">其他</el-divider>
        <el-form-item label="系统公告">
          <el-input v-model="config.system_notice" type="textarea" :rows="3" placeholder="全局系统公告" />
        </el-form-item>
      </el-form>

      <div style="margin-top:16px;">
        <el-button type="primary" @click="save" :loading="saving">保存配置</el-button>
        <el-button @click="load">重置</el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import request from '@/api/im'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const saving = ref(false)
const config = reactive<any>({
  ai_auto_reply: true,
  ai_timeout: 30,
  transfer_keywords: '',
  max_message_length: 2000,
  message_rate_limit: 60,
  max_file_size: 50,
  system_notice: '',
})

function convertValue(v: any, currentVal: any) {
  if (typeof currentVal === 'boolean') {
    return v === true || v === 'true' || v === 'True' || v === '1'
  }
  if (typeof currentVal === 'number') {
    return Number(v) || 0
  }
  return v ?? ''
}

async function load() {
  loading.value = true
  try {
    const res: any = await request.get('/api/im/admin/config/')
    const list = res.results || res.items || []
    if (Array.isArray(list) && list.length) {
      list.forEach((item: any) => {
        if (item.config_key !== undefined && config[item.config_key] !== undefined) {
          config[item.config_key] = convertValue(item.config_value, config[item.config_key])
        }
      })
    } else {
      Object.keys(config).forEach((k) => {
        if (res[k] !== undefined) config[k] = res[k]
      })
    }
  } catch { }
  loading.value = false
}

async function save() {
  saving.value = true
  try {
    const configs = Object.keys(config).map((k) => ({
      config_key: k,
      config_value: String(config[k]),
    }))
    await request.put('/api/im/admin/config/', { configs })
    ElMessage.success('配置已保存')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '保存失败')
  }
  saving.value = false
}

onMounted(() => load())
</script>

<style scoped>
.page-title { font-size: 20px; font-weight: 600; color: #1A1A2E; margin-bottom: 16px; }
.form-hint { margin-left: 12px; color: #909399; font-size: 12px; }
</style>

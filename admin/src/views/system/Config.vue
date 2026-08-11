<template>
  <div>
    <h2 style="margin-bottom:16px;">系统配置</h2>

    <el-tabs v-model="tab">
      <el-tab-pane label="业务配置" name="biz" />
      <el-tab-pane label="短信配置" name="sms" />
      <el-tab-pane v-for="page in pageConfigs" :key="page.key" :label="page.label" :name="page.key" />
      <el-tab-pane label="账号设置" name="account" />
    </el-tabs>

    <template v-if="tab === 'biz'">
      <el-form label-width="120px" style="max-width:500px;">
        <el-form-item label="佣金比例(%)">
          <el-input-number v-model="commission_rate" :min="0" :max="50" />
        </el-form-item>
        <el-form-item label="最低价格(元)">
          <el-input-number v-model="min_price" :min="10" :max="1000" />
        </el-form-item>
      </el-form>
    </template>

    <template v-if="tab === 'sms'">
      <el-form label-width="160px" style="max-width:600px;">
        <el-form-item label="AccessKey ID">
          <el-input v-model="smsConfig.access_key_id" placeholder="LTAIxxxxxxxxxxxx" />
        </el-form-item>
        <el-form-item label="AccessKey Secret">
          <el-input v-model="smsConfig.access_key_secret" type="password" show-password placeholder="请输入阿里云 AccessKey Secret" />
        </el-form-item>
        <el-form-item label="短信签名">
          <el-input v-model="smsConfig.sign_name" placeholder="速通互联验证码" />
        </el-form-item>
        <el-form-item label="短信模板 Code">
          <el-input v-model="smsConfig.template_code" placeholder="100001" />
        </el-form-item>
        <el-form-item label="Endpoint">
          <el-input v-model="smsConfig.endpoint" placeholder="dypnsapi.aliyuncs.com" />
          <div style="color:#909399;font-size:12px;">默认：dypnsapi.aliyuncs.com</div>
        </el-form-item>
      </el-form>
    </template>

    <template v-for="page in pageConfigs" :key="'content-' + page.key">
      <el-form v-if="tab === page.key" label-width="120px" style="max-width:900px;">
        <el-form-item label="页面标题">
          <el-input v-model="page.title" :placeholder="page.label + '标题'" />
        </el-form-item>
        <el-form-item label="页面内容">
          <div class="quill-wrapper">
            <QuillEditor
              v-model:content="page.content"
              content-type="html"
              theme="snow"
              :toolbar="toolbarOptions"
              @update:image="imageHandler"
            />
          </div>
        </el-form-item>
      </el-form>
    </template>

    <template v-if="tab === 'account'">
      <el-card class="profile-card">
        <template #header><span>管理员信息</span></template>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="用户名">{{ profile.username }}</el-descriptions-item>
          <el-descriptions-item label="角色">超级管理员</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ profile.date_joined }}</el-descriptions-item>
          <el-descriptions-item label="账号ID">{{ profile.id }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <el-card class="password-card" style="margin-top:20px;">
        <template #header><span>修改密码</span></template>
        <el-form :model="pwdForm" :rules="pwdRules" ref="pwdFormRef" label-width="100px" style="max-width:480px">
          <el-form-item label="原密码" prop="old_password">
            <el-input v-model="pwdForm.old_password" type="password" show-password placeholder="请输入原密码" />
          </el-form-item>
          <el-form-item label="新密码" prop="new_password">
            <el-input v-model="pwdForm.new_password" type="password" show-password placeholder="至少6位" />
          </el-form-item>
          <el-form-item label="确认密码" prop="confirm_password">
            <el-input v-model="pwdForm.confirm_password" type="password" show-password placeholder="再次输入新密码" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="pwdLoading" @click="handleChangePassword">确认修改</el-button>
          </el-form-item>
        </el-form>
      </el-card>
    </template>

    <div v-if="tab !== 'account'" style="margin-top:16px;">
      <el-button type="primary" @click="save" :loading="saving">保存配置</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import request from '@/api/request'
import { ElMessage } from 'element-plus'
import { QuillEditor } from '@vueup/vue-quill'
import '@vueup/vue-quill/dist/vue-quill.snow.css'

const toolbarOptions = [
  ['bold', 'italic', 'underline', 'strike'],
  ['blockquote', 'code-block'],
  [{ 'header': 1 }, { 'header': 2 }],
  [{ 'list': 'ordered' }, { 'list': 'bullet' }],
  [{ 'indent': '-1' }, { 'indent': '+1' }],
  [{ 'color': [] }, { 'background': [] }],
  [{ 'align': [] }],
  ['link', 'image'],
  ['clean']
]

const imageHandler = (image: any) => {
  const input = document.createElement('input')
  input.setAttribute('type', 'file')
  input.setAttribute('accept', 'image/*')
  input.click()
  input.onchange = async () => {
    const file = input.files?.[0]
    if (!file) return
    const formData = new FormData()
    formData.append('image', file)
    try {
      const res: any = await request.post('/admin/upload/image/', formData, { headers: { 'Content-Type': 'multipart/form-data' } })
      const range = window.getSelection()?.getRangeAt(0)
      if (range) {
        const img = document.createElement('img')
        img.src = res.url
        img.style.maxWidth = '100%'
        range.insertNode(img)
        range.collapse(false)
      }
    } catch {
      ElMessage.error('图片上传失败')
    }
  }
}

interface PageConfig {
  key: string
  label: string
  title: string
  content: string
}

const tab = ref('biz')
const saving = ref(false)
const commission_rate = ref(10)
const min_price = ref(50)

const smsConfig = reactive({
  access_key_id: '',
  access_key_secret: '',
  sign_name: '',
  template_code: '',
  endpoint: 'dypnsapi.aliyuncs.com',
})

const pageConfigs = ref<PageConfig[]>([
  { key: 'guide', label: '使用指南', title: '', content: '' },
  { key: 'faq', label: '常见问题', title: '', content: '' },
  { key: 'contact', label: '联系客服', title: '', content: '' },
  { key: 'about', label: '平台介绍', title: '', content: '' },
  { key: 'partner', label: '合作伙伴', title: '', content: '' },
  { key: 'careers', label: '加入我们', title: '', content: '' },
])

// ============ 账号设置 ============
const pwdFormRef = ref()
const pwdLoading = ref(false)
const profileLoaded = ref(false)
const profile = reactive({ id: '', username: '', date_joined: '' })
const pwdForm = reactive({ old_password: '', new_password: '', confirm_password: '' })

const validateConfirm = (_rule: any, value: string, callback: any) => {
  if (value !== pwdForm.new_password) callback(new Error('两次输入的密码不一致'))
  else callback()
}

const pwdRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '至少6位', trigger: 'blur' },
  ],
  confirm_password: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' },
  ],
}

async function loadProfile() {
  if (profileLoaded.value) return
  try {
    const res: any = await request.get('/admin/profile/')
    Object.assign(profile, res)
    profileLoaded.value = true
  } catch { }
}

watch(() => tab.value, (val) => {
  if (val === 'account') loadProfile()
})

async function handleChangePassword() {
  const valid = await pwdFormRef.value.validate().catch(() => false)
  if (!valid) return
  pwdLoading.value = true
  try {
    await request.post('/admin/password/', {
      old_password: pwdForm.old_password,
      new_password: pwdForm.new_password,
    })
    ElMessage.success('密码修改成功，请重新登录')
    localStorage.removeItem('admin_token')
    setTimeout(() => window.location.href = '/login', 1500)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '修改失败')
  } finally {
    pwdLoading.value = false
  }
}

onMounted(async () => {
  try {
    const res = await request.get('/admin/config/')
    commission_rate.value = res.commission_rate || 10
    min_price.value = res.min_price || 50

    pageConfigs.value.forEach(page => {
      page.title = res[`page_${page.key}_title`] || ''
      page.content = res[`page_${page.key}_content`] || ''
    })

    smsConfig.access_key_id = res.sms_access_key_id || ''
    smsConfig.access_key_secret = res.sms_access_key_secret || ''
    smsConfig.sign_name = res.sms_sign_name || ''
    smsConfig.template_code = res.sms_template_code || ''
    smsConfig.endpoint = res.sms_endpoint || 'dypnsapi.aliyuncs.com'
  } catch { }
})

async function save() {
  saving.value = true
  try {
    const data: any = {
      commission_rate: commission_rate.value,
      min_price: min_price.value,
    }

    pageConfigs.value.forEach(page => {
      data[`page_${page.key}_title`] = page.title
      data[`page_${page.key}_content`] = page.content
    })

    data.sms_access_key_id = smsConfig.access_key_id
    data.sms_access_key_secret = smsConfig.access_key_secret
    data.sms_sign_name = smsConfig.sign_name
    data.sms_template_code = smsConfig.template_code
    data.sms_endpoint = smsConfig.endpoint

    await request.put('/admin/config/', data)
    ElMessage.success('配置已保存')
  } catch { ElMessage.error('保存失败') }
  saving.value = false
}
</script>

<style>
.quill-wrapper {
  height: 360px;
  border: 1px solid #ccc;
  border-radius: 4px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.quill-wrapper .ql-toolbar {
  border: none;
  border-bottom: 1px solid #ccc;
  flex-shrink: 0;
}

.quill-wrapper .ql-container {
  flex: 1;
  border: none;
  overflow-y: auto;
}

.quill-wrapper .ql-editor {
  min-height: 200px;
  font-size: 14px;
  line-height: 1.6;
}

.quill-wrapper .ql-editor img {
  max-width: 100%;
  height: auto;
}
</style>

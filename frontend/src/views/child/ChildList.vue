<template>
  <div class="page-container">
    <h2>我的孩子</h2>
    <el-button type="primary" @click="openAdd" style="margin-bottom:16px;">+ 添加孩子</el-button>
    <el-row :gutter="16">
      <el-col :span="8" v-for="child in children" :key="child.id">
        <el-card shadow="hover" style="margin-bottom:16px;">
          <div style="font-size:18px;font-weight:600;margin-bottom:8px;">{{ child.name }}</div>
          <p style="color:#666;">年级：{{ child.grade }}</p>
          <p style="color:#666;">学校：{{ child.school || '未填写' }}</p>
          <p style="color:#666;">年龄：{{ child.age }}岁</p>
          <div style="margin-top:12px;">
            <el-button size="small" @click="edit(child)">编辑</el-button>
            <el-button size="small" type="danger" @click="del(child)">删除</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>
    <p v-if="!children.length" style="color:#999;text-align:center;padding:60px;">还没有添加孩子信息</p>

    <el-dialog v-model="dialogVisible" :title="editingId?'编辑孩子':'添加孩子'" width="450px">
      <el-form label-width="60px">
        <el-form-item label="姓名"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="年龄"><el-input-number v-model="form.age" :min="1" :max="25" /></el-form-item>
        <el-form-item label="年级"><el-input v-model="form.grade" placeholder="如：初一" /></el-form-item>
        <el-form-item label="学校"><el-input v-model="form.school" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import request from '@/api/request'
import { ElMessage, ElMessageBox } from 'element-plus'
const children = ref<any[]>([])
const dialogVisible = ref(false)
const editingId = ref<number|null>(null)
const form = reactive({ name: '', age: 8, grade: '', school: '' })

async function loadData() {
  try { const res = await request.get('/children/'); children.value = res.results||res||[] } catch {}
}
function openAdd() { editingId.value = null; Object.assign(form, { name:'', age:8, grade:'', school:'' }); dialogVisible.value = true }
function edit(c: any) { editingId.value = c.id; Object.assign(form, c); dialogVisible.value = true }
async function save() {
  if (!form.name) { ElMessage.warning('请输入姓名'); return }
  try {
    if (editingId.value) { await request.put(`/children/${editingId.value}/`, form); ElMessage.success('已更新') }
    else { await request.post('/children/', form); ElMessage.success('已添加') }
    dialogVisible.value = false; loadData()
  } catch { ElMessage.error('操作失败') }
}
async function del(c: any) {
  try { await ElMessageBox.confirm('确认删除？'); await request.delete(`/children/${c.id}/`); ElMessage.success('已删除'); loadData() } catch {}
}
onMounted(loadData)
</script>
<style scoped>.page-container{padding:20px;background:#fff;border-radius:12px;}</style>

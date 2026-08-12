<template>
  <div>
    <h2 style="margin-bottom:16px;">用户管理</h2>

    <!-- 搜索栏 -->
    <div style="display:flex;gap:12px;margin-bottom:16px;flex-wrap:wrap;">
      <el-input v-model="keyword" placeholder="搜索手机号/姓名" style="width:220px;" clearable @clear="loadPage(1)" @keyup.enter="loadPage(1)" />
      <el-select v-model="role" placeholder="角色" style="width:120px;" clearable @change="loadPage(1)">
        <el-option label="学员" value="student" />
        <el-option label="家长" value="parent" />
        <el-option label="教师" value="teacher" />
        <el-option label="管理员" value="admin" />
      </el-select>
      <el-select v-model="status" placeholder="状态" style="width:120px;" clearable @change="loadPage(1)">
        <el-option label="活跃" value="active" />
        <el-option label="冻结" value="frozen" />
      </el-select>
      <el-select v-model="isOnline" placeholder="在线状态" style="width:120px;" clearable @change="loadPage(1)">
        <el-option label="在线" value="true" />
        <el-option label="离线" value="false" />
      </el-select>
      <el-button type="primary" @click="loadPage(1)">搜索</el-button>
    </div>

    <el-table :data="users" border stripe v-loading="loading" @row-click="goDetail" style="cursor:pointer;">
      <el-table-column label="姓名" resizable>
        <template #default="{ row }">{{ row.real_name || '-' }}</template>
      </el-table-column>
      <el-table-column prop="phone" label="手机号" width="150"  resizable/>
      <el-table-column prop="role" label="角色" width="80" resizable>
        <template #default="{ row }">
          <el-tag :type="row.role === 'teacher' ? 'warning' : row.role === 'parent' ? 'success' : ''" size="small">
            {{ { student: '学员', parent: '家长', teacher: '教师', admin: '管理员' }[row.role] || row.role }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="80" resizable>
        <template #default="{ row }">
          <el-tag :type="row.status === 'active' ? 'success' : 'danger'" size="small">{{ row.status === 'active' ? '活跃' : '冻结' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="在线" width="70" resizable>
        <template #default="{ row }">
          <el-tag :type="row.is_online ? 'success' : 'info'" size="small">{{ row.is_online ? '在线' : '离线' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="禁言" width="70" resizable>
        <template #default="{ row }">
          <el-tag :type="row.is_muted ? 'warning' : ''" size="small">{{ row.is_muted ? '禁言' : '正常' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="封禁" width="70" resizable>
        <template #default="{ row }">
          <el-tag :type="row.is_banned ? 'danger' : 'success'" size="small">{{ row.is_banned ? '封禁' : '正常' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="教师审核" width="90" v-if="role === 'teacher' || !role" resizable>
        <template #default="{ row }">
          <el-tag v-if="row.teacher_profile" :type="row.teacher_profile.audit_status === 'approved' ? 'success' : row.teacher_profile.audit_status === 'pending' ? 'warning' : 'info'" size="small">
            {{ { approved: '已通过', pending: '待审核', rejected: '已拒绝' }[row.teacher_profile.audit_status] || '-' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="注册时间" width="170" resizable>
        <template #default="{ row }">{{ row.created_at?.replace('T',' ').substring(0,19) }}</template>
      </el-table-column>
      <el-table-column label="最后登录时间" width="170" resizable>
        <template #default="{ row }">{{ row.last_login ? row.last_login.replace('T',' ').substring(0,19) : '从未登录' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="280" fixed="right" resizable>
        <template #default="{ row }">
          <el-button size="small" type="danger" v-if="row.status === 'active'" @click.stop="freeze(row)">冻结</el-button>
          <el-button size="small" type="success" v-else @click.stop="unfreeze(row)">解冻</el-button>
          <el-button size="small" type="warning" v-if="!row.is_muted" @click.stop="mute(row)">禁言</el-button>
          <el-button size="small" v-else @click.stop="unmute(row)">解禁</el-button>
          <el-button size="small" type="danger" v-if="!row.is_banned" @click.stop="ban(row)">封禁</el-button>
          <el-button size="small" type="success" v-else @click.stop="unban(row)">解封</el-button>
          <el-button size="small" type="danger" plain @click.stop="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="display:flex;justify-content:flex-end;margin-top:16px;">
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
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import request from '@/api/request'
import imRequest from '@/api/im'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const users = ref([])
const loading = ref(false)
const keyword = ref('')
const role = ref('')
const status = ref('')
const isOnline = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

async function loadPage(p: number) {
  page.value = p
  loading.value = true
  try {
    const res = await request.get('/admin/users/', {
      params: { page: p, page_size: pageSize.value, keyword: keyword.value, role: role.value, status: status.value, is_online: isOnline.value }
    })
    users.value = res.results || []
    total.value = res.total || 0
  } catch { }
  loading.value = false
}

function goDetail(row: any) {
  if (row.role === 'teacher' && row.teacher_profile?.id) {
    router.push(`/teachers/${row.teacher_profile.id}`)
  } else {
    router.push(`/users/${row.id}`)
  }
}

async function freeze(row: any) {
  try {
    await ElMessageBox.confirm(`确认冻结用户「${row.real_name || row.username || row.user_id || row.id}」？冻结后该用户将无法登录`, '冻结', { type: 'warning' })
    await request.put(`/admin/users/${row.id}/status/`, { status: 'frozen' })
    ElMessage.success('已冻结')
    loadPage(page.value)
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') ElMessage.error(e?.response?.data?.message || '操作失败')
  }
}
async function unfreeze(row: any) {
  try {
    await ElMessageBox.confirm(`确认解冻用户「${row.real_name || row.username || row.user_id || row.id}」？`, '解冻', { type: 'warning' })
    await request.put(`/admin/users/${row.id}/status/`, { status: 'active' })
    ElMessage.success('已解冻')
    loadPage(page.value)
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') ElMessage.error(e?.response?.data?.message || '操作失败')
  }
}

async function mute(row: any) {
  try {
    await ElMessageBox.confirm(`确认禁言用户「${row.real_name || row.user_id}」？`, '禁言', { type: 'warning' })
    await imRequest.post(`/api/im/admin/users/${row.id}/mute/`)
    row.is_muted = true
    ElMessage.success('已禁言')
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') ElMessage.error(e?.response?.data?.message || '操作失败')
  }
}
async function unmute(row: any) {
  try {
    await imRequest.delete(`/api/im/admin/users/${row.id}/unmute/`)
    row.is_muted = false
    ElMessage.success('已解除禁言')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '操作失败')
  }
}
async function ban(row: any) {
  try {
    await ElMessageBox.confirm(`确认封禁用户「${row.real_name || row.user_id}」？封禁后该用户将无法登录`, '封禁', { type: 'error' })
    await imRequest.post(`/api/im/admin/users/${row.id}/ban/`)
    row.is_banned = true
    ElMessage.success('已封禁')
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') ElMessage.error(e?.response?.data?.message || '操作失败')
  }
}
async function unban(row: any) {
  try {
    await imRequest.delete(`/api/im/admin/users/${row.id}/unban/`)
    row.is_banned = false
    ElMessage.success('已解封')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '操作失败')
  }
}

async function remove(row: any) {
  try {
    await ElMessageBox.confirm(
      `确认删除用户「${row.real_name || row.username || row.user_id || row.id}」？删除后将清除该用户的所有信息，不可恢复。`,
      '删除用户',
      { type: 'error', confirmButtonText: '确认删除', cancelButtonText: '取消' }
    )
    await request.delete(`/admin/users/${row.id}/`)
    ElMessage.success('用户已删除')
    loadPage(page.value)
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') ElMessage.error(e?.response?.data?.message || '操作失败')
  }
}

onMounted(() => loadPage(1))
</script>

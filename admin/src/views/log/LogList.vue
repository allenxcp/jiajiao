<template>
  <div>
    <h2 style="margin-bottom:16px;">用户操作日志</h2>

    <!-- 用户列表 -->
    <div v-if="!selectedUser">
      <div style="display:flex;gap:12px;margin-bottom:16px;">
        <el-input v-model="keyword" placeholder="搜索用户名/手机号" style="width:240px;" clearable @keyup.enter="loadUsers(1)" />
        <el-button type="primary" @click="loadUsers(1)">搜索</el-button>
      </div>
      <el-table :data="users" border stripe v-loading="loading">
        <el-table-column prop="username" label="用户名"  resizable/>
        <el-table-column prop="phone" label="手机号" width="140"  resizable/>
        <el-table-column prop="role" label="角色" width="100"  resizable/>
        <el-table-column prop="action_count" label="操作次数" width="100"  resizable/>
        <el-table-column label="最近操作时间" width="170" resizable>
          <template #default="{ row }">{{ row.last_action_at?.replace('T',' ')?.substring(0,19) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="100" resizable>
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="viewUserActions(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div style="display:flex;justify-content:flex-end;margin-top:16px;">
        <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
          layout="total,prev,pager,next,sizes" :page-sizes="[20,50,100]" @current-change="loadUsers" @size-change="()=>loadUsers(1)" />
      </div>
    </div>

    <!-- 单个用户操作详情 -->
    <div v-else>
      <div style="display:flex;align-items:center;gap:12px;margin-bottom:16px;">
        <el-button @click="selectedUser = null">← 返回用户列表</el-button>
        <h3 style="margin:0;">{{ selectedUser.username }} 的操作记录</h3>
      </div>
      <div style="display:flex;gap:12px;margin-bottom:16px;">
        <el-select v-model="actionFilter" placeholder="操作类型" style="width:160px;" clearable @change="loadActions(1)">
          <el-option label="页面访问" value="page_view" />
          <el-option label="点击" value="click" />
          <el-option label="登录" value="login" />
          <el-option label="退出" value="logout" />
          <el-option label="提交表单" value="submit" />
          <el-option label="收藏" value="favorite" />
          <el-option label="加入备选" value="shortlist" />
          <el-option label="预约" value="appointment" />
          <el-option label="发布需求" value="demand" />
          <el-option label="其他" value="other" />
        </el-select>
        <el-date-picker v-model="dateFrom" type="date" placeholder="开始日期" value-format="YYYY-MM-DD" style="width:160px;" @change="loadActions(1)" />
        <el-button type="primary" @click="loadActions(1)">搜索</el-button>
      </div>
      <el-table :data="actions" border stripe v-loading="actionLoading">
        <el-table-column prop="action_label" label="操作类型" width="120"  resizable/>
        <el-table-column prop="element" label="操作元素" show-overflow-tooltip  resizable/>
        <el-table-column prop="path" label="页面路径" show-overflow-tooltip  resizable/>
        <el-table-column label="详情" show-overflow-tooltip resizable>
          <template #default="{ row }">{{ JSON.stringify(row.detail) }}</template>
        </el-table-column>
        <el-table-column prop="ip" label="IP" width="130"  resizable/>
        <el-table-column label="时间" width="170" resizable>
          <template #default="{ row }">{{ row.created_at?.replace('T',' ')?.substring(0,19) }}</template>
        </el-table-column>
      </el-table>
      <div style="display:flex;justify-content:flex-end;margin-top:16px;">
        <el-pagination v-model:current-page="actionPage" v-model:page-size="actionPageSize" :total="actionTotal"
          layout="total,prev,pager,next,sizes" :page-sizes="[20,50,100]" @current-change="loadActions" @size-change="()=>loadActions(1)" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import request from '@/api/request'

const users = ref<any[]>([])
const loading = ref(false)
const keyword = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const selectedUser = ref<any>(null)
const actions = ref<any[]>([])
const actionLoading = ref(false)
const actionFilter = ref('')
const dateFrom = ref('')
const actionPage = ref(1)
const actionPageSize = ref(20)
const actionTotal = ref(0)

async function loadUsers(p: number) {
  page.value = p
  loading.value = true
  try {
    const res = await request.get('/admin/action-logs/', {
      params: {
        page: p,
        page_size: pageSize.value,
        keyword: keyword.value,
      }
    })
    users.value = res.results || []
    total.value = res.total || res.count || 0
  } catch {}
  loading.value = false
}

function viewUserActions(row: any) {
  selectedUser.value = row
  actionFilter.value = ''
  dateFrom.value = ''
  loadActions(1)
}

async function loadActions(p: number) {
  if (!selectedUser.value) return
  actionPage.value = p
  actionLoading.value = true
  try {
    const res = await request.get('/admin/action-logs/', {
      params: {
        user_id: selectedUser.value.id,
        page: p,
        page_size: actionPageSize.value,
        action: actionFilter.value,
        date_from: dateFrom.value,
      }
    })
    actions.value = res.results || []
    actionTotal.value = res.total || res.count || 0
  } catch {}
  actionLoading.value = false
}

onMounted(() => loadUsers(1))
</script>

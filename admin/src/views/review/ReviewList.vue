<template>
  <div>
    <h2 style="margin-bottom:16px;">评价管理</h2>
    <div style="display:flex;gap:12px;margin-bottom:16px;flex-wrap:wrap;">
      <el-input v-model="teacherName" placeholder="教师名" style="width:140px;" clearable @clear="loadPage(1)" @keyup.enter="loadPage(1)" />
      <el-select v-model="ratingMin" placeholder="最低评分" style="width:120px;" clearable @change="loadPage(1)">
        <el-option label="1星以上" :value="1" /><el-option label="3星以上" :value="3" /><el-option label="5星" :value="5" />
      </el-select>
      <el-select v-model="status" placeholder="状态" style="width:120px;" clearable @change="loadPage(1)">
        <el-option label="待审核" value="pending" /><el-option label="已通过" value="approved" /><el-option label="已拒绝" value="rejected" />
      </el-select>
      <el-button type="primary" @click="loadPage(1)">搜索</el-button>
    </div>
    <el-table :data="items" border stripe v-loading="loading" @row-click="showDetail" style="cursor:pointer;">
      <el-table-column label="评分" width="120" resizable>
        <template #default="{ row }">
          <el-rate :model-value="row.rating" disabled show-score text-color="#ff9900" />
        </template>
      </el-table-column>
      <el-table-column prop="teacher_name" label="教师" width="90"  resizable/>
      <el-table-column prop="student_name" label="学生" width="90"  resizable/>
      <el-table-column prop="content" label="内容" show-overflow-tooltip  resizable/>
      <el-table-column prop="status" label="状态" width="80" resizable>
        <template #default="{ row }">
          <el-tag :type="row.status==='approved'?'success':row.status==='rejected'?'danger':'warning'" size="small">
            {{ {pending:'待审',approved:'通过',rejected:'拒绝'}[row.status] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="时间" width="110" resizable>
        <template #default="{ row }">{{ row.created_at?.replace('T',' ').substring(0,19) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="160" fixed="right" resizable>
        <template #default="{ row }">
          <el-button size="small" type="danger" v-if="row.status!=='hidden'" @click.stop="hideReview(row)">隐藏</el-button>
          <el-button size="small" type="success" v-if="row.status==='hidden'" @click.stop="restoreReview(row)">恢复</el-button>
        </template>
      </el-table-column>
    </el-table>
    <div style="display:flex;justify-content:flex-end;margin-top:16px;">
      <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
        layout="total, prev, pager, next, sizes" :page-sizes="[10,20,50]" @current-change="loadPage" @size-change="()=>loadPage(1)" />
    </div>
    <el-dialog v-model="detailVisible" title="评价详情" width="500px">
      <template v-if="detail">
        <el-rate :model-value="detail.rating" disabled show-score style="margin-bottom:12px;" />
        <p style="color:#666;line-height:1.8;margin-bottom:12px;">{{ detail.content || '无文字内容' }}</p>
        <el-tag v-for="t in (detail.tags||[])" :key="t" size="small" style="margin-right:8px;">{{ t }}</el-tag>
        <el-descriptions :column="1" border size="small" style="margin-top:16px;">
          <el-descriptions-item label="教师">{{ detail.teacher?.real_name }}</el-descriptions-item>
          <el-descriptions-item label="学生">{{ detail.student?.username }} {{ detail.is_anonymous ? '(匿名)' : '' }}</el-descriptions-item>
          <el-descriptions-item label="教师回复">{{ detail.reply || '暂无回复' }}</el-descriptions-item>
        </el-descriptions>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import request from '@/api/request'
import { ElMessage } from 'element-plus'
const items = ref<any[]>([]); const loading = ref(false)
const teacherName = ref(''); const ratingMin = ref(''); const status = ref('')
const page = ref(1); const pageSize = ref(20); const total = ref(0)
const detailVisible = ref(false); const detail = ref<any>(null)

async function loadPage(p: number) {
  page.value = p; loading.value = true
  try {
    const res = await request.get('/admin/reviews/', { params: { page: p, page_size: pageSize.value, teacher_name: teacherName.value, rating_min: ratingMin.value, status: status.value } })
    items.value = res.results || []; total.value = res.total || 0
  } catch { }
  loading.value = false
}
async function showDetail(row: any) {
  try { detail.value = await request.get(`/admin/reviews/${row.id}/`); detailVisible.value = true } catch { ElMessage.error('加载失败') }
}
async function hideReview(row: any) {
  try { await request.put(`/admin/reviews/${row.id}/status/`, { status: 'hidden' }); row.status = 'hidden'; ElMessage.success('已隐藏') } catch { ElMessage.error('操作失败') }
}
async function restoreReview(row: any) {
  try { await request.put(`/admin/reviews/${row.id}/status/`, { status: 'approved' }); row.status = 'approved'; ElMessage.success('已恢复') } catch { ElMessage.error('操作失败') }
}
onMounted(() => loadPage(1))
</script>

<template>
  <div>
    <el-button @click="$router.back()" style="margin-bottom:16px;">← 返回列表</el-button>
    <div v-if="loading" v-loading="true" style="min-height:300px;"></div>

    <template v-if="user && !loading">
      <!-- 基本信息 -->
      <el-card header="基本信息" style="margin-bottom:16px;">
        <el-descriptions :column="3" border>
          <el-descriptions-item label="用户编号">{{ user.user_id }}</el-descriptions-item>
          <el-descriptions-item label="用户名">{{ user.username || '-' }}</el-descriptions-item>
          <el-descriptions-item label="手机号">{{ user.phone }}</el-descriptions-item>
          <el-descriptions-item label="邮箱">{{ user.email || '-' }}</el-descriptions-item>
          <el-descriptions-item label="角色">
            <el-tag :type="user.role === 'teacher' ? 'warning' : user.role === 'parent' ? 'success' : ''" size="small">
              {{ { student: '学员', parent: '家长', teacher: '教师', admin: '管理员' }[user.role] || user.role }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="user.status === 'active' ? 'success' : 'danger'" size="small">
              {{ user.status === 'active' ? '活跃' : '冻结' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="注册时间">{{ user.created_at?.replace('T',' ').substring(0,19) }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 学员/家长资料 -->
      <el-card v-if="user.profile" header="学员资料" style="margin-bottom:16px;">
        <el-descriptions :column="3" border>
          <el-descriptions-item label="所在省份">{{ user.profile.province || '-' }}</el-descriptions-item>
          <el-descriptions-item label="所在城市">{{ user.profile.city || '-' }}</el-descriptions-item>
          <el-descriptions-item label="年级">{{ user.profile.grade || '-' }}</el-descriptions-item>
          <el-descriptions-item label="关注科目" :span="3">{{ (user.profile.subjects || []).join('、') || '-' }}</el-descriptions-item>
          <el-descriptions-item label="期望时间" :span="3">{{ (user.profile.preferred_time || []).join('、') || '-' }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 孩子信息 -->
      <el-card v-if="user.children && user.children.length" header="孩子信息" style="margin-bottom:16px;">
        <el-descriptions v-for="child in user.children" :key="child.id" :column="4" border style="margin-bottom:12px;">
          <el-descriptions-item label="姓名">{{ child.name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="年龄">{{ child.age || '-' }}</el-descriptions-item>
          <el-descriptions-item label="年级">{{ child.grade || '-' }}</el-descriptions-item>
          <el-descriptions-item label="学校">{{ child.school || '-' }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 教师专属信息 -->
      <template v-if="user.role === 'teacher' && user.profile">
        <el-card header="教师资料" style="margin-bottom:16px;">
          <el-descriptions :column="3" border>
            <el-descriptions-item label="真实姓名">{{ user.profile.real_name || '-' }}</el-descriptions-item>
            <el-descriptions-item label="性别">{{ user.profile.gender === 'male' ? '男' : user.profile.gender === 'female' ? '女' : '-' }}</el-descriptions-item>
            <el-descriptions-item label="出生年份">{{ user.profile.birth_year || '-' }}</el-descriptions-item>
            <el-descriptions-item label="所在地">{{ user.profile.province }} {{ user.profile.city }}</el-descriptions-item>
            <el-descriptions-item label="学历">{{ user.profile.education || '-' }}</el-descriptions-item>
            <el-descriptions-item label="毕业院校">{{ user.profile.graduate_school || '-' }}</el-descriptions-item>
            <el-descriptions-item label="授课科目">{{ (user.profile.subjects || []).join('、') || '-' }}</el-descriptions-item>
            <el-descriptions-item label="适合年级">{{ (user.profile.grade_levels || []).join('、') || '-' }}</el-descriptions-item>
            <el-descriptions-item label="价格范围">¥{{ user.profile.price_min }}~{{ user.profile.price_max }}/时</el-descriptions-item>
            <el-descriptions-item label="教龄">{{ user.profile.teaching_years || '-' }}年</el-descriptions-item>
            <el-descriptions-item label="审核状态">
              <el-tag :type="user.profile.audit_status === 'approved' ? 'success' : user.profile.audit_status === 'pending' ? 'warning' : 'info'" size="small">
                {{ { approved: '已通过', pending: '待审核', rejected: '已拒绝' }[user.profile.audit_status] || '-' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="评分">{{ user.profile.avg_rating ? '⭐'+user.profile.avg_rating : '-' }}</el-descriptions-item>
          </el-descriptions>
        </el-card>

        <el-card header="教学统计" style="margin-bottom:16px;">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="课程数量">{{ user.course_count || 0 }}</el-descriptions-item>
            <el-descriptions-item label="累计收入">¥{{ user.revenue || 0 }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import request from '@/api/request'
import { ElMessage } from 'element-plus'

const route = useRoute()
const user = ref<any>(null)
const loading = ref(false)

async function loadDetail() {
  loading.value = true
  try {
    const res = await request.get(`/admin/users/${route.params.id}/`)
    user.value = res
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || '加载用户详情失败')
  } finally {
    loading.value = false
  }
}

onMounted(loadDetail)
</script>

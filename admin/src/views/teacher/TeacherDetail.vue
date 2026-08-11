<template>
  <div>
    <el-button @click="$router.back()" style="margin-bottom:16px;">← 返回列表</el-button>
    <div v-if="loading" v-loading="true" style="min-height:300px;"></div>

    <template v-if="teacher && !loading">
      <!-- 审核操作区 -->
      <el-card style="margin-bottom:16px;" v-if="teacher.audit_status === 'pending'">
        <div style="display:flex;align-items:center;gap:16px;">
          <span style="font-size:18px;font-weight:600;">{{ teacher.real_name }}</span>
          <el-tag type="warning">{{ teacher.phone }}</el-tag>
          <div style="flex:1;"></div>
          <el-button type="success" @click="handleAudit('approve')">✓ 审核通过</el-button>
          <el-button type="danger" @click="showReject = true">✗ 审核拒绝</el-button>
        </div>
      </el-card>

      <div v-if="teacher.audit_status !== 'pending'" style="margin-bottom:16px;">
        <el-tag :type="teacher.audit_status === 'approved' ? 'success' : 'danger'" size="large">
          {{ teacher.audit_status === 'approved' ? '已通过' : '已拒绝' }}
        </el-tag>
        <span v-if="teacher.audit_remark" style="margin-left:12px;color:#999;">备注：{{ teacher.audit_remark }}</span>
      </div>

      <!-- 基本信息 -->
      <el-card header="基本信息" style="margin-bottom:16px;">
        <el-descriptions :column="3" border>
          <el-descriptions-item label="用户编号">{{ teacher.user_id }}</el-descriptions-item>
          <el-descriptions-item label="姓名">{{ teacher.real_name }}</el-descriptions-item>
          <el-descriptions-item label="性别">{{ teacher.gender === 'male' ? '男' : '女' }}</el-descriptions-item>
          <el-descriptions-item label="出生年份">{{ teacher.birth_year }}</el-descriptions-item>
          <el-descriptions-item label="年龄">{{ teacher.age || '-' }}</el-descriptions-item>
          <el-descriptions-item label="手机号">{{ teacher.phone }}</el-descriptions-item>
          <el-descriptions-item label="所在地">{{ teacher.province }} {{ teacher.city }}</el-descriptions-item>
          <el-descriptions-item label="注册时间">{{ teacher.created_at?.replace('T',' ').substring(0,19) }}</el-descriptions-item>
          <el-descriptions-item label="评分">{{ teacher.avg_rating ? '⭐'+teacher.avg_rating : '-' }}</el-descriptions-item>
          <el-descriptions-item label="评价数">{{ teacher.review_count || 0 }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 证件信息 -->
      <el-card header="证件信息" style="margin-bottom:16px;">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="证件类型">{{ teacher.id_type === 'id_card' ? '身份证' : teacher.id_type === 'passport' ? '护照' : '其他' }}</el-descriptions-item>
          <el-descriptions-item label="证件号码">{{ teacher.id_number }}</el-descriptions-item>
        </el-descriptions>
        <div style="display:flex;gap:24px;margin-top:16px;" v-if="teacher.id_card_front || teacher.id_card_back">
          <div v-if="teacher.id_card_front" style="flex:1;">
            <p style="color:#666;margin-bottom:8px;">证件正面</p>
            <el-image :src="teacher.id_card_front" fit="contain" style="width:100%;max-height:300px;border:1px solid #eee;border-radius:8px;" preview-teleported :preview-src-list="[teacher.id_card_front]" />
          </div>
          <div v-if="teacher.id_card_back" style="flex:1;">
            <p style="color:#666;margin-bottom:8px;">证件反面</p>
            <el-image :src="teacher.id_card_back" fit="contain" style="width:100%;max-height:300px;border:1px solid #eee;border-radius:8px;" preview-teleported :preview-src-list="[teacher.id_card_back]" />
          </div>
        </div>
        <p v-else style="color:#999;text-align:center;padding:20px;">暂无证件照片</p>
      </el-card>

      <!-- 教学信息 -->
      <el-card header="教学信息" style="margin-bottom:16px;">
        <el-descriptions :column="3" border>
          <el-descriptions-item label="授课科目">{{ (teacher.subjects || []).join('、') }}</el-descriptions-item>
          <el-descriptions-item label="适合年级">{{ (teacher.grade_levels || []).join('、') }}</el-descriptions-item>
          <el-descriptions-item label="价格范围">¥{{ teacher.price_min }}~{{ teacher.price_max }}/时</el-descriptions-item>
          <el-descriptions-item label="教龄">{{ teacher.teaching_years }}年</el-descriptions-item>
          <el-descriptions-item label="授课方式">{{ teacher.teach_type || '-' }}</el-descriptions-item>
          <el-descriptions-item label="教师职称">{{ teacher.use_teacher_title ? '已获得' : '未设置' }}</el-descriptions-item>
          <el-descriptions-item label="价格说明">{{ teacher.price_description || '-' }}</el-descriptions-item>
          <el-descriptions-item label="可用时间" :span="3">{{ (teacher.available_times || []).join('、') || '-' }}</el-descriptions-item>
          <el-descriptions-item label="教学经历" :span="3">
            <p style="color:#666;line-height:1.8;">{{ teacher.teaching_experience || '暂无' }}</p>
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 学历信息 -->
      <el-card header="学历信息" style="margin-bottom:16px;">
        <el-descriptions :column="3" border>
          <el-descriptions-item label="毕业院校">{{ teacher.graduate_school }}</el-descriptions-item>
          <el-descriptions-item label="学历">{{ teacher.education }}</el-descriptions-item>
          <el-descriptions-item label="专业">{{ teacher.major }}</el-descriptions-item>
          <el-descriptions-item label="毕业年份">{{ teacher.graduation_year }}届</el-descriptions-item>
        </el-descriptions>
        <div v-if="teacher.edu_images && teacher.edu_images.length" style="margin-top:16px;">
          <p style="color:#666;margin-bottom:8px;">学历证书</p>
          <div style="display:flex;flex-wrap:wrap;gap:12px;">
            <el-image v-for="(img, i) in teacher.edu_images" :key="i" :src="img" fit="contain" style="width:150px;height:150px;border-radius:8px;" preview-teleported :preview-src-list="teacher.edu_images" />
          </div>
        </div>
      </el-card>

      <!-- 个人简介 -->
      <el-card header="个人简介与案例" style="margin-bottom:16px;">
        <div style="margin-bottom:16px;">
          <h4 style="color:#333;">个人优势 / 教学风格</h4>
          <p style="color:#666;line-height:1.8;">{{ teacher.introduction || '暂无' }}</p>
        </div>
        <div>
          <h4 style="color:#333;">教学案例</h4>
          <p style="color:#666;line-height:1.8;">{{ teacher.teaching_cases || '暂无' }}</p>
        </div>
      </el-card>

      <!-- 资质证书 -->
      <el-card header="资质证书图片" style="margin-bottom:16px;" v-if="teacher.certification_images && teacher.certification_images.length">
        <div style="display:flex;flex-wrap:wrap;gap:12px;">
          <el-image v-for="(img, i) in teacher.certification_images" :key="i" :src="img" fit="contain" style="width:200px;height:150px;border-radius:8px;" preview-teleported :preview-src-list="teacher.certification_images" />
        </div>
      </el-card>

      <!-- 教学成果 -->
      <el-card header="教学成果图片" style="margin-bottom:16px;" v-if="teacher.exp_images && teacher.exp_images.length">
        <div style="display:flex;flex-wrap:wrap;gap:12px;">
          <el-image v-for="(img, i) in teacher.exp_images" :key="i" :src="img" fit="contain" style="width:200px;height:150px;border-radius:8px;" preview-teleported :preview-src-list="teacher.exp_images" />
        </div>
      </el-card>

      <!-- 审核日志 -->
      <el-card header="审核日志" v-if="logs.length">
        <el-timeline>
          <el-timeline-item v-for="l in logs" :key="l.time" :timestamp="l.time" placement="top">
            <strong>{{ l.admin_name }}</strong> - {{ l.action }}
            <p v-if="l.detail" style="color:#999;">{{ l.detail }}</p>
          </el-timeline-item>
        </el-timeline>
      </el-card>
    </template>

    <!-- 拒绝弹窗 -->
    <el-dialog v-model="showReject" title="审核拒绝" width="450px">
      <el-form>
        <el-form-item label="拒绝原因">
          <el-input v-model="rejectRemark" type="textarea" :rows="3" placeholder="请填写拒绝原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showReject = false">取消</el-button>
        <el-button type="danger" @click="handleAudit('reject')">确认拒绝</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import request from '@/api/request'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const teacher = ref<any>(null)
const logs = ref<any[]>([])
const loading = ref(true)
const showReject = ref(false)
const rejectRemark = ref('')

onMounted(async () => {
  const id = route.params.id as string
  try {
    const [t, l] = await Promise.all([
      request.get(`/admin/teachers/${id}/detail/`),
      request.get(`/admin/teachers/${id}/logs/`),
    ])
    teacher.value = t
    logs.value = l.results || []
  } catch (e) {
    ElMessage.error('加载失败')
  }
  loading.value = false
})

async function handleAudit(action: string) {
  const remark = action === 'reject' ? rejectRemark.value : ''
  try {
    await request.post(`/admin/teachers/${teacher.value.id}/audit/`, { action, remark })
    ElMessage.success(action === 'approve' ? '已通过审核' : '已拒绝申请')
    teacher.value.audit_status = action === 'approve' ? 'approved' : 'rejected'
    teacher.value.audit_remark = remark
    showReject.value = false
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '操作失败')
  }
}
</script>

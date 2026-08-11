<template>
  <div class="profile-page">
    <!-- Top Navigation -->
    <header class="top-nav">
      <div class="nav-container">
        <button 
          v-for="tab in topTabs" 
          :key="tab.key"
          :class="['nav-item', { active: activeTopTab === tab.key }]"
          @click="activeTopTab = tab.key"
        >{{ tab.label }}</button>
      </div>
    </header>

    <main class="main-content">
      <div class="content-container">

        <!-- 个人中心 Tab -->
        <div v-show="activeTopTab === 'profile'" class="tab-panel">
          <div class="status-card">
            <h3 class="card-title">我的状态</h3>
            <!-- 状态选择标签 -->
            <div class="status-tabs">
              <div 
                v-for="tab in statusTabs" 
                :key="tab.key"
                :class="['status-tab', { 'tab-active': activeStatusTab === tab.key }]"
                @click="activeStatusTab = tab.key"
              >
                <span class="status-tab-icon">{{ tab.icon }}</span>
                <span class="status-tab-value">{{ tab.count }}</span>
                <span class="status-tab-label">{{ tab.label }}</span>
              </div>
            </div>
            <!-- 内容区 -->
            <div class="status-content">
              <!-- 加载中 -->
              <div v-if="statusLoading" class="status-loading">
                <div class="loading-spinner"></div>
                <p>加载中...</p>
              </div>
              <!-- 进行中课程 -->
              <div v-else-if="activeStatusTab === 'courses'" class="status-panel">
                <div v-if="courseList.length === 0" class="empty-state">
                  <div class="empty-icon">📚</div>
                  <p>暂无进行中的课程</p>
                </div>
                <div v-else class="msg-accordion">
                  <div
                    v-for="item in courseList"
                    :key="item.id"
                    :class="['msg-item', { opened: expandedCourseId === item.id }]"
                    @click="toggleCourseDetail(item)"
                  >
                    <div class="msg-header">
                      <div class="msg-header-main">
                        <span class="msg-title">老师：{{ item.teacher_display_name || item.teacher_name || '教师' }}</span>
                        <span class="msg-sep">|</span>
                        <span class="msg-content-preview">预约创建时间：{{ item.created_at_fmt || formatTime(item.created_at) }}</span>
                      </div>
                      <div class="msg-header-meta">
                        <span class="course-status status-active">进行中</span>
                        <span class="msg-expand-icon">▼</span>
                      </div>
                    </div>
                    <transition name="msg-drawer">
                      <div v-if="expandedCourseId === item.id" class="msg-detail">
                        <div class="msg-detail-row"><span class="msg-label">教师</span>{{ item.teacher_display_name || item.teacher_name || '教师' }}</div>
                        <div class="msg-detail-row"><span class="msg-label">状态</span>进行中</div>
                        <div class="msg-detail-row"><span class="msg-label">上课时间</span></div>
                        <div class="msg-detail-body">
                          <template v-if="item.slots && item.slots.length">
                            <div v-for="(slot, idx) in item.slots" :key="idx">{{ slot.date }} {{ slot.start_time }} - {{ slot.end_time }}</div>
                          </template>
                          <template v-else>
                            {{ item.start_time?.replace('T',' ').substring(0,19) || '-' }} - {{ item.end_time?.replace('T',' ').substring(11,19) || '-' }}
                          </template>
                        </div>
                        <div class="msg-detail-row"><span class="msg-label">是否试课</span>{{ item.is_trial ? '是' : '否' }}</div>
                        <div class="msg-detail-row"><span class="msg-label">会议ID</span>{{ item.meeting_id || '-' }}</div>
                        <div class="msg-detail-row"><span class="msg-label">会议密码</span>{{ item.meeting_password || '-' }}</div>
                        <div class="msg-detail-row"><span class="msg-label">会议链接</span><a v-if="item.meeting_url" :href="item.meeting_url" target="_blank" style="color:#2563EB;">加入会议</a><span v-else>-</span></div>
                        <div class="msg-detail-row"><span class="msg-label">备注</span>{{ item.remark || '-' }}</div>
                        <div class="msg-detail-row"><span class="msg-label">取消原因</span>{{ item.cancel_reason || '-' }}</div>
                      </div>
                    </transition>
                  </div>
                </div>
              </div>
              <!-- 预约的课程 -->
              <div v-else-if="activeStatusTab === 'myAppointments'" class="status-panel">
                <div v-if="appointmentList.length === 0" class="empty-state">
                  <div class="empty-icon">📅</div>
                  <p>暂无课程预约</p>
                </div>
                <div v-else>
                  <div class="msg-accordion">
                    <div
                      v-for="item in paginatedAppointments"
                      :key="item.id"
                      :class="['msg-item', { opened: expandedAppointmentId === item.id }]"
                      @click="toggleAppointmentDetail(item)"
                    >
                      <div class="msg-header">
                        <div class="msg-header-main">
                          <span class="msg-title">老师：{{ item.teacher_display_name || item.teacher_name || '教师' }}</span>
                          <span class="msg-sep">|</span>
                          <span class="msg-content-preview">预约创建时间：{{ item.created_at_fmt || formatTime(item.created_at) }}</span>
                        </div>
                        <div class="msg-header-meta">
                          <span class="course-status" :class="{
                            'status-active': item.status === 'confirmed',
                            'status-pending': item.status === 'pending',
                            'status-done': item.status === 'completed',
                            'status-cancel': item.status === 'canceled'
                          }">{{ {pending:'待确认', confirmed:'已确认', completed:'已完成', canceled:'已取消'}[item.status] }}</span>
                          <span class="msg-expand-icon">▼</span>
                        </div>
                      </div>
                      <transition name="msg-drawer">
                        <div v-if="expandedAppointmentId === item.id" class="msg-detail">
                          <div class="msg-detail-row"><span class="msg-label">教师</span>{{ item.teacher_display_name || item.teacher_name || '教师' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">状态</span>{{ {pending:'待确认', confirmed:'已确认', completed:'已完成', canceled:'已取消'}[item.status] || '-' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">预约时段</span></div>
                          <div class="msg-detail-body">
                            <template v-if="item.slots && item.slots.length">
                              <div v-for="(slot, idx) in item.slots" :key="idx">{{ slot.date }} {{ slot.start_time }} - {{ slot.end_time }}</div>
                            </template>
                            <template v-else>
                              {{ item.start_time?.replace('T',' ').substring(0,19) || '-' }} - {{ item.end_time?.replace('T',' ').substring(11,19) || '-' }}
                            </template>
                          </div>
                          <div class="msg-detail-row"><span class="msg-label">是否试课</span>{{ item.is_trial ? '是' : '否' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">会议ID</span>{{ item.meeting_id || '-' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">会议密码</span>{{ item.meeting_password || '-' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">会议链接</span><a v-if="item.meeting_url" :href="item.meeting_url" target="_blank" style="color:#2563EB;">加入会议</a><span v-else>-</span></div>
                          <div class="msg-detail-row"><span class="msg-label">备注</span>{{ item.remark || '-' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">取消原因</span>{{ item.cancel_reason || '-' }}</div>
                        </div>
                      </transition>
                    </div>
                  </div>
                  <div v-if="totalAppointmentPages > 1" class="pagination-bar">
                    <button 
                      :disabled="appointmentPage === 1" 
                      @click="goToAppointmentPage(appointmentPage - 1)"
                      class="pagination-btn"
                    >上一页</button>
                    <span class="pagination-info">{{ appointmentPage }} / {{ totalAppointmentPages }}</span>
                    <button 
                      :disabled="appointmentPage === totalAppointmentPages" 
                      @click="goToAppointmentPage(appointmentPage + 1)"
                      class="pagination-btn"
                    >下一页</button>
                  </div>
                </div>
              </div>
              <!-- 收藏学伴 -->
              <div v-else-if="activeStatusTab === 'favorites'" class="status-panel">
                <div v-if="favoriteList.length === 0" class="empty-state">
                  <div class="empty-icon">⭐</div>
                  <p>暂无收藏的学伴</p>
                </div>
                <div v-else class="msg-accordion">
                  <div
                    v-for="item in favoriteList"
                    :key="item.id"
                    :class="['msg-item', { opened: expandedFavoriteId === item.id }]"
                    @click="toggleFavoriteDetail(item)"
                  >
                    <div class="msg-header">
                      <div class="msg-header-main">
                        <span class="msg-title">{{ item.teacher_name || item.teacher_display_name || '教师' }}</span>
                        <span class="msg-sep">|</span>
                        <span class="msg-content-preview">{{ item.subject || '未填写' }}</span>
                      </div>
                      <div class="msg-header-meta">
                        <span class="msg-expand-icon">▼</span>
                      </div>
                    </div>
                    <transition name="msg-drawer">
                      <div v-if="expandedFavoriteId === item.id" class="msg-detail">
                        <div class="msg-detail-row"><span class="msg-label">姓名</span>{{ item.teacher_name || item.teacher_display_name || '教师' }}</div>
                        <div class="msg-detail-row"><span class="msg-label">科目</span>{{ item.subject || '未填写' }}</div>
                        <div class="msg-detail-row"><span class="msg-label">评分</span>{{ item.avg_rating || '暂无' }}</div>
                        <div class="msg-detail-row"><span class="msg-label">价格</span>¥{{ item.price_min || 0 }}~{{ item.price_max || '不限' }}/时</div>
                      </div>
                    </transition>
                  </div>
                </div>
              </div>
              <!-- 发布需求 -->
              <div v-else-if="activeStatusTab === 'demands'" class="status-panel">
                <div v-if="demandList.length === 0" class="empty-state">
                  <div class="empty-icon">📝</div>
                  <p>暂无发布的需求</p>
                </div>
                <div v-else>
                  <div class="msg-accordion">
                    <div
                      v-for="item in paginatedDemands"
                      :key="item.id"
                      :class="['msg-item', { opened: expandedDemandId === item.id }]"
                      @click="toggleDemandDetail(item)"
                    >
                      <div class="msg-header">
                        <div class="msg-header-main">
                          <span class="msg-title">{{ truncate(item.title, 14) }}</span>
                          <span class="msg-sep">|</span>
                          <span class="msg-content-preview">{{ item.subject }} | {{ item.grade_level }}</span>
                        </div>
                        <div class="msg-header-meta">
                          <span :class="['course-status', getStatusClass(item.status)]" style="margin-right:8px;">{{ item.status }}</span>
                          <span class="msg-time">{{ formatTime(item.created_at) }}</span>
                          <span class="msg-expand-icon">▼</span>
                        </div>
                      </div>
                      <transition name="msg-drawer">
                        <div v-if="expandedDemandId === item.id" class="msg-detail">
                          <div class="msg-detail-row"><span class="msg-label">标题</span>{{ item.title }}</div>
                          <div class="msg-detail-row"><span class="msg-label">科目</span>{{ item.subject }}</div>
                          <div class="msg-detail-row"><span class="msg-label">年级</span>{{ item.grade_level }}</div>
                          <div class="msg-detail-row"><span class="msg-label">预算</span>¥{{ item.budget_min || 0 }}~{{ item.budget_max || '不限' }}/时</div>
                          <div class="msg-detail-row"><span class="msg-label">工作性质</span>{{ item.work_type || '不限' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">性别要求</span>{{ item.gender || '不限' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">紧急需求</span>{{ item.is_urgent ? '是' : '否' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">发布时间</span>{{ formatTime(item.created_at) }}</div>
                          <div class="msg-detail-row"><span class="msg-label">描述</span></div>
                          <div class="msg-detail-body">{{ item.description || '暂无描述' }}</div>
                          <div class="msg-detail-row" v-if="item.preferred_time && item.preferred_time.length"><span class="msg-label">可排课时段</span></div>
                          <div class="msg-detail-body" v-if="item.preferred_time && item.preferred_time.length">{{ formatSchedule(item.preferred_time) }}</div>
                        </div>
                      </transition>
                    </div>
                  </div>
                  <div v-if="totalDemandPages > 1" class="pagination-bar">
                    <button :disabled="demandPage === 1" @click="goToDemandPage(demandPage - 1)" class="pagination-btn">上一页</button>
                    <span class="pagination-info">{{ demandPage }} / {{ totalDemandPages }}</span>
                    <button :disabled="demandPage === totalDemandPages" @click="goToDemandPage(demandPage + 1)" class="pagination-btn">下一页</button>
                  </div>
                </div>
              </div>
              <!-- 消息通知 -->
              <div v-else-if="activeStatusTab === 'messages'" class="status-panel">
                <div v-if="messages.length === 0" class="empty-state"><div class="empty-icon">💬</div><p>暂无新消息</p></div>
                <div v-else>
                  <div class="msg-accordion">
                    <div
                      v-for="item in paginatedMessages"
                      :key="item.id"
                      :class="['msg-item', { opened: expandedMsgId === item.id, read: item.is_read }]"
                      @click="openMessage(item)"
                    >
                      <div class="msg-header">
                        <div class="msg-header-main">
                          <span class="msg-dot" v-if="!item.is_read"></span>
                          <span class="msg-title">{{ truncate(item.title, 14) }}</span>
                          <span class="msg-sep">|</span>
                          <span class="msg-content-preview">{{ truncate(item.content, 28) }}</span>
                        </div>
                        <div class="msg-header-meta">
                          <span class="msg-status-tag" :class="{unread: !item.is_read}">{{ item.is_read ? '已读' : '未读' }}</span>
                          <span class="msg-time">{{ item.created_at?.replace('T',' ').substring(11,19) }}</span>
                          <span class="msg-expand-icon">▼</span>
                        </div>
                      </div>
                      <transition name="msg-drawer">
                        <div v-if="expandedMsgId === item.id" class="msg-detail">
                          <div class="msg-detail-row"><span class="msg-label">标题</span>{{ item.title }}</div>
                          <div class="msg-detail-row"><span class="msg-label">时间</span>{{ item.created_at?.replace('T',' ').substring(0,19) }}</div>
                          <div class="msg-detail-row"><span class="msg-label">发送者</span>系统通知</div>
                          <div class="msg-detail-row"><span class="msg-label">内容</span></div>
                          <div class="msg-detail-body">{{ item.content }}</div>
                        </div>
                      </transition>
                    </div>
                  </div>
                  <div v-if="totalMessagePages > 1" class="pagination-bar">
                    <button :disabled="messagePage === 1" @click="goToMessagePage(messagePage - 1)" class="pagination-btn">上一页</button>
                    <span class="pagination-info">{{ messagePage }} / {{ totalMessagePages }}</span>
                    <button :disabled="messagePage === totalMessagePages" @click="goToMessagePage(messagePage + 1)" class="pagination-btn">下一页</button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 我的资料 Tab -->
        <div v-show="activeTopTab === 'info'" class="tab-panel">
          <div class="profile-layout">
            <div class="layout-column col-left">
              <div class="info-card">
                <h3 class="card-title">个人资料</h3>
                <div class="avatar-upload">
                  <div class="avatar-preview">
                    <div class="avatar" :style="{ backgroundImage: store.user?.avatar ? `url(${store.user?.avatar})` : '' }">
                      <span v-if="!store.user?.avatar">{{ displayName?.[0]?.toUpperCase() || 'U' }}</span>
                    </div>
                    <label class="camera-btn">
                      <input type="file" accept="image/*" @change="handleAvatarUpload" />
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>
                    </label>
                  </div>
                </div>
                <p class="hint-text">保存后，您的头像会适用到您全部的帖子</p>
                <div class="form-group">
                  <Input :model-value="store.user?.phone || ''" label="手机号" placeholder="未绑定" disabled />
                </div>
                <div class="form-group">
                  <Input :model-value="getRoleText(store.user?.role)" label="角色" placeholder="未知" disabled />
                </div>
                <div class="form-group">
                  <Input v-model="profileForm.username" label="姓名" required placeholder="请输入姓名" />
                </div>
                <Button variant="primary" style="margin-top: 20px;" @click="saveAllInfo">保存</Button>
              </div>
            </div>

            <div class="layout-column col-center">
              <div class="info-card">
                <h3 class="card-title">学校信息</h3>
                <div class="form-group">
                  <div class="region-selector">
                    <Select 
                      v-model="studentForm.province" 
                      placeholder="请选择省份"
                      :options="provinces.map(p => ({ value: p.value, label: p.label }))" 
                      @change="onProvinceChange"
                    />
                    <Select 
                      v-model="studentForm.city" 
                      :placeholder="studentForm.province ? '请选择城市' : '请选择所在地区'"
                      :options="cities.map(c => ({ value: c.value, label: c.label }))" 
                    />
                  </div>
                </div>
                <div class="form-group">
                  <Select 
                    v-model="studentForm.school" 
                    placeholder="请选择所在年级"
                    :options="grades.map(g => ({ value: g, label: g }))" 
                  />
                </div>
                <div class="form-group form-group-vertical">
                  <Tag v-model="selectedSubjects" :options="predefinedSubjects" />
                  <div class="subject-input-row">
                    <Input v-model="customSubject" placeholder="输入其他科目，按回车添加" @enter="addCustomSubject" />
                  </div>
                </div>
                <div v-if="selectedSubjects.length" class="selected-subjects-display">
                  <span class="ss-label">已选科目：</span>
                  <span v-for="(s, i) in selectedSubjects" :key="i" class="ss-tag">
                    {{ s }}
                    <span class="ss-remove" @click="removeSubject(s)">×</span>
                  </span>
                </div>
                <Button variant="primary" style="margin-top: 20px;" @click="saveAllInfo">保存</Button>
              </div>
            </div>

            <div class="layout-column col-right">
              <div class="info-card security-card">
                <h3 class="card-title">账号安全</h3>
                <div class="security-list">
                  <div class="security-item"><div class="security-info"><span class="security-icon">📱</span><span class="security-text">绑定手机</span></div><span class="security-value">{{ store.user?.phone || '未绑定' }}</span><span class="security-arrow">→</span></div>
                  <div class="security-item"><div class="security-info"><span class="security-icon">📧</span><span class="security-text">绑定邮箱</span></div><span class="security-value">{{ store.user?.email || '未绑定' }}</span><span class="security-arrow">→</span></div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 我的需求 Tab -->
        <div v-show="activeTopTab === 'demands'" class="tab-panel">
          <div class="demand-card">
            <h3 class="card-title">发布需求</h3>
            <div class="demand-form-row">
              <div class="form-group form-group-half"><Input v-model="demandForm.title" label="需求标题" placeholder="请输入需求标题" /></div>
              <div class="form-group form-group-half">
                <label class="form-label">预算（元/时）</label>
                <div class="budget-inputs">
                  <Select 
                    v-model="demandForm.budget_min" 
                    placeholder="起"
                    :options="budgetOptions" 
                    class="budget-select"
                  />
                  <span class="budget-separator">-</span>
                  <Select 
                    v-model="demandForm.budget_max" 
                    placeholder="止"
                    :options="budgetOptions" 
                    class="budget-select"
                  />
                </div>
              </div>
            </div>
            <div class="demand-form-row">
              <div class="form-group form-group-half">
                <Select 
                  v-model="demandForm.grade" 
                  label="年级" 
                  placeholder="请选择年级"
                  :options="grades.map(g => ({ value: g, label: g }))" 
                />
              </div>
              <div class="form-group form-group-half">
                <Select 
                  v-model="demandForm.subject" 
                  label="科目" 
                  placeholder="请选择科目"
                  :options="[
                    { value: '', label: '请选择科目' },
                    { value: 'math', label: '数学' },
                    { value: 'chinese', label: '语文' },
                    { value: 'english', label: '英语' },
                    { value: 'physics', label: '物理' },
                    { value: 'chemistry', label: '化学' },
                    { value: 'biology', label: '生物' },
                    { value: 'history', label: '历史' },
                    { value: 'geography', label: '地理' },
                    { value: 'politics', label: '政治' }
                  ]" 
                />
              </div>
            </div>
            <div class="demand-form-row">
              <div class="form-group form-group-half">
                <RadioGroup 
                  v-model="demandForm.work_type" 
                  label="工作性质" 
                  :options="[
                    { value: '不限', label: '不限' },
                    { value: '兼职', label: '兼职' },
                    { value: '全职', label: '全职' }
                  ]" 
                />
              </div>
              <div class="form-group form-group-half">
                <RadioGroup 
                  v-model="demandForm.gender" 
                  label="性别" 
                  :options="[
                    { value: '不限', label: '不限' },
                    { value: '男', label: '男' },
                    { value: '女', label: '女' }
                  ]" 
                />
              </div>
            </div>
            <div class="demand-form-row">
              <div class="form-group">
                <label class="form-label">紧急需求</label>
                <div class="urgent-toggle">
                  <span :class="['urgent-option', { 'urgent-active': demandForm.is_urgent }]" @click="demandForm.is_urgent = true">紧急</span>
                  <span :class="['urgent-option', { 'urgent-active': !demandForm.is_urgent }]" @click="demandForm.is_urgent = false">普通</span>
                </div>
              </div>
            </div>
            <div class="timetable-section">
              <h4 class="timetable-title">可排课时段</h4>
              <table class="timetable">
                <thead><tr><th>时间</th><th>周一</th><th>周二</th><th>周三</th><th>周四</th><th>周五</th><th>周六</th><th>周日</th></tr></thead>
                <tbody>
                  <tr v-for="ri in 3" :key="ri">
                    <td class="time-label">{{ rowLabels[ri-1] }}</td>
                    <td v-for="ci in 7" :key="ci" :class="['slot-cell', { 'slot-selected': isTimeSlotSelected(ri-1, ci-1) }]" @click="toggleSlot(ri-1, ci-1)"><span class="slot-icon">✓</span></td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="description-section">
              <label class="description-label">详细描述</label>
              <div class="description-content">
                <Tag v-model="selectedContentTags" :options="contentTags" />
                <Textarea v-model="demandForm.description" placeholder="请输入详细描述" :maxlength="500" />
              </div>
            </div>
            <div class="form-actions">
              <Button variant="default" @click="saveDraft">存草稿</Button>
              <Button variant="primary" :disabled="isSubmitting" @click="submitDemand"><span v-if="isSubmitting">发布中...</span><span v-else>发布</span></Button>
            </div>
          </div>

          <div class="demand-card">
            <h3 class="card-title">我的需求</h3>
            <div v-if="demandList.length === 0" class="empty-state"><div class="empty-icon">📝</div><p>暂无发布的需求</p></div>
            <div v-else class="demand-list">
              <div class="demand-item" v-for="demand in demandList" :key="demand.id">
                <div class="demand-main">
                  <h4 class="demand-title">{{ demand.title }}</h4>
                  <div class="demand-meta">
                    <span class="meta-tag">{{ demand.subject }}</span><span class="meta-tag">{{ demand.grade_level }}</span>
                    <span class="meta-tag">¥{{ demand.budget }}/小时</span><span class="meta-tag">{{ demand.work_type }}</span><span class="meta-tag">{{ demand.gender }}</span>
                    <span class="meta-tag demand-time">{{ formatTime(demand.created_at) }}</span>
                  </div>
                  <p class="demand-desc">{{ demand.description }}</p>
                  <div v-if="demand.preferred_time" class="demand-schedule"><span class="schedule-label">可排课时段：</span><span class="schedule-content">{{ formatSchedule(demand.preferred_time) }}</span></div>
                </div>
                <div class="demand-sidebar">
                  <span :class="['demand-status', getStatusClass(demand.status)]">{{ demand.status }}</span>
                  <div class="demand-actions">
                    <template v-if="demand.status === '暂存'">
                      <Button size="sm" variant="primary" @click="publishDraft(demand)">发布</Button>
                      <Button size="sm" variant="danger" @click="deleteDraft(demand.id)">删除</Button>
                    </template>
                    <template v-else-if="demand.status === '审核中'">
                      <span style="color:#999;font-size:12px;">等待审核</span>
                    </template>
                    <template v-else-if="demand.status === '拒绝'">
                      <Button size="sm" variant="primary" @click="editRejected(demand)">重新编辑</Button>
                    </template>
                    <template v-else-if="demand.status === '寻找中'">
                      <span style="color:#999;font-size:12px;">等待接单</span>
                    </template>
                    <template v-else-if="demand.status === '上课中'">
                      <span style="color:#52c41a;font-size:12px;">上课中</span>
                    </template>
                    <template v-else-if="demand.status === '结束'">
                      <span style="color:#999;font-size:12px;">已结束</span>
                    </template>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { userApi, studentApi } from '@/api/user'
import { demandApi } from '@/api/demand'
import { appointmentApi } from '@/api/appointment'
import request from '@/api/request'
import { useMessages } from '@/composables/useMessages'
import { useStats } from '@/composables/useStats'
import { useCourses } from '@/composables/useCourses'
import Button from '@/components/shared/Button.vue'
import Input from '@/components/shared/Input.vue'
import Select from '@/components/shared/Select.vue'
import Tag from '@/components/shared/Tag.vue'
import Textarea from '@/components/shared/Textarea.vue'
import RadioGroup from '@/components/shared/RadioGroup.vue'

const store = useUserStore()
const route = useRoute()
const activeTopTab = ref('profile')
const topTabs = [{ key: 'profile', label: '个人中心' }, { key: 'info', label: '我的资料' }, { key: 'demands', label: '我的需求' }]
const activeStatusTab = ref('courses')
const favoriteList = ref<any[]>([])
const appointmentList = ref<any[]>([])

const grades = ['一年级','二年级','三年级','四年级','五年级','六年级','初一','初二','初三','高一','高二','高三']
const { messages, expandedMsgId, loadMessages, openMessage, truncate } = useMessages()
const { stats, loadStats } = useStats()
const { statusLoading, courseList, loadCourses } = useCourses()
const profileForm = ref({ username: '' })

const studentForm = ref({ province: '', city: '', school: '' })
const predefinedSubjects = ['语文','数学','英语','物理','化学','生物','历史','地理','政治','科学','信息技术','美术','音乐','体育']
const selectedSubjects = ref<string[]>([])
const customSubject = ref('')

function addCustomSubject() { const s = customSubject.value.trim(); if (s && !selectedSubjects.value.includes(s)) { selectedSubjects.value.push(s); customSubject.value = '' } }
function removeSubject(s: string) { const idx = selectedSubjects.value.indexOf(s); if (idx > -1) selectedSubjects.value.splice(idx, 1) }

const provinces = [
  { value: '北京', label: '北京' }, { value: '天津', label: '天津' }, { value: '河北', label: '河北' }, { value: '山西', label: '山西' },
  { value: '内蒙古', label: '内蒙古' }, { value: '辽宁', label: '辽宁' }, { value: '吉林', label: '吉林' }, { value: '黑龙江', label: '黑龙江' },
  { value: '上海', label: '上海' }, { value: '江苏', label: '江苏' }, { value: '浙江', label: '浙江' }, { value: '安徽', label: '安徽' },
  { value: '福建', label: '福建' }, { value: '江西', label: '江西' }, { value: '山东', label: '山东' }, { value: '河南', label: '河南' },
  { value: '湖北', label: '湖北' }, { value: '湖南', label: '湖南' }, { value: '广东', label: '广东' }, { value: '广西', label: '广西' },
  { value: '海南', label: '海南' }, { value: '重庆', label: '重庆' }, { value: '四川', label: '四川' }, { value: '贵州', label: '贵州' },
  { value: '云南', label: '云南' }, { value: '西藏', label: '西藏' }, { value: '陕西', label: '陕西' }, { value: '甘肃', label: '甘肃' },
  { value: '青海', label: '青海' }, { value: '宁夏', label: '宁夏' }, { value: '新疆', label: '新疆' },
]

const cityData: Record<string, { value: string; label: string }[]> = {
  '北京': ['东城区','西城区','朝阳区','海淀区','丰台区','石景山区','通州区','顺义区','房山区','大兴区','昌平区','怀柔区','平谷区','密云区','延庆区'],
  '天津': ['和平区','河东区','河西区','南开区','河北区','红桥区','东丽区','西青区','津南区','北辰区','武清区','宝坻区','滨海新区','宁河区','静海区','蓟州区'],
  '上海': ['黄浦区','徐汇区','长宁区','静安区','普陀区','虹口区','杨浦区','闵行区','宝山区','嘉定区','浦东新区','金山区','松江区','青浦区','奉贤区','崇明区'],
  '重庆': ['万州区','涪陵区','渝中区','大渡口区','江北区','沙坪坝区','九龙坡区','南岸区','北碚区','綦江区','大足区','渝北区','巴南区','黔江区','长寿区','江津区','合川区','永川区','南川区','璧山区','铜梁区','潼南区','荣昌区','开州区','梁平区','武隆区'],
  '河北': ['石家庄','唐山','秦皇岛','邯郸','邢台','保定','张家口','承德','沧州','廊坊','衡水'],
  '山西': ['太原','大同','阳泉','长治','晋城','朔州','晋中','运城','忻州','临汾','吕梁'],
  '内蒙古': ['呼和浩特','包头','乌海','赤峰','通辽','鄂尔多斯','呼伦贝尔','巴彦淖尔','乌兰察布','兴安盟','锡林郭勒盟','阿拉善盟'],
  '辽宁': ['沈阳','大连','鞍山','抚顺','本溪','丹东','锦州','营口','阜新','辽阳','盘锦','铁岭','朝阳','葫芦岛'],
  '吉林': ['长春','吉林','四平','辽源','通化','白山','松原','白城','延边'],
  '黑龙江': ['哈尔滨','齐齐哈尔','鸡西','鹤岗','双鸭山','大庆','伊春','佳木斯','七台河','牡丹江','黑河','绥化','大兴安岭'],
  '江苏': ['南京','无锡','徐州','常州','苏州','南通','连云港','淮安','盐城','扬州','镇江','泰州','宿迁'],
  '浙江': ['杭州','宁波','温州','嘉兴','湖州','绍兴','金华','衢州','舟山','台州','丽水'],
  '安徽': ['合肥','芜湖','蚌埠','淮南','马鞍山','淮北','铜陵','安庆','黄山','滁州','阜阳','宿州','六安','亳州','池州','宣城'],
  '福建': ['福州','厦门','莆田','三明','泉州','漳州','南平','龙岩','宁德'],
  '江西': ['南昌','景德镇','萍乡','九江','新余','鹰潭','赣州','吉安','宜春','抚州','上饶'],
  '山东': ['济南','青岛','淄博','枣庄','东营','烟台','潍坊','济宁','泰安','威海','日照','临沂','德州','聊城','滨州','菏泽'],
  '河南': ['郑州','开封','洛阳','平顶山','安阳','鹤壁','新乡','焦作','濮阳','许昌','漯河','三门峡','南阳','商丘','信阳','周口','驻马店'],
  '湖北': ['武汉','黄石','十堰','宜昌','襄阳','鄂州','荆门','孝感','荆州','黄冈','咸宁','随州','恩施','仙桃','潜江','天门'],
  '湖南': ['长沙','株洲','湘潭','衡阳','邵阳','岳阳','常德','张家界','益阳','郴州','永州','怀化','娄底','湘西'],
  '广东': ['广州','韶关','深圳','珠海','汕头','佛山','江门','湛江','茂名','肇庆','惠州','梅州','汕尾','河源','阳江','清远','东莞','中山','潮州','揭阳','云浮'],
  '广西': ['南宁','柳州','桂林','梧州','北海','防城港','钦州','贵港','玉林','百色','贺州','河池','来宾','崇左'],
  '海南': ['海口','三亚','三沙','儋州','五指山','文昌','琼海','万宁','东方'],
  '四川': ['成都','自贡','攀枝花','泸州','德阳','绵阳','广元','遂宁','内江','乐山','南充','眉山','宜宾','广安','达州','雅安','巴中','资阳','阿坝','甘孜','凉山'],
  '贵州': ['贵阳','六盘水','遵义','安顺','毕节','铜仁','黔西南','黔东南','黔南'],
  '云南': ['昆明','曲靖','玉溪','保山','昭通','丽江','普洱','临沧','楚雄','红河','文山','西双版纳','大理','德宏','怒江','迪庆'],
  '西藏': ['拉萨','日喀则','昌都','林芝','山南','那曲','阿里'],
  '陕西': ['西安','铜川','宝鸡','咸阳','渭南','延安','汉中','榆林','安康','商洛'],
  '甘肃': ['兰州','嘉峪关','金昌','白银','天水','酒泉','张掖','武威','定西','陇南','平凉','庆阳','临夏','甘南'],
  '青海': ['西宁','海东','海北','黄南','海南','果洛','玉树','海西'],
  '宁夏': ['银川','石嘴山','吴忠','固原','中卫'],
  '新疆': ['乌鲁木齐','克拉玛依','吐鲁番','哈密','昌吉','博尔塔拉','巴音郭楞','阿克苏','克孜勒苏','喀什','和田','伊犁','塔城','阿勒泰'],
}

// 转换为 Select 组件需要的 { value, label } 格式
Object.keys(cityData).forEach(key => {
  cityData[key] = cityData[key].map((c: any) => ({ value: c, label: c }))
})

const cities = computed(() => cityData[studentForm.value.province] || [])
function onProvinceChange() { studentForm.value.city = '' }

const displayName = computed(() => { if (!store.user) return '用户'; return store.user?.username || store.user?.phone || '用户' })

function getRoleText(role: string | undefined) {
  const roleMap: Record<string, string> = { 'teacher': '老师', 'student': '学生', 'parent': '家长' }
  return roleMap[role || ''] || '未知'
}

// 状态标签
const statusTabs = computed(() => [
  { key: 'courses', icon: '📚', count: courseList.value.length, label: '进行中课程' },
  { key: 'myAppointments', icon: '📅', count: appointmentList.value.length, label: '预约的课程' },
  { key: 'favorites', icon: '⭐', count: favoriteList.value.length, label: '收藏学伴' },
  { key: 'demands', icon: '📝', count: stats.value.demands || 0, label: '发布需求' },
  { key: 'messages', icon: '💬', count: messages.value.filter(m => !m.is_read).length, label: '消息通知' },
])

// Demand form
const descriptionTextarea = ref<HTMLTextAreaElement | null>(null)
const budgetOptions = Array.from({ length: 50 }, (_, i) => ({ value: (i + 1) * 10, label: `${(i + 1) * 10}` }))
const demandForm = ref({ title: '', budget_min: '', budget_max: '', grade: '', subject: '', work_type: '不限', gender: '不限', is_urgent: false, preferred_time: '', description: '' })
const editingRejectedId = ref<string | null>(null)
const rowLabels = ['上午', '下午', '晚上']
const colLabels = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const timeSlots = ref<string[]>([])

function getTimeSlotText(ri: number, ci: number): string { return `${colLabels[ci]}${rowLabels[ri]}` }
function isTimeSlotSelected(ri: number, ci: number): boolean { return timeSlots.value.includes(getTimeSlotText(ri, ci)) }

function setTimeSlotsByGrade(grade: string) {
  if (['一年级','二年级','三年级','四年级','五年级','六年级'].includes(grade)) timeSlots.value = ['周六上午','周日上午','周六下午','周日下午','周一晚上','周二晚上','周三晚上','周四晚上','周五晚上','周六晚上','周日晚上']
  else if (['初一','初二','高一','高二'].includes(grade)) timeSlots.value = ['周六上午','周日上午','周六下午','周日下午','周六晚上','周日晚上']
  else if (['初三','高三'].includes(grade)) timeSlots.value = ['周日上午','周日下午','周日晚上']
}

function toggleSlot(ri: number, ci: number) { const t = getTimeSlotText(ri, ci); const i = timeSlots.value.indexOf(t); if (i > -1) timeSlots.value.splice(i, 1); else timeSlots.value.push(t) }

const demandList = ref<any[]>([])
const expandedDemandId = ref<string | null>(null)
const expandedCourseId = ref<string | null>(null)
const expandedAppointmentId = ref<string | null>(null)
const expandedFavoriteId = ref<string | null>(null)
const isSubmitting = ref(false)

const appointmentPage = ref(1)
const appointmentPageSize = 5
const paginatedAppointments = computed(() => {
  const start = (appointmentPage.value - 1) * appointmentPageSize
  const end = start + appointmentPageSize
  return appointmentList.value.slice(start, end)
})
const totalAppointmentPages = computed(() => Math.ceil(appointmentList.value.length / appointmentPageSize))

function goToAppointmentPage(page: number) {
  if (page >= 1 && page <= totalAppointmentPages.value) {
    appointmentPage.value = page
    expandedAppointmentId.value = null
  }
}

const demandPage = ref(1)
const demandPageSize = 5
const paginatedDemands = computed(() => {
  const start = (demandPage.value - 1) * demandPageSize
  const end = start + demandPageSize
  return demandList.value.slice(start, end)
})
const totalDemandPages = computed(() => Math.ceil(demandList.value.length / demandPageSize))

function goToDemandPage(page: number) {
  if (page >= 1 && page <= totalDemandPages.value) {
    demandPage.value = page
    expandedDemandId.value = null
  }
}

const messagePage = ref(1)
const messagePageSize = 5
const paginatedMessages = computed(() => {
  const start = (messagePage.value - 1) * messagePageSize
  const end = start + messagePageSize
  return messages.value.slice(start, end)
})
const totalMessagePages = computed(() => Math.ceil(messages.value.length / messagePageSize))

function goToMessagePage(page: number) {
  if (page >= 1 && page <= totalMessagePages.value) {
    messagePage.value = page
    expandedMsgId.value = null
  }
}
const contentTags = ['辅导内容', '一周频次', '上课时段', '教员要求', '经验要求', '学历要求', '目标奖金']
const selectedContentTags = ref<string[]>([])

let isLoadingDraft = false
onMounted(async () => {
  const tab = route.query.tab as string
  if (tab && ['profile', 'info', 'demands'].includes(tab)) {
    activeTopTab.value = tab
  }
  
  let draftData: any = null
  try { draftData = await demandApi.getDraft() } catch {}
  const hasDraft = !!draftData?.id
  
  if (hasDraft) isLoadingDraft = true
  
  await loadUserInfo()
  loadStats(); loadMessages(); loadDemands(); loadCourses(); loadAppointments(); loadFavorites()
  
  if (hasDraft) {
    await loadDraft(draftData)
  }
})
watch(() => demandForm.value.grade, (g) => { if (!isLoadingDraft) setTimeSlotsByGrade(g) })

watch(selectedContentTags, (newTags, oldTags) => {
  const addedTags = newTags.filter(tag => !oldTags.includes(tag));
  addedTags.forEach(tag => {
    const tagPrefix = `${tag}：\n`;
    if (!demandForm.value.description.includes(`${tag}：`)) {
      demandForm.value.description += tagPrefix;
      setTimeout(autoResizeTextarea, 0);
    }
  });
}, { deep: true })

// 顶层标签切换时加载对应数据
watch(activeTopTab, async (tab) => {
  if (tab === 'demands') await loadDemands()
})

// 状态标签切换时加载对应数据
watch(activeStatusTab, async (tab) => {
  if (tab === 'courses') await loadCourses()
  else if (tab === 'myAppointments') await loadAppointments()
  else if (tab === 'favorites') await loadFavorites()
  else if (tab === 'demands') await loadDemands()
})

async function loadUserInfo() {
  try {
    const data = await userApi.getMe() || {}
    profileForm.value.username = data.username || ''
    if (data.student_profile) {
      studentForm.value.province = data.student_profile.province || ''
      studentForm.value.city = data.student_profile.city || ''
      studentForm.value.school = data.student_profile.grade || ''
      selectedSubjects.value = data.student_profile.subjects || []
      // 仅在非草稿加载时设置默认年级和科目
      if (!isLoadingDraft) {
        demandForm.value.grade = data.student_profile.grade || ''
        setTimeSlotsByGrade(demandForm.value.grade)
        if (data.student_profile.subjects?.length) {
          const m: Record<string,string> = { '数学':'math','语文':'chinese','英语':'english','物理':'physics','化学':'chemistry','生物':'biology','历史':'history','地理':'geography','政治':'politics' }
          const mm = m[data.student_profile.subjects[0]]; if (mm) demandForm.value.subject = mm
        }
      }
    }
    if (data.id) store.user = { ...store.user, id: data.id }
    if (data.avatar) store.user = { ...store.user, avatar: data.avatar }
  } catch (e) { console.error(e) }
}

async function loadDemands() { try { const d = await demandApi.getMyDemands() || {}; demandList.value = d.results || []; stats.value.demands = d.count || demandList.value.length } catch (e) { console.error(e) } }

async function loadAppointments() { try { const res = await appointmentApi.getList(); const all = res.results || res || []; appointmentList.value = all.filter(item => item.status !== 'confirmed') } catch (e) { console.error(e) } }

async function loadFavorites() {
  statusLoading.value = true
  try {
    const d = await userApi.getFavorites?.() || {}
    favoriteList.value = d.results || d.data || []
  } catch (e) { console.error(e); favoriteList.value = [] }
  finally { statusLoading.value = false }
}

async function loadDraft(draftData?: any) {
  try {
    const data = draftData || await demandApi.getDraft()
    if (data?.id) {
      isLoadingDraft = true
      const sm: Record<string,string> = { '数学':'math','语文':'chinese','英语':'english','物理':'physics','化学':'chemistry','生物':'biology','历史':'history','地理':'geography','政治':'politics' }
      demandForm.value.title = data.title || ''
      demandForm.value.grade = data.grade_level || ''
      demandForm.value.subject = sm[data.subject] || data.subject || ''
      demandForm.value.description = data.description || ''
      demandForm.value.budget_min = data.budget_min ?? ''
      demandForm.value.budget_max = data.budget_max ?? ''
      demandForm.value.work_type = data.work_type || '不限'
      demandForm.value.gender = data.gender || '不限'
      demandForm.value.is_urgent = !!data.is_urgent
      if (data.preferred_time) {
        if (typeof data.preferred_time === 'string') { try { const p = JSON.parse(data.preferred_time); if (Array.isArray(p)) timeSlots.value = p } catch { timeSlots.value = [] } }
        else if (Array.isArray(data.preferred_time)) timeSlots.value = data.preferred_time
      } else {
        timeSlots.value = []
      }
      setTimeout(autoResizeTextarea, 100)
      nextTick(() => { isLoadingDraft = false })
    }
  } catch (e) { console.error(e) }
}

async function saveAllInfo() {
  if (!profileForm.value.username.trim()) return alert('请输入姓名')
  try {
    await userApi.updateMe({
      username: profileForm.value.username,
      province: studentForm.value.province,
      city: studentForm.value.city,
      school: studentForm.value.school,
      subjects: selectedSubjects.value,
    })
    store.user = { ...store.user, username: profileForm.value.username }
    alert('资料保存成功')
  } catch (e) { alert('保存失败') }
}

// Keep old functions for backward compatibility
async function saveProfile() { await saveAllInfo() }
async function saveStudentInfo() { await saveAllInfo() }

function handleAvatarUpload(e: any) { const f = e.target.files[0]; if (f) { const r = new FileReader(); r.onload = (ev) => { userApi.updateMe({ avatar: ev.target?.result as string }).then(() => { store.user = { ...store.user, avatar: ev.target?.result as string } }).catch(() => alert('头像上传失败')) }; r.readAsDataURL(f) } }

function formatTime(d: string) { if (!d) return ''; const dt = new Date(d); return `${dt.getFullYear()}-${String(dt.getMonth()+1).padStart(2,'0')}-${String(dt.getDate()).padStart(2,'0')} ${String(dt.getHours()).padStart(2,'0')}:${String(dt.getMinutes()).padStart(2,'0')}:${String(dt.getSeconds()).padStart(2,'0')}` }

function formatSchedule(s: any) {
  if (!s) return ''
  if (Array.isArray(s) && s.length > 0 && Array.isArray(s[0])) { const rl = ['上午','下午','晚上']; const cl = ['周一','周二','周三','周四','周五','周六','周日']; const slots: string[] = []; s.forEach((row: boolean[], ri: number) => { row.forEach((cell: boolean, ci: number) => { if (cell) slots.push(`${cl[ci]}${rl[ri]}`) }) }); return slots.join('、') }
  if (Array.isArray(s)) return s.join('、')
  if (typeof s === 'string') { if (s.startsWith('[')) { try { const a = JSON.parse(s); if (Array.isArray(a)) return a.length > 0 && Array.isArray(a[0]) ? formatSchedule(a) : a.join('、') } catch { return s } } return s }
  return String(s)
}

function getStatusClass(s: string) { const m: Record<string,string> = { '寻找中':'status-active','审核中':'status-pending','拒绝':'status-rejected','上课中':'status-course','结束':'status-ended','暂存':'status-draft' }; return m[s] || 'status-active' }

function autoResizeTextarea() { const ta = descriptionTextarea.value; if (!ta) return; ta.style.height = 'auto'; ta.style.height = Math.min(ta.scrollHeight, 400) + 'px' }

async function submitDemand() {
  if (!demandForm.value.title.trim()) return alert('请输入需求标题'); if (!demandForm.value.grade) return alert('请选择年级')
  if (!demandForm.value.subject) return alert('请选择科目'); if (!demandForm.value.budget_min && !demandForm.value.budget_max) return alert('请输入预算')
  if (!timeSlots.value.length) return alert('请至少选择一个可排课时段')
  isSubmitting.value = true
  try {
    const sm: Record<string,string> = { 'math':'数学','chinese':'语文','english':'英语','physics':'物理','chemistry':'化学','biology':'生物','history':'历史','geography':'地理','politics':'政治' }
    const data = { title: demandForm.value.title.trim(), subject: sm[demandForm.value.subject] || demandForm.value.subject, grade_level: demandForm.value.grade, description: demandForm.value.description.trim(), budget_min: demandForm.value.budget_min ? Number(demandForm.value.budget_min) : null, budget_max: demandForm.value.budget_max ? Number(demandForm.value.budget_max) : null, work_type: demandForm.value.work_type, gender: demandForm.value.gender, is_urgent: demandForm.value.is_urgent, preferred_time: timeSlots.value }
    if (editingRejectedId.value) {
      // 更新被拒绝的需求，重新提交审核
      await demandApi.update(editingRejectedId.value, { ...data, status: '审核中', audit_status: 'pending' })
      alert('需求已重新提交，等待管理员审核')
      editingRejectedId.value = null
    } else {
      const resp = await demandApi.create(data)
      if (resp?.id) { alert('需求已提交，等待管理员审核') }
      else alert('发布失败')
    }
    demandForm.value = { title: '', budget_min: '', budget_max: '', grade: '', subject: '', work_type: '不限', gender: '不限', is_urgent: false, preferred_time: '', description: '' }; timeSlots.value = []; selectedContentTags.value = []; loadDemands(); loadStats()
  } catch (e: any) { alert(e.response?.data?.detail || e.message || '发布失败') }
  finally { isSubmitting.value = false }
}

async function saveDraft() {
  try {
    const sm: Record<string,string> = { 'math':'数学','chinese':'语文','english':'英语','physics':'物理','chemistry':'化学','biology':'生物','history':'历史','geography':'地理','politics':'政治' }
    const data = { title: demandForm.value.title.trim(), subject: sm[demandForm.value.subject] || demandForm.value.subject, grade_level: demandForm.value.grade, description: demandForm.value.description.trim(), budget_min: demandForm.value.budget_min ? Number(demandForm.value.budget_min) : null, budget_max: demandForm.value.budget_max ? Number(demandForm.value.budget_max) : null, work_type: demandForm.value.work_type, gender: demandForm.value.gender, is_urgent: demandForm.value.is_urgent, preferred_time: timeSlots.value }
    await demandApi.saveDraft(data)
    alert('需求存草稿成功！')
    loadDemands()
  } catch (e: any) { alert(e.response?.data?.detail || e.message || '存草稿失败') }
}

function toggleDemandDetail(item: any) {
  expandedDemandId.value = expandedDemandId.value === item.id ? null : item.id
}

function toggleCourseDetail(item: any) {
  expandedCourseId.value = expandedCourseId.value === item.id ? null : item.id
}

function toggleAppointmentDetail(item: any) {
  expandedAppointmentId.value = expandedAppointmentId.value === item.id ? null : item.id
}

function toggleFavoriteDetail(item: any) {
  expandedFavoriteId.value = expandedFavoriteId.value === item.id ? null : item.id
}

async function publishDraft(demand: any) {
  if (!demand.title?.trim()) return alert('请先在表单中完善需求标题')
  if (!demand.subject) return alert('请先在表单中选择科目')
  if (!demand.grade_level) return alert('请先在表单中选择年级')
  try {
    await demandApi.update(demand.id, {
      title: demand.title, subject: demand.subject, grade_level: demand.grade_level,
      description: demand.description || '', budget_min: demand.budget_min, budget_max: demand.budget_max,
      work_type: demand.work_type || '不限', gender: demand.gender || '不限',
      is_urgent: demand.is_urgent, preferred_time: demand.preferred_time || [],
      status: '审核中', audit_status: 'pending'
    })
    alert('需求已提交，等待管理员审核')
    loadDemands(); loadStats()
  } catch (e: any) { alert(e.response?.data?.detail || e.message || '发布失败') }
}

async function republish(demand: any) {
  try {
    await demandApi.update(demand.id, {
      status: '审核中', audit_status: 'pending'
    })
    alert('需求已重新提交，等待管理员审核')
    loadDemands(); loadStats()
  } catch (e: any) { alert(e.response?.data?.detail || e.message || '操作失败') }
}

async function editRejected(demand: any) {
  // 将拒绝需求的字段填充到表单，切换到"我的需求"标签
  isLoadingDraft = true
  editingRejectedId.value = demand.id
  const sm: Record<string,string> = { '数学':'math','语文':'chinese','英语':'english','物理':'physics','化学':'chemistry','生物':'biology','历史':'history','地理':'geography','政治':'politics' }
  demandForm.value.title = demand.title || ''
  demandForm.value.grade = demand.grade_level || ''
  demandForm.value.subject = sm[demand.subject] || demand.subject || ''
  demandForm.value.description = demand.description || ''
  demandForm.value.budget_min = demand.budget_min ?? ''
  demandForm.value.budget_max = demand.budget_max ?? ''
  demandForm.value.work_type = demand.work_type || '不限'
  demandForm.value.gender = demand.gender || '不限'
  demandForm.value.is_urgent = !!demand.is_urgent
  if (demand.preferred_time) {
    if (typeof demand.preferred_time === 'string') { try { const p = JSON.parse(demand.preferred_time); if (Array.isArray(p)) timeSlots.value = p } catch { timeSlots.value = [] } }
    else if (Array.isArray(demand.preferred_time)) timeSlots.value = demand.preferred_time
  } else {
    timeSlots.value = []
  }
  selectedContentTags.value = []
  // 切换到"我的需求"标签，让用户看到表单
  activeTopTab.value = 'demands'
  setTimeout(autoResizeTextarea, 100)
  nextTick(() => { isLoadingDraft = false })
  // 提示用户修改后点击发布
  alert('已加载拒绝需求的内容，修改后点击"发布"重新提交')
}

async function deleteDraft(id: string) {
  if (!confirm('确定删除该草稿吗？')) return
  try {
    await demandApi.remove(id)
    demandForm.value = { title: '', budget_min: '', budget_max: '', grade: '', subject: '', work_type: '不限', gender: '不限', is_urgent: false, preferred_time: '', description: '' }
    timeSlots.value = []
    selectedContentTags.value = []
    isLoadingDraft = true
    nextTick(() => { isLoadingDraft = false })
    loadDemands(); loadStats()
  } catch { alert('删除失败') }
}
</script>

<style scoped>
.profile-page { min-height: 100vh; background: #F5F5F5; }
.top-nav { background: #000; padding: 0; }
.nav-container { max-width: 1200px; margin: 0 auto; display: flex; }
.nav-item { flex: 1; padding: 16px 0; background: transparent; border: none; color: #fff; font-size: 16px; font-weight: 500; cursor: pointer; text-align: center; transition: all 0.2s; position: relative; }
.nav-item:hover { background: rgba(255,255,255,0.1); }
.nav-item.active { color: #E62129; }
.nav-item.active::after { content: ''; position: absolute; bottom: 0; left: 50%; transform: translateX(-50%); width: 40px; height: 3px; background: #E62129; }
.main-content { padding: 30px 0; }
.content-container { max-width: 1200px; margin: 0 auto; padding: 0 30px; }
.profile-layout { display: grid; grid-template-columns: 1fr 1.2fr 0.8fr; gap: 24px; }
.layout-column { display: flex; flex-direction: column; gap: 24px; }
.col-left { grid-column: 1; }
.col-center { grid-column: 2; }
.col-right { grid-column: 3; }
.info-card, .status-card, .demand-card { background: #fff; border-radius: 12px; padding: 24px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); display: flex; flex-direction: column; }
.card-title { font-size: 18px; font-weight: 600; color: #1A1A1A; margin: 0 0 20px 0; }
.hint-text { margin-top: 8px; font-size: 12px; color: #999; text-align: center; }
.avatar-upload { margin-bottom: 16px; }
.form-group { margin-bottom: 16px; }
.region-selector { display: flex; gap: 12px; }
.region-selector > * { flex: 1; min-width: 0; }
.avatar-preview { position: relative; width: 140px; height: 140px; margin: 0 auto; }
.avatar { width: 100%; height: 100%; background: #E62129; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 48px; font-weight: 700; color: #fff; background-size: cover; background-position: center; }
.camera-btn { position: absolute; bottom: -5px; right: -5px; width: 36px; height: 36px; background: #fff; border: 2px solid #E62129; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; color: #E62129; padding: 0; }
.camera-btn svg { width: 16px; height: 16px; }
.camera-btn input { display: none; }
.user-info-display { padding: 12px 16px; background: #F8F9FA; border-radius: 8px; margin-bottom: 20px; }
.user-id-label, .user-phone-label { color: #666; font-size: 14px; font-weight: 500; }
.user-id-value, .user-phone-value { color: #1A1A1A; font-size: 16px; font-weight: 600; margin-left: 4px; }
/* Status Card */
.status-tabs { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-bottom: 20px; padding-bottom: 16px; border-bottom: 2px solid #E8E8E8; }
.status-tab { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 12px 8px; border-radius: 10px; cursor: pointer; transition: all 0.25s ease; border: 2px solid transparent; background: #F8F9FA; }
.status-tab:hover { background: #FFF0F0; border-color: #FFD0D0; }
.tab-active { background: #FFF0F0 !important; border-color: #E62129 !important; }
.status-tab-icon { font-size: 20px; }
.status-tab-value { font-size: 18px; font-weight: 700; color: #1A1A1A; }
.status-tab-label { font-size: 12px; color: #999; }
.tab-active .status-tab-label { color: #E62129; font-weight: 500; }
.status-content { min-height: 120px; transition: opacity 0.25s ease; }
.status-panel { animation: fadeIn 0.25s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }
.status-loading { display: flex; flex-direction: column; align-items: center; padding: 30px 0; gap: 12px; color: #999; }
.loading-spinner { width: 32px; height: 32px; border: 3px solid #F0F0F0; border-top-color: #E62129; border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.course-list { display: flex; flex-direction: column; gap: 12px; }
.course-card { padding: 16px; background: #F8F9FA; border-radius: 10px; border: 2px solid #D0D0D0; }
.course-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.course-subject { font-size: 15px; font-weight: 600; color: #1A1A1A; }
.course-status { font-size: 12px; font-weight: 600; padding: 4px 10px; border-radius: 20px; }
.course-meta { font-size: 13px; color: #999; }
.course-info { display: flex; justify-content: space-between; font-size: 13px; color: #8C8C8C; }
.more-hint { text-align: center; font-size: 13px; color: #E62129; margin-top: 8px; cursor: pointer; }
.more-hint:hover { text-decoration: underline; }

.pagination-bar { display: flex; align-items: center; justify-content: center; gap: 16px; margin-top: 16px; padding-top: 16px; border-top: 1px solid #E8E8E8; }
.pagination-btn { padding: 6px 16px; border: 1px solid #D0D0D0; border-radius: 6px; background: #fff; font-size: 14px; cursor: pointer; transition: all 0.2s; }
.pagination-btn:hover:not(:disabled) { border-color: #E62129; color: #E62129; }
.pagination-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.pagination-info { font-size: 14px; color: #666; }

/* Old status-grid kept empty */
.status-grid { display: none; }
.form-group-vertical { display: flex; flex-direction: column; gap: 20px; }
.selected-subjects-display { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 12px; background: #F0F7FF; border: 2px solid #1890FF; border-radius: 8px; }
.ss-label { font-size: 14px; font-weight: 600; color: #1890FF; margin-right: 4px; }
.ss-tag { position: relative; display: inline-flex; align-items: center; padding: 6px 14px; background: #fff; border: 1px solid #91CAFF; border-radius: 4px; font-size: 13px; color: #333; }
.ss-remove { position: absolute; top: -6px; right: -6px; cursor: pointer; width: 18px; height: 18px; font-size: 12px; font-weight: bold; color: #fff; background: #999; border-radius: 50%; display: flex; align-items: center; justify-content: center; line-height: 1; }
.ss-remove:hover { background: #E62129; }
.demand-form-row { display: flex; gap: 20px; margin-bottom: 20px; }
.form-group-half { flex: 1; }
.budget-inputs { display: flex; align-items: center; gap: 8px; }
.budget-separator { font-size: 16px; color: #999; }
.budget-select { flex: 1; }
.form-label { font-size: 14px; font-weight: 600; color: #333; margin-bottom: 8px; display: block; }
.required { color: #E62129; }
.text-right { text-align: right; }
.urgent-toggle { display: flex; gap: 12px; }
.urgent-option { padding: 8px 20px; font-size: 14px; border: 2px solid #D0D0D0; border-radius: 6px; cursor: pointer; transition: all 0.2s; background: #fff; color: #333; }
.urgent-option:hover { border-color: #E62129; background: #FFF0F0; }
.urgent-active { background: #E62129; border-color: #E62129; color: #fff; }

.timetable-section { margin: 20px 0; }
.timetable-title { font-size: 14px; font-weight: 600; color: #333; margin: 0 0 12px 0; }
.timetable { width: 100%; border-collapse: collapse; }
.timetable th { padding: 10px 8px; font-size: 13px; font-weight: 600; color: #333; text-align: center; border-bottom: 2px solid #D0D0D0; }
.timetable th:first-child { width: 60px; color: #E62129; }
.time-label { text-align: center; font-size: 13px; font-weight: 600; color: #E62129; padding: 8px; }
.slot-cell { text-align: center; padding: 8px; cursor: pointer; border: 2px solid #D0D0D0; transition: all 0.2s; }
.slot-cell:hover { background: #FFF0F0; }
.slot-selected { background: #E62129 !important; border-color: #E62129; }
.slot-selected .slot-icon { color: #fff; }
.slot-icon { font-size: 13px; color: transparent; font-weight: bold; }
.description-section { display: flex; flex-direction: column; margin-bottom: 20px; }
.description-label { font-size: 14px; font-weight: 500; color: #333; margin-bottom: 8px; }
.description-content { display: flex; flex-direction: column; gap: 20px; }
.form-actions { display: flex; justify-content: center; gap: 12px; margin-top: 20px; }
.empty-state { text-align: center; padding: 40px 0; color: #999; }
.empty-icon { font-size: 48px; margin-bottom: 12px; }

.msg-accordion { display: flex; flex-direction: column; gap: 10px; }
.msg-item {
  background: #fff;
  border-radius: 10px;
  border: 2px solid #1890FF;
  overflow: hidden;
  cursor: pointer;
  transition: box-shadow 0.3s, border-color 0.3s;
}
.msg-item:hover { border-color: #40a9ff; }
.msg-item.opened {
  border-color: #1890FF;
  box-shadow: 0 2px 12px rgba(24, 144, 255, 0.12);
}
.msg-item.read {
  border-color: #e0e0e0;
}
.msg-item.read .msg-header,
.msg-item.read .msg-title,
.msg-item.read .msg-preview { color: #bbb; }
.msg-item.read .msg-time { color: #d0d0d0; }
.msg-item.read .msg-expand-icon { color: #ddd; }
.msg-item.read .msg-dot { background: #ddd; }

.msg-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 20px;
  transition: background 0.25s;
}
.msg-header:hover { background: #f9fbff; }
.msg-item.opened .msg-header { background: #f0f7ff; }

.msg-header-main {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  min-width: 0;
}
.msg-header-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

.msg-dot {
  width: 7px; height: 7px;
  border-radius: 50%;
  background: #FF6B35;
  flex-shrink: 0;
}
.msg-title {
  font-size: 14px;
  font-weight: 600;
  color: #1a1a2e;
  white-space: nowrap;
  flex-shrink: 0;
}
.msg-sep {
  color: #ddd;
  font-size: 13px;
  flex-shrink: 0;
}
.msg-content-preview {
  font-size: 13px;
  color: #999;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  min-width: 0;
}
.msg-item.opened .msg-title { color: #1890FF; }

.msg-status-tag {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 4px;
  white-space: nowrap;
}
.msg-status-tag.unread {
  background: #FFF7E6;
  color: #FA8C16;
}
.msg-status-tag:not(.unread) {
  background: #f0f0f0;
  color: #bbb;
}

.msg-expand-icon {
  font-size: 11px;
  color: #bbb;
  transition: transform 0.35s cubic-bezier(0.4, 0, 0.2, 1);
  flex-shrink: 0;
}
.msg-item.opened .msg-expand-icon { transform: rotate(180deg); color: #1890FF; }

.msg-time {
  color: #999;
  font-size: 13px;
  white-space: nowrap;
}

.msg-detail {
  padding: 0 20px 20px;
  border-top: 1px solid #f0f0f0;
}
.msg-detail-row {
  display: flex;
  gap: 8px;
  font-size: 13px;
  padding: 5px 0;
}
.msg-label {
  color: #999;
  font-size: 12px;
  min-width: 40px;
  flex-shrink: 0;
  letter-spacing: 0.5px;
  text-transform: uppercase;
}
.msg-detail-body {
  font-size: 14px;
  color: #555;
  line-height: 1.8;
  padding: 12px;
  background: #fafafa;
  border-radius: 6px;
  margin-top: 4px;
  white-space: pre-wrap;
}

.msg-drawer-enter-active {
  animation: msgSlideIn 0.35s cubic-bezier(0.4, 0, 0.2, 1);
}
.msg-drawer-leave-active {
  animation: msgSlideOut 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}
@keyframes msgSlideIn {
  from { opacity: 0; max-height: 0; transform: translateY(-8px); }
  to { opacity: 1; max-height: 300px; transform: translateY(0); }
}
@keyframes msgSlideOut {
  from { opacity: 1; max-height: 300px; transform: translateY(0); }
  to { opacity: 0; max-height: 0; transform: translateY(-8px); }
}
.demand-list { display: flex; flex-direction: column; gap: 16px; }
.demand-item { display: flex; justify-content: space-between; padding: 20px; background: #FAFAFA; border-radius: 10px; border: 2px solid #D0D0D0; }
.demand-main { flex: 1; }
.demand-title { font-size: 16px; font-weight: 600; color: #1A1A1A; margin: 0 0 10px 0; }
.demand-meta { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }
.meta-tag { font-size: 13px; color: #595959; padding: 5px 12px; background: #F5F5F5; border-radius: 4px; white-space: nowrap; }
.demand-time { color: #999; background: transparent; padding: 5px 0; }
.demand-desc { margin: 0; font-size: 14px; color: #8C8C8C; line-height: 1.6; word-break: break-word; }
.demand-schedule { margin-top: 8px; font-size: 13px; color: #8C8C8C; }
.schedule-label { color: #595959; font-weight: 500; }
.schedule-content { color: #595959; }
.demand-sidebar { display: flex; flex-direction: column; align-items: flex-end; gap: 12px; margin-left: 24px; flex-shrink: 0; }
.demand-status { font-size: 14px; font-weight: 600; padding: 6px 16px; border-radius: 20px; }
.status-active { background: #E6F7FF; color: #1890FF; }
.status-pending { background: #FFF7E6; color: #FA8C16; }
.status-rejected { background: #FFF1F0; color: #FF4D4F; }
.status-done { background: #F6FFED; color: #52C41A; }
.status-cancel { background: #F5F5F5; color: #999; }
.status-draft { background: #F5F5F5; color: #999; }
.status-pending { background: #FFF7E6; color: #FA8C16; }
.status-rejected { background: #FFF1F0; color: #FF4D4F; }
.status-course { background: #F6FFED; color: #52C41A; }
.status-ended { background: #F5F5F5; color: #999; }
.demand-actions { display: flex; gap: 8px; }
.security-list { display: flex; flex-direction: column; gap: 12px; }
.security-item { display: flex; align-items: center; justify-content: space-between; padding: 14px 16px; border: 2px solid #D0D0D0; border-radius: 8px; cursor: pointer; transition: all 0.2s; }
.security-item:hover { background: #F8F9FA; }
.security-info { display: flex; align-items: center; gap: 10px; }
.security-icon { font-size: 18px; }
.security-text { font-size: 14px; color: #333; }
.security-value { font-size: 13px; color: #999; }
.security-arrow { font-size: 14px; color: #BDBDBD; }
.modal-mask { position: fixed; inset: 0; background: rgba(0,0,0,0.5); display: flex; align-items: center; justify-content: center; z-index: 1000; }
.modal-content { background: #fff; border-radius: 12px; width: 420px; max-width: 90%; }
.modal-header { display: flex; justify-content: space-between; align-items: center; padding: 20px 24px 0; }
.modal-header h3 { margin: 0; font-size: 18px; }
.close-btn { background: none; border: none; font-size: 24px; cursor: pointer; color: #999; }
.modal-body { padding: 24px; }

.modal-footer { display: flex; gap: 12px; padding: 0 24px 24px; }
</style>

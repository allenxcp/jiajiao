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

        <!-- 个人中心 Tab (保持不变) -->
        <div v-show="activeTopTab === 'profile'" class="tab-panel">
          <div class="status-card">
            <h3 class="card-title">我的状态</h3>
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
            <div class="status-content">
              <div v-if="statusLoading" class="status-loading">
                <div class="loading-spinner"></div>
                <p>加载中...</p>
              </div>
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
                    @click="expandedCourseId = expandedCourseId === item.id ? null : item.id"
                  >
                    <div class="msg-header">
                      <div class="msg-header-main">
                        <span class="msg-title">学生：{{ item.student_name || '学生' }}</span>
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
                        <div class="msg-detail-row"><span class="msg-label">学生</span>{{ item.student_name || '学生' }}</div>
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
              <div v-else-if="activeStatusTab === 'myAppointments'" class="status-panel">
                <div v-if="appointmentList.length === 0" class="empty-state"><div class="empty-icon">📅</div><p>暂无课程预约</p></div>
                <div v-else>
                  <div class="msg-accordion">
                    <div
                      v-for="item in paginatedAppointments"
                      :key="item.id"
                      :class="['msg-item', { opened: expandedAppointmentId === item.id }]"
                      @click="expandedAppointmentId = expandedAppointmentId === item.id ? null : item.id"
                    >
                      <div class="msg-header">
                        <div class="msg-header-main">
                          <span class="msg-title">学生：{{ item.student_name || '学生' }}</span>
                          <span class="msg-sep">|</span>
                          <span class="msg-content-preview">预约创建时间：{{ item.created_at_fmt || formatTime(item.created_at) }}</span>
                        </div>
                        <div class="msg-header-meta">
                          <div class="msg-actions" @click.stop>
                            <button 
                              v-if="item.status === 'pending'" 
                              @click="handleConfirm(item.id)" 
                              class="action-btn confirm-btn"
                            >确认</button>
                            <button 
                              v-if="item.status === 'pending'" 
                              @click="handleReject(item.id)" 
                              class="action-btn reject-btn"
                            >拒绝</button>
                          </div>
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
                          <div class="msg-detail-row"><span class="msg-label">学生</span>{{ item.student_name || '学生' }}</div>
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
                    <button :disabled="appointmentPage === 1" @click="goToAppointmentPage(appointmentPage - 1)" class="pagination-btn">上一页</button>
                    <span class="pagination-info">{{ appointmentPage }} / {{ totalAppointmentPages }}</span>
                    <button :disabled="appointmentPage === totalAppointmentPages" @click="goToAppointmentPage(appointmentPage + 1)" class="pagination-btn">下一页</button>
                  </div>
                </div>
              </div>
              <div v-else-if="activeStatusTab === 'favorites'" class="status-panel">
                <div class="empty-state"><div class="empty-icon">⭐</div><p>暂无收藏</p></div>
              </div>
              <div v-else-if="activeStatusTab === 'orders'" class="status-panel">
                <div v-if="orderList.length === 0" class="empty-state"><div class="empty-icon">📝</div><p>暂无订单</p></div>
                <div v-else>
                  <div class="msg-accordion">
                    <div
                      v-for="item in paginatedOrders"
                      :key="item.id"
                      :class="['msg-item', { opened: expandedOrderId === item.id }]"
                      @click="expandedOrderId = expandedOrderId === item.id ? null : item.id"
                    >
                      <div class="msg-header">
                        <div class="msg-header-main">
                          <span class="msg-title">{{ item.title || '订单' }}</span>
                          <span class="msg-sep">|</span>
                          <span class="msg-content-preview">{{ item.detail || '' }}</span>
                        </div>
                        <div class="msg-header-meta">
                          <span class="course-status status-active">{{ item.status || '进行中' }}</span>
                          <span class="msg-time">{{ formatTime(item.created_at) }}</span>
                          <span class="msg-expand-icon">▼</span>
                        </div>
                      </div>
                      <transition name="msg-drawer">
                        <div v-if="expandedOrderId === item.id" class="msg-detail">
                          <div class="msg-detail-row"><span class="msg-label">标题</span>{{ item.title || '订单' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">状态</span>{{ item.status || '进行中' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">详情</span>{{ item.detail || '-' }}</div>
                          <div class="msg-detail-row"><span class="msg-label">时间</span>{{ formatTime(item.created_at) }}</div>
                        </div>
                      </transition>
                    </div>
                  </div>
                  <div v-if="totalOrderPages > 1" class="pagination-bar">
                    <button :disabled="orderPage === 1" @click="goToOrderPage(orderPage - 1)" class="pagination-btn">上一页</button>
                    <span class="pagination-info">{{ orderPage }} / {{ totalOrderPages }}</span>
                    <button :disabled="orderPage === totalOrderPages" @click="goToOrderPage(orderPage + 1)" class="pagination-btn">下一页</button>
                  </div>
                </div>
              </div>
              <div v-else-if="activeStatusTab === 'messages'" class="status-panel">
                <div v-if="messages.length === 0" class="empty-state"><div class="empty-icon">💬</div><p>暂无新消息</p></div>
                <div v-else>
                  <div class="msg-accordion">
                    <div
                      v-for="item in paginatedMessages"
                      :key="item.id"
                      :class="['msg-item', { opened: expandedMsgId === item.id }]"
                      @click="openMessage(item)"
                    >
                      <div class="msg-header">
                        <div class="msg-header-main">
                          <span class="msg-title">{{ truncate(item.title, 14) }}</span>
                          <span class="msg-sep">|</span>
                          <span class="msg-content-preview">{{ truncate(item.content, 28) }}</span>
                        </div>
                        <div class="msg-header-meta">
                          <span class="course-status" :class="{ 'status-pending': !item.is_read, 'status-cancel': item.is_read }">{{ item.is_read ? '已读' : '未读' }}</span>
                          <span class="msg-time">{{ item.created_at?.replace('T',' ').substring(11,19) }}</span>
                          <span class="msg-expand-icon">▼</span>
                        </div>
                      </div>
                      <transition name="msg-drawer">
                        <div v-if="expandedMsgId === item.id" class="msg-detail">
                          <div class="msg-detail-row"><span class="msg-label">标题</span>{{ item.title }}</div>
                          <div class="msg-detail-row"><span class="msg-label">时间</span>{{ item.created_at?.replace('T',' ').substring(0,19) }}</div>
                          <div class="msg-detail-row"><span class="msg-label">发送者</span>系统通知</div>
                          <div class="msg-detail-row"><span class="msg-label">内容</span>{{ item.content || '-' }}</div>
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

        <!-- 我的资料 Tab - BOSS直聘风格 -->
        <div v-show="activeTopTab === 'info'" class="info-tab-panel">
          <div class="resume-layout">
            <!-- 左侧导航 -->
            <aside class="resume-sidebar">
              <div class="completeness-card">
                <div class="completeness-title">简历完善度</div>
                <div class="completeness-bar">
                  <div class="completeness-fill" :style="{ width: completenessPercent + '%' }"></div>
                </div>
                <div class="completeness-text">{{ completenessPercent }}%</div>
              </div>
              <nav class="resume-nav">
                <a 
                  v-for="item in resumeNav" 
                  :key="item.key"
                  :class="['resume-nav-item', { active: activeResumeSection === item.key }]"
                  @click="activeResumeSection = item.key"
                >
                  <span class="nav-icon">{{ item.icon }}</span>
                  <span class="nav-label">{{ item.label }}</span>
                </a>
              </nav>
            </aside>

            <!-- 右侧内容区 -->
            <div class="resume-content">
              <!-- 基本信息 -->
              <section v-show="activeResumeSection === 'basic'" class="resume-section">
                <div class="section-header">
                  <h2 class="section-title">基本信息</h2>
                </div>
                <div class="section-body">
                  <div class="avatar-section">
                    <div class="avatar-wrapper">
                      <div class="avatar-img" :style="{ backgroundImage: store.user?.avatar ? `url(${store.user.avatar})` : '' }">
                        <span v-if="!store.user?.avatar">{{ displayName[0]?.toUpperCase() }}</span>
                      </div>
                      <label class="avatar-edit-btn">
                        <input type="file" accept="image/*" @change="handleAvatarUpload" />
                        修改头像
                      </label>
                    </div>
                  </div>
                  <div class="form-row form-row-name">
                    <div class="name-group">
                      <div class="form-item">
                        <Input v-model="profileForm.surname" label="姓" placeholder="请输入姓" />
                      </div>
                      <div class="form-item">
                        <label class="form-label name-label-row">
                          <span>名</span>
                          <label class="checkbox-label">
                            <input type="checkbox" v-model="profileForm.use_teacher_title" />
                            <span class="checkbox-text">显示为"X老师"</span>
                          </label>
                        </label>
                        <Input v-model="profileForm.given_name" placeholder="请输入名" />
                      </div>
                    </div>
                    <div class="form-item">
                      <Input :model-value="store.user?.phone || ''" label="手机号" placeholder="未绑定" disabled />
                    </div>
                  </div>
                  <div class="form-row">
                    <div class="form-item">
                      <RadioGroup 
                        v-model="profileForm.gender" 
                        label="性别" 
                        :options="[{ value: 'male', label: '男' }, { value: 'female', label: '女' }]" 
                      />
                    </div>
                    <div class="form-item">
                      <Select 
                        v-model="profileForm.birth_year" 
                        label="出生年份" 
                        placeholder="请选择"
                        :options="birthYears.map(y => ({ value: String(y), label: String(y) }))" 
                      />
                    </div>
                  </div>
                  <div class="form-row">
                    <div class="form-item">
                      <Select 
                        v-model="profileForm.province" 
                        label="省份" 
                        placeholder="请选择省份"
                        :options="provinces.map(p => ({ value: p.name, label: p.name }))" 
                        @change="onProvinceChange"
                      />
                    </div>
                    <div class="form-item">
                      <Select 
                        v-model="profileForm.city" 
                        label="城市" 
                        placeholder="请选择城市"
                        :options="currentCities.map(c => ({ value: c, label: c }))" 
                      />
                    </div>
                  </div>
                  <div class="form-actions">
                    <Button variant="primary" @click="saveAllProfile">保存</Button>
                  </div>
                </div>
              </section>

              <!-- 教学信息 -->
              <section v-show="activeResumeSection === 'teaching'" class="resume-section">
                <div class="section-header">
                  <h2 class="section-title">教学信息</h2>
                </div>
                <div class="section-body">
                  <div class="form-item full-width">
                    <Tag 
                      v-model="teachingForm.subjects" 
                      label="授课科目 <span class='label-hint'>(可多选)</span>" 
                      :options="subjectOptions" 
                    />
                  </div>
                  <div class="form-item full-width">
                    <Tag 
                      v-model="teachingForm.grades" 
                      label="授课年级" 
                      hint="可多选"
                      :options="gradeOptions" 
                    />
                  </div>
                  <div class="form-row">
                    <div class="form-item">
                      <label class="form-label">每节课价格范围（元/时）</label>
                      <div class="price-range">
                        <Select 
                          v-model="teachingForm.price_min" 
                          placeholder="起"
                          :options="priceOptionsRange.map(v => ({ value: String(v), label: String(v) }))"
                          class="price-select"
                        />
                        <span class="price-sep">-</span>
                        <Select 
                          v-model="teachingForm.price_max" 
                          placeholder="止"
                          :options="priceOptionsRange.map(v => ({ value: String(v), label: String(v) }))"
                          class="price-select"
                        />
                      </div>
                    </div>
                    <div class="form-item">
                      <Select 
                        v-model="teachingForm.teaching_years" 
                        label="教龄 (年)" 
                        placeholder="请选择"
                        :options="[
                          { value: '', label: '请选择' },
                          { value: '1', label: '1年' },
                          { value: '2', label: '2年' },
                          { value: '3', label: '3年' },
                          { value: '5', label: '5年' },
                          { value: '10', label: '10年' },
                          { value: '15', label: '10年以上' }
                        ]" 
                      />
                    </div>
                  </div>
                  <div class="form-row">
                    <div class="form-item">
                      <RadioGroup 
                        v-model="teachingForm.teach_type" 
                        label="授课方式" 
                        :options="[
                          { value: '线上', label: '线上' },
                          { value: '线下', label: '线下' },
                          { value: '线上线下均可', label: '线上线下均可' }
                        ]" 
                      />
                    </div>
                  </div>
                  <div class="form-item full-width">
                    <label class="form-label">可排课时间段 <span class="label-hint">(可多选)</span></label>
                    <div class="time-table">
                      <div class="time-table-header">
                        <div class="time-table-cell time-label-header">时间</div>
                        <div class="time-table-cell" v-for="day in weekDays" :key="day">{{ day }}</div>
                      </div>
                      <div class="time-table-row" v-for="slot in timeSlots" :key="slot.value">
                        <div class="time-table-cell time-label">{{ slot.label }}</div>
                        <div 
                          v-for="day in weekDays" 
                          :key="day + slot.value"
                          :class="['time-table-cell time-checkbox-cell', teachingForm.available_times.includes(day + slot.value) ? 'checked' : '']"
                          @click="toggleTime(day + slot.value)"
                        >
                          <span v-if="teachingForm.available_times.includes(day + slot.value)" class="check-mark">✓</span>
                        </div>
                      </div>
                    </div>
                  </div>
                  <div class="form-actions">
                    <Button variant="primary" @click="saveAllProfile">保存</Button>
                  </div>
                </div>
              </section>

              <!-- 学历信息 -->
              <section v-show="activeResumeSection === 'education'" class="resume-section">
                <div class="section-header">
                  <h2 class="section-title">学历信息</h2>
                </div>
                <div class="section-body">
                  <div class="form-row">
                    <div class="form-item">
                      <Input v-model="eduForm.school" label="毕业院校" placeholder="请输入院校名称" />
                    </div>
                    <div class="form-item">
                      <Select 
                        v-model="eduForm.degree" 
                        label="学历" 
                        placeholder="请选择"
                        :options="[
                          { value: '', label: '请选择' },
                          { value: '本科', label: '本科' },
                          { value: '硕士', label: '硕士' },
                          { value: '博士', label: '博士' }
                        ]" 
                      />
                    </div>
                  </div>
                  <div class="form-row">
                    <div class="form-item">
                      <Input v-model="eduForm.major" label="专业" placeholder="请输入专业名称" />
                    </div>
                    <div class="form-item">
                      <Select 
                        v-model="eduForm.graduation_year" 
                        label="毕业年份" 
                        placeholder="请选择"
                        :options="gradYears.map(y => ({ value: String(y), label: String(y) }))" 
                      />
                    </div>
                  </div>
                  <div class="form-item full-width">
                    <label class="form-label">学历证书 <span class="label-hint">(最多3张)</span></label>
                    <div class="image-upload-group">
                      <div v-for="(img, idx) in educationImages" :key="idx" class="uploaded-image">
                        <img :src="img" />
                        <button class="image-delete" @click="educationImages.splice(idx, 1)">×</button>
                      </div>
                      <label v-if="educationImages.length < 3" class="upload-trigger">
                        <input type="file" accept="image/*" class="hidden-input" @change="handleMultiUpload('education', $event)" />
                        <span class="upload-plus">+</span>
                        <span class="upload-desc">上传</span>
                      </label>
                    </div>
                  </div>
                  <div class="form-actions">
                    <Button variant="primary" @click="saveAllProfile">保存</Button>
                  </div>
                </div>
              </section>

              <!-- 个人简介 -->
              <section v-show="activeResumeSection === 'intro'" class="resume-section">
                <div class="section-header">
                  <h2 class="section-title">个人简介</h2>
                </div>
                <div class="section-body">
                  <div class="form-item full-width">
                    <Textarea v-model="introForm.advantage" label="个人优势 / 教学风格" placeholder="请描述您的教学风格、个人优势、教学理念等，让家长更了解您" :maxlength="500" />
                  </div>
                  <div class="form-item full-width">
                    <Textarea v-model="introForm.teaching_cases" label="教学案例" placeholder="请分享您的教学案例，如：学生成绩提升案例、学习方法指导案例、备考经验等" :maxlength="1000" />
                  </div>
                  <div class="form-item full-width">
                    <label class="form-label">教学成果展示 <span class="label-hint">(最多10张)</span></label>
                    <div class="image-upload-group">
                      <div v-for="(img, idx) in experienceImages" :key="idx" class="uploaded-image">
                        <img :src="img" />
                        <button class="image-delete" @click="experienceImages.splice(idx, 1)">×</button>
                      </div>
                      <label v-if="experienceImages.length < 10" class="upload-trigger">
                        <input type="file" accept="image/*" class="hidden-input" @change="handleMultiUpload('experience', $event)" />
                        <span class="upload-plus">+</span>
                        <span class="upload-desc">上传</span>
                      </label>
                    </div>
                  </div>
                  <div class="form-actions">
                    <Button variant="primary" @click="saveAllProfile">保存</Button>
                  </div>
                </div>
              </section>

              <!-- 实名认证 -->
              <section v-show="activeResumeSection === 'verify'" class="resume-section">
                <div class="section-header">
                  <h2 class="section-title">实名认证</h2>
                </div>
                <div v-if="auditStatus" class="audit-status-bar" :class="auditStatus">
                  <span class="audit-icon">{{ auditStatus === 'approved' ? '✓' : auditStatus === 'rejected' ? '✗' : '⏳' }}</span>
                  <span class="audit-text">{{ auditStatusText }}</span>
                  <span v-if="auditRemark" class="audit-remark">{{ auditRemark }}</span>
                </div>
                <div class="section-body">
                  <div class="form-row">
                    <div class="form-item">
                      <Input v-model="verifyForm.username" label="姓名 <span style='color:#E62129'>(必填)</span>" placeholder="请输入真实姓名" />
                    </div>
                    <div class="form-item">
                      <Select 
                        v-model="verifyForm.id_type" 
                        label="证件类型 <span style='color:#E62129'>(必填)</span>" 
                        placeholder="请选择"
                        :options="[
                          { value: 'id_card', label: '身份证' },
                          { value: 'passport', label: '护照' },
                          { value: 'other', label: '其他证件' }
                        ]" 
                        @change="verifyIdError = ''"
                      />
                    </div>
                  </div>
                  <div class="form-row">
                    <div class="form-item full-width">
                      <Input v-model="verifyForm.id_number" label="证件号码" required placeholder="请输入证件号码" :error="verifyIdError" @blur="validateIdNumber" />
                    </div>
                  </div>
                  <div class="form-row">
                    <div class="form-item">
                      <label class="form-label">证件正面 <span style="color:#E62129">(必填)</span></label>
                      <div class="id-card-upload" @click="$refs.frontInput?.click()">
                        <input type="file" ref="frontInput" accept="image/*" class="hidden-input" @change="handleIdUpload('front', $event)" />
                        <div v-if="verifyForm.front_image" class="id-preview">
                          <img :src="verifyForm.front_image" />
                          <button class="image-delete" @click.stop="verifyForm.front_image = ''">×</button>
                        </div>
                        <div v-else class="id-placeholder">
                          <span class="id-plus">+</span>
                          <span>上传正面</span>
                        </div>
                      </div>
                    </div>
                    <div class="form-item">
                      <label class="form-label">证件反面 <span style="color:#E62129">(必填)</span></label>
                      <div class="id-card-upload" @click="$refs.backInput?.click()">
                        <input type="file" ref="backInput" accept="image/*" class="hidden-input" @change="handleIdUpload('back', $event)" />
                        <div v-if="verifyForm.back_image" class="id-preview">
                          <img :src="verifyForm.back_image" />
                          <button class="image-delete" @click.stop="verifyForm.back_image = ''">×</button>
                        </div>
                        <div v-else class="id-placeholder">
                          <span class="id-plus">+</span>
                          <span>上传反面</span>
                        </div>
                      </div>
                    </div>
                  </div>
                  <div class="form-actions">
                    <Button variant="primary" @click="submitVerification">提交认证</Button>
                  </div>
                </div>
              </section>

              <!-- 账号安全 -->
              <section v-show="activeResumeSection === 'security'" class="resume-section">
                <div class="section-header">
                  <h2 class="section-title">账号安全</h2>
                </div>
                <div class="section-body">
                  <div class="security-list">
                    <div class="security-item">
                      <div class="security-left">
                        <span class="security-icon">📱</span>
                        <div>
                          <div class="security-name">绑定手机</div>
                          <div class="security-desc">{{ store.user?.phone || '未绑定' }}</div>
                        </div>
                      </div>
                      <span class="security-tag">{{ store.user?.phone ? '已绑定' : '去绑定' }}</span>
                    </div>
                    <div class="security-item">
                      <div class="security-left">
                        <span class="security-icon">📧</span>
                        <div>
                          <div class="security-name">绑定邮箱</div>
                          <div class="security-desc">{{ store.user?.email || '未绑定' }}</div>
                        </div>
                      </div>
                      <span class="security-tag">{{ store.user?.email ? '已绑定' : '去绑定' }}</span>
                    </div>
                  </div>
                </div>
              </section>
            </div>
          </div>
        </div>

      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted, watch } from 'vue'
import { useUserStore } from '@/stores/user'
import { userApi } from '@/api/user'
import { orderApi } from '@/api/order'
import { appointmentApi } from '@/api/appointment'
import request from '@/api/request'
import Button from '@/components/shared/Button.vue'
import Input from '@/components/shared/Input.vue'
import Select from '@/components/shared/Select.vue'
import RadioGroup from '@/components/shared/RadioGroup.vue'
import Tag from '@/components/shared/Tag.vue'
import Textarea from '@/components/shared/Textarea.vue'
import { useMessages } from '@/composables/useMessages'
import { useStats } from '@/composables/useStats'
import { useCourses } from '@/composables/useCourses'

const store = useUserStore()
const activeTopTab = ref('profile')
const topTabs = [{ key: 'profile', label: '个人中心' }, { key: 'info', label: '我的资料' }]
const activeStatusTab = ref('courses')
const orderList = ref<any[]>([])
const appointmentList = ref<any[]>([])
const showChangePwdModal = ref(false)
const pwdForm = ref({ old_password: '', new_password: '', confirm_password: '' })
const expandedCourseId = ref<string | null>(null)
const expandedAppointmentId = ref<string | null>(null)
const expandedOrderId = ref<string | null>(null)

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

const orderPage = ref(1)
const orderPageSize = 5
const paginatedOrders = computed(() => {
  const start = (orderPage.value - 1) * orderPageSize
  const end = start + orderPageSize
  return orderList.value.slice(start, end)
})
const totalOrderPages = computed(() => Math.ceil(orderList.value.length / orderPageSize))

function goToOrderPage(page: number) {
  if (page >= 1 && page <= totalOrderPages.value) {
    orderPage.value = page
    expandedOrderId.value = null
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

const { messages, expandedMsgId, loadMessages, openMessage, truncate } = useMessages()
const { stats, loadStats } = useStats()
const { statusLoading, courseList, loadCourses } = useCourses()
const profileForm = reactive({ surname: '', given_name: '', use_teacher_title: false, username: '', gender: '', birth_year: '', province: '', city: '' })
const teachingForm = reactive({ subjects: [] as string[], grades: [] as string[], price_min: null as string | null, price_max: null as string | null, teaching_years: null as number | null, teach_type: '', available_times: [] as string[] })
const eduForm = reactive({ school: '', degree: '', major: '', graduation_year: '' })
const introForm = reactive({ advantage: '', teaching_cases: '' })
const verifyForm = reactive({ username: '', id_type: 'id_card', id_number: '', front_image: '', back_image: '' })
const verifyIdError = ref('')
const auditStatus = ref('')
const auditRemark = ref('')

const auditStatusText = computed(() => {
  const map: Record<string, string> = {
    'pending': '待审核',
    'approved': '已通过',
    'rejected': '已拒绝'
  }
  return map[auditStatus.value] || ''
})

function validateIdNumber() {
  verifyIdError.value = ''
  const num = verifyForm.id_number.trim()
  if (!num) return true
  const type = verifyForm.id_type
  if (type === 'id_card') {
    if (!/^\d{17}[\dXx]$/.test(num)) { verifyIdError.value = '身份证号应为18位，末位可为X'; return false }
    if (num.length !== 18) { verifyIdError.value = '身份证号长度不正确'; return false }
    const weights = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
    const checkCodes = '10X98765432'
    let sum = 0
    for (let i = 0; i < 17; i++) sum += parseInt(num[i]) * weights[i]
    if (checkCodes[sum % 11] !== num[17].toUpperCase()) { verifyIdError.value = '身份证号校验码不正确'; return false }
  } else if (type === 'passport') {
    if (!/^[A-Za-z]\d{6,9}$/.test(num)) { verifyIdError.value = '护照号格式不正确（字母开头+6~9位数字）'; return false }
  }
  return true
}
const educationImages = ref<string[]>([])
const experienceImages = ref<string[]>([])
const activeResumeSection = ref('basic')

const subjectOptions = ['数学','英语','物理','化学','语文','编程','生物','历史','地理','政治','音乐','美术','体育']
const gradeOptions = ['学龄前', '小学一年级', '小学二年级', '小学三年级', '小学四年级', '小学五年级', '小学六年级', '初一', '初二', '初三', '高一', '高二', '高三']
const priceOptionsRange = Array.from({ length: 50 }, (_, i) => (i + 1) * 10)

const weekDays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const timeSlots = [
  { label: '上午', value: '上午' },
  { label: '下午', value: '下午' },
  { label: '晚上', value: '晚上' },
]

const provinces = [
  { name: '北京市', cities: ['东城区', '西城区', '朝阳区', '海淀区', '丰台区', '石景山区', '通州区', '顺义区', '房山区', '大兴区', '昌平区', '怀柔区', '平谷区', '密云区', '延庆区'] },
  { name: '天津市', cities: ['和平区', '河东区', '河西区', '南开区', '河北区', '红桥区', '东丽区', '西青区', '津南区', '北辰区', '武清区', '宝坻区', '滨海新区', '宁河区', '静海区', '蓟州区'] },
  { name: '河北省', cities: ['石家庄市', '唐山市', '秦皇岛市', '邯郸市', '邢台市', '保定市', '张家口市', '承德市', '沧州市', '廊坊市', '衡水市'] },
  { name: '山西省', cities: ['太原市', '大同市', '阳泉市', '长治市', '晋城市', '朔州市', '晋中市', '运城市', '忻州市', '临汾市', '吕梁市'] },
  { name: '内蒙古自治区', cities: ['呼和浩特市', '包头市', '乌海市', '赤峰市', '通辽市', '鄂尔多斯市', '呼伦贝尔市', '巴彦淖尔市', '乌兰察布市', '兴安盟', '锡林郭勒盟', '阿拉善盟'] },
  { name: '辽宁省', cities: ['沈阳市', '大连市', '鞍山市', '抚顺市', '本溪市', '丹东市', '锦州市', '营口市', '阜新市', '辽阳市', '盘锦市', '铁岭市', '朝阳市', '葫芦岛市'] },
  { name: '吉林省', cities: ['长春市', '吉林市', '四平市', '辽源市', '通化市', '白山市', '松原市', '白城市', '延边朝鲜族自治州'] },
  { name: '黑龙江省', cities: ['哈尔滨市', '齐齐哈尔市', '鸡西市', '鹤岗市', '双鸭山市', '大庆市', '伊春市', '佳木斯市', '七台河市', '牡丹江市', '黑河市', '绥化市', '大兴安岭地区'] },
  { name: '上海市', cities: ['黄浦区', '徐汇区', '长宁区', '静安区', '普陀区', '虹口区', '杨浦区', '闵行区', '宝山区', '嘉定区', '浦东新区', '金山区', '松江区', '青浦区', '奉贤区', '崇明区'] },
  { name: '江苏省', cities: ['南京市', '无锡市', '徐州市', '常州市', '苏州市', '南通市', '连云港市', '淮安市', '盐城市', '扬州市', '镇江市', '泰州市', '宿迁市'] },
  { name: '浙江省', cities: ['杭州市', '宁波市', '温州市', '嘉兴市', '湖州市', '绍兴市', '金华市', '衢州市', '舟山市', '台州市', '丽水市'] },
  { name: '安徽省', cities: ['合肥市', '芜湖市', '蚌埠市', '淮南市', '马鞍山市', '淮北市', '铜陵市', '安庆市', '黄山市', '滁州市', '阜阳市', '宿州市', '六安市', '亳州市', '池州市', '宣城市'] },
  { name: '福建省', cities: ['福州市', '厦门市', '莆田市', '三明市', '泉州市', '漳州市', '南平市', '龙岩市', '宁德市'] },
  { name: '江西省', cities: ['南昌市', '景德镇市', '萍乡市', '九江市', '新余市', '鹰潭市', '赣州市', '吉安市', '宜春市', '抚州市', '上饶市'] },
  { name: '山东省', cities: ['济南市', '青岛市', '淄博市', '枣庄市', '东营市', '烟台市', '潍坊市', '济宁市', '泰安市', '威海市', '日照市', '临沂市', '德州市', '聊城市', '滨州市', '菏泽市'] },
  { name: '河南省', cities: ['郑州市', '开封市', '洛阳市', '平顶山市', '安阳市', '鹤壁市', '新乡市', '焦作市', '濮阳市', '许昌市', '漯河市', '三门峡市', '南阳市', '商丘市', '信阳市', '周口市', '驻马店市'] },
  { name: '湖北省', cities: ['武汉市', '黄石市', '十堰市', '宜昌市', '襄阳市', '鄂州市', '荆门市', '孝感市', '荆州市', '黄冈市', '咸宁市', '随州市', '恩施土家族苗族自治州', '仙桃市', '潜江市', '天门市'] },
  { name: '湖南省', cities: ['长沙市', '株洲市', '湘潭市', '衡阳市', '邵阳市', '岳阳市', '常德市', '张家界市', '益阳市', '郴州市', '永州市', '怀化市', '娄底市', '湘西土家族苗族自治州'] },
  { name: '广东省', cities: ['广州市', '韶关市', '深圳市', '珠海市', '汕头市', '佛山市', '江门市', '湛江市', '茂名市', '肇庆市', '惠州市', '梅州市', '汕尾市', '河源市', '阳江市', '清远市', '东莞市', '中山市', '潮州市', '揭阳市', '云浮市'] },
  { name: '广西壮族自治区', cities: ['南宁市', '柳州市', '桂林市', '梧州市', '北海市', '防城港市', '钦州市', '贵港市', '玉林市', '百色市', '贺州市', '河池市', '来宾市', '崇左市'] },
  { name: '海南省', cities: ['海口市', '三亚市', '三沙市', '儋州市', '五指山市', '文昌市', '琼海市', '万宁市', '东方市'] },
  { name: '重庆市', cities: ['万州区', '涪陵区', '渝中区', '大渡口区', '江北区', '沙坪坝区', '九龙坡区', '南岸区', '北碚区', '綦江区', '大足区', '渝北区', '巴南区', '黔江区', '长寿区', '江津区', '合川区', '永川区', '南川区', '璧山区', '铜梁区', '潼南区', '荣昌区', '开州区', '梁平区', '武隆区'] },
  { name: '四川省', cities: ['成都市', '自贡市', '攀枝花市', '泸州市', '德阳市', '绵阳市', '广元市', '遂宁市', '内江市', '乐山市', '南充市', '眉山市', '宜宾市', '广安市', '达州市', '雅安市', '巴中市', '资阳市', '阿坝藏族羌族自治州', '甘孜藏族自治州', '凉山彝族自治州'] },
  { name: '贵州省', cities: ['贵阳市', '六盘水市', '遵义市', '安顺市', '毕节市', '铜仁市', '黔西南布依族苗族自治州', '黔东南苗族侗族自治州', '黔南布依族苗族自治州'] },
  { name: '云南省', cities: ['昆明市', '曲靖市', '玉溪市', '保山市', '昭通市', '丽江市', '普洱市', '临沧市', '楚雄彝族自治州', '红河哈尼族彝族自治州', '文山壮族苗族自治州', '西双版纳傣族自治州', '大理白族自治州', '德宏傣族景颇族自治州', '怒江傈僳族自治州', '迪庆藏族自治州'] },
  { name: '西藏自治区', cities: ['拉萨市', '日喀则市', '昌都市', '林芝市', '山南市', '那曲市', '阿里地区'] },
  { name: '陕西省', cities: ['西安市', '铜川市', '宝鸡市', '咸阳市', '渭南市', '延安市', '汉中市', '榆林市', '安康市', '商洛市'] },
  { name: '甘肃省', cities: ['兰州市', '嘉峪关市', '金昌市', '白银市', '天水市', '酒泉市', '张掖市', '武威市', '定西市', '陇南市', '平凉市', '庆阳市', '临夏回族自治州', '甘南藏族自治州'] },
  { name: '青海省', cities: ['西宁市', '海东市', '海北藏族自治州', '黄南藏族自治州', '海南藏族自治州', '果洛藏族自治州', '玉树藏族自治州', '海西蒙古族藏族自治州'] },
  { name: '宁夏回族自治区', cities: ['银川市', '石嘴山市', '吴忠市', '固原市', '中卫市'] },
  { name: '新疆维吾尔自治区', cities: ['乌鲁木齐市', '克拉玛依市', '吐鲁番市', '哈密市', '昌吉回族自治州', '博尔塔拉蒙古自治州', '巴音郭楞蒙古自治州', '阿克苏地区', '克孜勒苏柯尔克孜自治州', '喀什地区', '和田地区', '伊犁哈萨克自治州', '塔城地区', '阿勒泰地区'] },
]

const currentCities = computed(() => {
  const province = provinces.find(p => p.name === profileForm.province)
  return province ? province.cities : []
})

function onProvinceChange() {
  profileForm.city = ''
}

const resumeNav = [
  { key: 'basic', icon: '👤', label: '基本信息' },
  { key: 'teaching', icon: '📖', label: '教学信息' },
  { key: 'education', icon: '🎓', label: '学历信息' },
  { key: 'intro', icon: '💡', label: '个人简介' },
  { key: 'verify', icon: '✅', label: '实名认证' },
  { key: 'security', icon: '🔐', label: '账号安全' },
]

const birthYears = computed(() => {
  const years = []
  for (let y = new Date().getFullYear() - 60; y <= new Date().getFullYear() - 18; y++) years.push(y)
  return years.reverse()
})
const gradYears = computed(() => {
  const years = []
  for (let y = new Date().getFullYear(); y >= 1980; y--) years.push(y)
  return years
})

const completenessPercent = computed(() => {
  // 按字段数计算：已填字段 / 总字段 * 100%
  const fields = [
    profileForm.surname, profileForm.given_name, profileForm.gender, profileForm.birth_year,
    profileForm.province, profileForm.city,
    teachingForm.subjects.length > 0 ? '1' : '', teachingForm.grades.length > 0 ? '1' : '',
    teachingForm.price_min, teachingForm.price_max, teachingForm.teaching_years,
    teachingForm.teach_type, teachingForm.available_times.length > 0 ? '1' : '',
    eduForm.school, eduForm.degree, eduForm.major, eduForm.graduation_year,
    introForm.advantage, introForm.teaching_cases,
    verifyForm.username, verifyForm.id_number, verifyForm.front_image, verifyForm.back_image,
    educationImages.value.length > 0 ? '1' : '', experienceImages.value.length > 0 ? '1' : '',
  ]
  const filled = fields.filter(f => f !== '' && f !== null && f !== undefined && f !== 0).length
  return Math.round(filled / fields.length * 100)
})

const displayName = computed(() => {
  if (profileForm.use_teacher_title && profileForm.surname) return `${profileForm.surname}老师`
  if (profileForm.surname && profileForm.given_name) return profileForm.surname + profileForm.given_name
  return store.user?.username || store.user?.phone || '用户'
})
const statusTabs = computed(() => [
  { key: 'courses', icon: '📚', count: courseList.value.length, label: '进行中课程' },
  { key: 'myAppointments', icon: '📅', count: appointmentList.value.length, label: '待确认课程' },
  { key: 'favorites', icon: '⭐', count: 0, label: '收藏' },
  { key: 'orders', icon: '📝', count: orderList.value.length, label: '订单' },
  { key: 'messages', icon: '💬', count: messages.value.filter(m => !m.is_read).length, label: '消息通知' },
])

function toggleSubject(s: string) {
  const idx = teachingForm.subjects.indexOf(s)
  if (idx >= 0) teachingForm.subjects.splice(idx, 1)
  else teachingForm.subjects.push(s)
}
function toggleGrade(g: string) {
  const idx = teachingForm.grades.indexOf(g)
  if (idx >= 0) teachingForm.grades.splice(idx, 1)
  else teachingForm.grades.push(g)
}
function toggleTime(value: string) {
  const idx = teachingForm.available_times.indexOf(value)
  if (idx >= 0) teachingForm.available_times.splice(idx, 1)
  else teachingForm.available_times.push(value)
}

onMounted(() => { loadUserInfo(); loadStats(); loadCourses(); loadMessages(); loadAppointments(); loadOrders() })
watch(activeStatusTab, async (tab) => {
  expandedCourseId.value = null
  expandedAppointmentId.value = null
  expandedOrderId.value = null
  expandedMsgId.value = null
  if (tab === 'courses') await loadCourses()
  else if (tab === 'myAppointments') await loadAppointments()
  else if (tab === 'orders') await loadOrders()
})

async function loadAppointments() { try { const res = await appointmentApi.getList(); const all = res.results || res || []; appointmentList.value = all.filter(item => item.status !== 'confirmed') } catch (e) { console.error(e) } }

async function handleConfirm(id: string) {
  try {
    await appointmentApi.confirm(id)
    await loadAppointments()
    alert('预约已确认')
  } catch (e) {
    console.error(e)
    alert('确认失败')
  }
}

async function handleReject(id: string) {
  const reason = prompt('请输入拒绝原因（可选）：')
  try {
    await appointmentApi.cancel(id, reason || '')
    await loadAppointments()
    alert('预约已拒绝')
  } catch (e) {
    console.error(e)
    alert('拒绝失败')
  }
}

async function loadUserInfo() {
  try {
    const data = await userApi.getMe() || {}
    console.log('loadUserInfo data:', data)
    console.log('teach_type:', data.teach_type, typeof data.teach_type)
    const username = data.username || ''
    profileForm.username = username
    if (username && username.length >= 2) {
      profileForm.surname = username[0]
      profileForm.given_name = username.slice(1)
    }
    profileForm.use_teacher_title = data.use_teacher_title || false
    profileForm.gender = data.gender || ''
    profileForm.birth_year = data.birth_year || ''
    profileForm.province = data.province || ''
    profileForm.city = data.city || ''
    teachingForm.subjects = Array.isArray(data.subjects) ? data.subjects : (typeof data.subjects === 'string' ? JSON.parse(data.subjects || '[]') : [])
    teachingForm.grades = Array.isArray(data.grade_levels) ? data.grade_levels : (typeof data.grade_levels === 'string' ? JSON.parse(data.grade_levels || '[]') : [])
    teachingForm.price_min = data.price_min ? String(parseInt(data.price_min)) : null
    teachingForm.price_max = data.price_max ? String(parseInt(data.price_max)) : null
    teachingForm.teaching_years = data.teaching_years || ''
    teachingForm.teach_type = data.teach_type || ''
    teachingForm.available_times = Array.isArray(data.available_times) ? data.available_times : (typeof data.available_times === 'string' ? JSON.parse(data.available_times || '[]') : [])
    eduForm.school = data.graduate_school || ''
    eduForm.degree = data.education || ''
    eduForm.major = data.major || ''
    eduForm.graduation_year = data.graduation_year || ''
    introForm.advantage = data.introduction || ''
    introForm.teaching_cases = data.teaching_cases || ''
    educationImages.value = Array.isArray(data.edu_images) ? data.edu_images : []
    experienceImages.value = Array.isArray(data.exp_images) ? data.exp_images : []
    verifyForm.username = data.username || ''
    verifyForm.id_type = data.id_type || 'id_card'
    verifyForm.id_number = data.id_number || ''
    verifyForm.front_image = data.id_card_front || ''
    verifyForm.back_image = data.id_card_back || ''
    auditStatus.value = data.audit_status || ''
    auditRemark.value = data.audit_remark || ''
    if (data.id) store.user = { ...store.user, id: data.id }
    if (data.avatar) store.user = { ...store.user, avatar: data.avatar }
  } catch (e) { console.error(e) }
}

async function loadOrders() {
  statusLoading.value = true
  try {
    const d = await orderApi.getList() || {}
    orderList.value = d.results || d.data || []
  } catch (e) { console.error(e); orderList.value = [] }
  finally { statusLoading.value = false }
}
function formatTime(d: string) { if (!d) return ''; const dt = new Date(d); return `${dt.getFullYear()}-${String(dt.getMonth()+1).padStart(2,'0')}-${String(dt.getDate()).padStart(2,'0')} ${String(dt.getHours()).padStart(2,'0')}:${String(dt.getMinutes()).padStart(2,'0')}:${String(dt.getSeconds()).padStart(2,'0')}` }

async function saveAllProfile() {
  try {
    const data: any = {
      ...profileForm,
      ...teachingForm,
      ...eduForm,
      ...introForm,
      ...verifyForm,
      edu_images: educationImages.value,
      exp_images: experienceImages.value,
    }
    // Combine surname + given_name into username
    data.username = (profileForm.surname + profileForm.given_name).trim()
    // Map frontend field names to backend
    data.school = eduForm.school
    data.degree = eduForm.degree
    data.advantage = introForm.advantage
    data.teaching_cases = introForm.teaching_cases
    data.grades = teachingForm.grades
    data.subjects = teachingForm.subjects
    data.grade_levels = teachingForm.grades
    data.available_times = teachingForm.available_times
    data.price_min = teachingForm.price_min || null
    data.price_max = teachingForm.price_max || null
    data.id_card_front = verifyForm.front_image
    data.id_card_back = verifyForm.back_image

    await userApi.updateMe(data)
    alert('所有资料保存成功')
  } catch (e) { alert('保存失败') }
}

// Keep old functions for backward compatibility
async function saveProfile() { await saveAllProfile() }
async function saveTeaching() { await saveAllProfile() }
async function saveEducation() { await saveAllProfile() }
async function saveExperience() { await saveAllProfile() }

function handleAvatarUpload(e: any) {
  const f = e.target.files[0]
  if (f) {
    const r = new FileReader()
    r.onload = (ev) => {
      userApi.updateMe({ avatar: ev.target?.result as string }).then(() => {
        store.user = { ...store.user, avatar: ev.target?.result as string }
      }).catch(() => alert('头像上传失败'))
    }
    r.readAsDataURL(f)
  }
}
async function submitVerification() {
  if (!verifyForm.username.trim()) return alert('请输入姓名')
  if (!verifyForm.id_number.trim()) return alert('请输入证件号码')
  if (!validateIdNumber()) return
  if (!verifyForm.front_image) return alert('请上传证件正面')
  if (!verifyForm.back_image) return alert('请上传证件反面')
  await saveAllProfile()
  auditStatus.value = 'pending'
  alert('实名认证提交成功，等待审核')
}
function handleIdUpload(type: string, e: any) {
  const file = e.target.files[0]
  if (file) {
    const r = new FileReader()
    r.onload = (ev) => {
      const url = ev.target?.result as string
      if (type === 'front') verifyForm.front_image = url
      else verifyForm.back_image = url
    }
    r.readAsDataURL(file)
  }
}
function handleMultiUpload(type: string, e: any) {
  const files = Array.from(e.target.files) as File[]
  const max = type === 'education' ? 3 : 10
  const target = type === 'education' ? educationImages : experienceImages
  files.forEach(file => {
    if (target.value.length >= max) return
    const r = new FileReader()
    r.onload = (ev) => { target.value.push(ev.target?.result as string) }
    r.readAsDataURL(file)
  })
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

/* 个人中心 Tab */
.tab-panel { padding: 24px 0; }
.status-card { background: #fff; border-radius: 12px; padding: 24px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); display: flex; flex-direction: column; }
.card-title { font-size: 18px; font-weight: 600; color: #1A1A1A; margin: 0 0 20px 0; }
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
.status-active { background: #E6F7FF; color: #1890FF; }
.status-pending { background: #FFF7E6; color: #FA8C16; }
.status-done { background: #F6FFED; color: #52C41A; }
.status-cancel { background: #F5F5F5; color: #999; }
.more-hint { text-align: center; font-size: 13px; margin-top: 8px; }
.course-info { display: flex; justify-content: space-between; font-size: 13px; color: #8C8C8C; }
.empty-state { text-align: center; padding: 40px 0; color: #999; }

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

.msg-actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

.action-btn {
  font-size: 12px;
  font-weight: 500;
  padding: 4px 12px;
  border-radius: 6px;
  border: none;
  cursor: pointer;
  transition: all 0.2s;
}

.confirm-btn {
  background: #52C41A;
  color: #fff;
}

.confirm-btn:hover {
  background: #389E0D;
}

.reject-btn {
  background: #FF4D4F;
  color: #fff;
}

.reject-btn:hover {
  background: #CF1322;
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
.empty-icon { font-size: 40px; margin-bottom: 12px; }

.pagination-bar { display: flex; align-items: center; justify-content: center; gap: 16px; margin-top: 16px; padding-top: 16px; border-top: 1px solid #E8E8E8; }
.pagination-btn { padding: 6px 16px; border: 1px solid #D0D0D0; border-radius: 6px; background: #fff; font-size: 14px; cursor: pointer; transition: all 0.2s; }
.pagination-btn:hover:not(:disabled) { border-color: #E62129; color: #E62129; }
.pagination-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.pagination-info { font-size: 14px; color: #666; }

/* ============ 我的资料 - BOSS直聘风格 ============ */
.info-tab-panel { padding: 24px 0; }
.resume-layout { display: flex; gap: 20px; }

/* 左侧导航 */
.resume-sidebar { width: 200px; flex-shrink: 0; }
.completeness-card { background: #fff; border-radius: 12px; padding: 20px 16px; text-align: center; margin-bottom: 12px; box-shadow: 0 1px 4px rgba(0,0,0,0.04); }
.completeness-title { font-size: 13px; color: #666; margin-bottom: 10px; }
.completeness-bar { height: 6px; background: #F0F0F0; border-radius: 3px; overflow: hidden; margin-bottom: 8px; }
.completeness-fill { height: 100%; background: linear-gradient(90deg, #52C41A, #73D13D); border-radius: 3px; transition: width 0.5s ease; }
.completeness-text { font-size: 20px; font-weight: 700; color: #52C41A; }
.resume-nav { background: #fff; border-radius: 12px; overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,0.04); }
.resume-nav-item { display: flex; align-items: center; gap: 10px; padding: 14px 20px; font-size: 14px; color: #333; cursor: pointer; transition: all 0.2s; text-decoration: none; border-left: 3px solid transparent; }
.resume-nav-item:hover { background: #F8F9FA; }
.resume-nav-item.active { background: #E6F7FF; color: #1890FF; border-left-color: #1890FF; font-weight: 500; }
.nav-icon { font-size: 16px; }
.nav-label { white-space: nowrap; }

/* 右侧内容 */
.resume-content { flex: 1; min-width: 0; }
.resume-section { background: #fff; border-radius: 12px; box-shadow: 0 1px 4px rgba(0,0,0,0.04); overflow: hidden; animation: fadeIn 0.25s ease; }
.section-header { padding: 20px 28px; border-bottom: 1px solid #F0F0F0; }
.section-title { font-size: 18px; font-weight: 600; color: #1A1A1A; margin: 0; }
.section-body { padding: 24px 28px; }

/* Avatar */
.avatar-section { display: flex; justify-content: center; margin-bottom: 28px; }
.avatar-wrapper { display: flex; flex-direction: column; align-items: center; gap: 12px; }
.avatar-img { width: 80px; height: 80px; border-radius: 50%; background: linear-gradient(135deg, #1890FF, #096DD9); display: flex; align-items: center; justify-content: center; font-size: 32px; font-weight: 700; color: #fff; background-size: cover; background-position: center; }
.avatar-edit-btn { font-size: 13px; color: #1890FF; cursor: pointer; }
.avatar-edit-btn input { display: none; }

/* Form */
.form-row { display: flex; gap: 20px; margin-bottom: 20px; }
.form-item { flex: 1; margin-bottom: 20px; }
.form-row .form-item { margin-bottom: 0; }
.form-item.full-width { flex: none; width: 100%; }
.form-item-half { flex: 1; }
.form-row-name { align-items: flex-start; }
.form-row-name .form-item { margin-bottom: 0; }
.name-group { flex: 1; display: flex; gap: 10px; }
.name-group .form-item { flex: 1; margin-bottom: 0; }
.name-label-row { display: flex !important; align-items: center; gap: 8px; }
.name-label-row > span { font-weight: 500; }
.name-label-row .checkbox-label { display: inline-flex; margin: 0; }
.name-label-row .checkbox-text { font-weight: 400; }
.checkbox-label { display: flex; align-items: center; gap: 6px; cursor: pointer; white-space: nowrap; }
.checkbox-label input[type="checkbox"] { width: 16px; height: 16px; cursor: pointer; accent-color: #1890FF; }
.checkbox-text { font-size: 13px; color: #666; }
.form-label { display: block; font-size: 14px; font-weight: 500; color: #333; margin-bottom: 8px; }
.label-hint { font-weight: 400; color: #999; font-size: 12px; }
.form-input, .form-select { width: 100%; padding: 10px 14px; border: 2px solid #D0D0D0; border-radius: 8px; font-size: 14px; color: #333; background: #fff; outline: none; transition: border-color 0.2s; box-sizing: border-box; }
.form-input:focus, .form-select:focus { border-color: #1890FF; }
.form-input:disabled { background: #F5F5F5; color: #999; cursor: not-allowed; border-color: #E0E0E0; }
.price-range { display: flex; align-items: center; gap: 10px; }
.price-select { flex: 1; }
.price-select :deep(.select-container) { width: 100%; }
.price-sep { font-size: 16px; color: #999; }
.form-textarea { width: 100%; padding: 12px 14px; border: 2px solid #D0D0D0; border-radius: 8px; font-size: 14px; color: #333; outline: none; resize: vertical; box-sizing: border-box; font-family: inherit; line-height: 1.8; transition: border-color 0.2s; }
.form-textarea:focus { border-color: #1890FF; }
.char-count { display: block; text-align: right; font-size: 12px; color: #999; margin-top: 4px; }

/* Radio */
.radio-group { display: flex; gap: 8px; }
.radio-item { flex: 1; display: flex; align-items: center; justify-content: center; padding: 10px 0; border: 2px solid #D0D0D0; border-radius: 8px; cursor: pointer; transition: all 0.2s; background: #fff; }
.radio-item input { display: none; }
.radio-item span { font-size: 14px; color: #666; }
.radio-item:hover { border-color: #1890FF; }
.radio-item.active { border-color: #1890FF; background: #E6F7FF; }
.radio-item.active span { color: #1890FF; font-weight: 500; }

/* Tag Select */
.tag-select { display: flex; flex-wrap: wrap; gap: 10px; }
.tag-option { padding: 6px 16px; border: 2px solid #D0D0D0; border-radius: 6px; font-size: 13px; color: #666; cursor: pointer; transition: all 0.2s; background: #fff; }
.tag-option:hover { border-color: #1890FF; color: #1890FF; }
.tag-option.selected { border-color: #1890FF; background: #E6F7FF; color: #1890FF; font-weight: 500; }

/* Time Table */
.time-table { width: 100%; margin-top: 12px; border-collapse: collapse; }
.time-table-header { display: grid; grid-template-columns: 80px repeat(7, 1fr); background: linear-gradient(135deg, #52C41A, #73D13D); }
.time-table-row { display: grid; grid-template-columns: 80px repeat(7, 1fr); }
.time-table-cell { padding: 16px 12px; text-align: center; border: 2px solid #D0D0D0; font-size: 14px; }
.time-label-header { color: #fff; font-weight: 600; }
.time-table-header .time-table-cell:not(.time-label-header) { color: #fff; font-weight: 500; border-color: #52C41A; }
.time-label { background: #F5F5F5; font-weight: 500; color: #666; }
.time-checkbox-cell { cursor: pointer; background: #fff; transition: all 0.2s; }
.time-checkbox-cell:hover { background: #FFF7E6; }
.time-checkbox-cell.checked { background: #E62129; color: #fff; border-color: #E62129; }
.check-mark { display: inline-block; font-size: 18px; font-weight: 700; }

/* Form Actions */
.form-actions { margin-top: 20px; padding-top: 20px; border-top: 2px solid #E8E8E8; display: flex; justify-content: flex-end; }


/* Image Upload */
.image-upload-group { display: flex; flex-wrap: wrap; gap: 12px; }
.uploaded-image { width: 100px; height: 100px; border-radius: 8px; overflow: hidden; position: relative; border: 1px solid #F0F0F0; }
.uploaded-image img { width: 100%; height: 100%; object-fit: cover; }
.image-delete { position: absolute; top: -6px; right: -6px; width: 22px; height: 22px; background: #FF4D4F; color: #fff; border: none; border-radius: 50%; cursor: pointer; font-size: 13px; display: flex; align-items: center; justify-content: center; }
.upload-trigger { width: 100px; height: 100px; border: 2px dashed #D9D9D9; border-radius: 8px; display: flex; flex-direction: column; align-items: center; justify-content: center; cursor: pointer; transition: border-color 0.2s; }
.upload-trigger:hover { border-color: #1890FF; }
.upload-plus { font-size: 28px; color: #D9D9D9; line-height: 1; }
.upload-desc { font-size: 12px; color: #999; margin-top: 2px; }
.hidden-input { display: none; }

/* ID Card Upload */
.id-card-upload { width: 100%; height: 140px; border: 2px dashed #D9D9D9; border-radius: 8px; cursor: pointer; transition: border-color 0.2s; overflow: hidden; }
.id-card-upload:hover { border-color: #1890FF; }
.id-placeholder { width: 100%; height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; color: #999; font-size: 14px; }
.id-plus { font-size: 28px; color: #D9D9D9; line-height: 1; }
.id-preview { width: 100%; height: 100%; position: relative; }
.id-preview img { width: 100%; height: 100%; object-fit: contain; }

/* Security */
.security-list { display: flex; flex-direction: column; }
.security-item { display: flex; align-items: center; justify-content: space-between; padding: 18px 0; border-bottom: 1px solid #F5F5F5; cursor: pointer; transition: background 0.2s; }
.security-item:last-child { border-bottom: none; }
.security-left { display: flex; align-items: center; gap: 14px; }
.security-icon { font-size: 22px; }
.security-name { font-size: 15px; color: #1A1A1A; font-weight: 500; margin-bottom: 2px; }
.security-desc { font-size: 13px; color: #999; }
.security-arrow { font-size: 16px; color: #CCC; }
.security-tag { font-size: 13px; color: #1890FF; }

/* Modal */
.modal-mask { position: fixed; inset: 0; background: rgba(0,0,0,0.5); display: flex; align-items: center; justify-content: center; z-index: 1000; }
.modal-content { background: #fff; border-radius: 12px; width: 420px; max-width: 90%; }
.modal-header { display: flex; justify-content: space-between; align-items: center; padding: 20px 24px 0; }
.modal-header h3 { margin: 0; font-size: 18px; color: #1A1A1A; }
.close-btn { background: none; border: none; font-size: 24px; cursor: pointer; color: #999; }
.modal-body { padding: 24px; }
.modal-footer { display: flex; gap: 12px; padding: 0 24px 24px; }

/* Audit Status */
.audit-status-bar { display: flex; align-items: center; gap: 10px; padding: 12px 20px; margin: 0 28px 16px; border-radius: 8px; }
.audit-status-bar.pending { background: #FFF7E6; }
.audit-status-bar.approved { background: #F6FFED; }
.audit-status-bar.rejected { background: #FFF1F0; }
.audit-icon { font-size: 16px; font-weight: 700; }
.audit-status-bar.pending .audit-icon { color: #FA8C16; }
.audit-status-bar.approved .audit-icon { color: #52C41A; }
.audit-status-bar.rejected .audit-icon { color: #FF4D4F; }
.audit-text { font-size: 14px; font-weight: 500; }
.audit-status-bar.pending .audit-text { color: #FA8C16; }
.audit-status-bar.approved .audit-text { color: #52C41A; }
.audit-status-bar.rejected .audit-text { color: #FF4D4F; }
.audit-remark { font-size: 13px; color: #999; margin-left: auto; }

@media (max-width: 768px) {
  .resume-layout { flex-direction: column; }
  .resume-sidebar { width: 100%; }
  .resume-nav { display: flex; flex-wrap: wrap; gap: 4px; }
  .resume-nav-item { flex: 1; min-width: 80px; justify-content: center; padding: 10px 8px; font-size: 12px; border-left: none; border-bottom: 3px solid transparent; }
  .resume-nav-item.active { border-left-color: transparent; border-bottom-color: #1890FF; }
  .nav-icon { display: none; }
  .form-row { flex-direction: column; }
  .section-body { padding: 16px; }
  .audit-status-bar { margin: 0 16px 16px; padding: 10px 16px; }
}
</style>

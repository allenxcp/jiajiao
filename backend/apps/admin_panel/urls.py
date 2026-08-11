from django.urls import path
from .views import (
    # 仪表盘
    DashboardView, GrowthDataView, RevenueDataView, OrderGrowthView, TopTeachersView, SubjectStatsView,
    # 认证
    AdminLoginView, AdminProfileView, AdminPasswordView,
    # 用户
    AdminUserView, AdminUserDetailView, AdminUserRoleView,
    # 教师审核
    AdminTeacherView, AdminTeacherAuditView, AdminTeacherDetailView, AdminTeacherLogView,
    # 订单
    AdminOrderView, AdminOrderRefundView,
    # 需求
    AdminDemandView, AdminDemandBanView, AdminDemandAuditView,
    # 预约
    AdminAppointmentView, AdminAppointmentInterveneView,
    # 评价
    AdminReviewView, AdminReviewStatusView,
    # 结算
    AdminSettlementView,
    # 公告
    AdminAnnouncementView, AdminAnnouncementPushView, AdminAnnouncementReceiptView,
    # 配置 + 日志 + 反馈
    AdminConfigView, AdminImageUploadView, AdminLogView,
    AdminFeedbackView, AdminFeedbackReplyView,
    # 访问统计
    AccessLogGrowthView, UserActionLogListView, UserActionLogSubmitView,
    # 备份升级
    BackupListView, BackupCreateView, BackupUploadView, BackupDownloadView, BackupDeleteView, BackupRenameView, BackupRestoreView, DatabaseUpgradeView,
    # 短信统计
    SmsStatsView, SmsLogListView,
)

urlpatterns = [
    # 认证
    path('auth/login/', AdminLoginView.as_view()),
    path('profile/', AdminProfileView.as_view()),
    path('password/', AdminPasswordView.as_view()),

    # 仪表盘
    path('dashboard/', DashboardView.as_view()),
    path('dashboard/growth/', GrowthDataView.as_view()),
    path('dashboard/revenue/', RevenueDataView.as_view()),
    path('dashboard/orders/', OrderGrowthView.as_view()),
    path('dashboard/top-teachers/', TopTeachersView.as_view()),
    path('dashboard/subject-stats/', SubjectStatsView.as_view()),
    path('dashboard/access-logs/', AccessLogGrowthView.as_view()),
    path('action-logs/', UserActionLogListView.as_view()),
    path('action-logs/submit/', UserActionLogSubmitView.as_view()),

    # 用户管理
    path('users/', AdminUserView.as_view()),
    path('users/<str:pk>/status/', AdminUserView.as_view()),
    path('users/<str:pk>/role/', AdminUserRoleView.as_view()),
    path('users/<str:pk>/', AdminUserDetailView.as_view()),

    # 教师审核
    path('teachers/', AdminTeacherView.as_view()),
    path('teachers/pending/', AdminTeacherAuditView.as_view()),
    path('teachers/<uuid:pk>/audit/', AdminTeacherAuditView.as_view()),
    path('teachers/<uuid:pk>/detail/', AdminTeacherDetailView.as_view()),
    path('teachers/<uuid:pk>/logs/', AdminTeacherLogView.as_view()),

    # 订单管理
    path('orders/', AdminOrderView.as_view()),
    path('orders/<str:pk>/', AdminOrderView.as_view()),
    path('orders/<str:pk>/refund/', AdminOrderRefundView.as_view()),

    # 需求管理
    path('demands/', AdminDemandView.as_view()),
    path('demands/<uuid:pk>/', AdminDemandView.as_view()),
    path('demands/<uuid:pk>/ban/', AdminDemandBanView.as_view()),
    path('demands/<uuid:pk>/audit/', AdminDemandAuditView.as_view()),
    path('demands/audit-list/', AdminDemandAuditView.as_view()),

    # 预约管理
    path('appointments/', AdminAppointmentView.as_view()),
    path('appointments/<str:pk>/', AdminAppointmentView.as_view()),
    path('appointments/<str:pk>/intervene/', AdminAppointmentInterveneView.as_view()),

    # 评价管理
    path('reviews/', AdminReviewView.as_view()),
    path('reviews/<str:pk>/', AdminReviewView.as_view()),
    path('reviews/<str:pk>/status/', AdminReviewStatusView.as_view()),

    # 结算提现
    path('settlements/', AdminSettlementView.as_view()),
    path('settlements/<str:pk>/process/', AdminSettlementView.as_view()),

    # 公告管理
    path('announcements/', AdminAnnouncementView.as_view()),
    path('announcements/<str:pk>/', AdminAnnouncementView.as_view()),
    path('announcements/<str:pk>/push/', AdminAnnouncementPushView.as_view()),
    path('announcements/<str:pk>/receipts/', AdminAnnouncementReceiptView.as_view()),

    # 配置
    path('config/', AdminConfigView.as_view()),

    # 图片上传
    path('upload/image/', AdminImageUploadView.as_view()),

    # 反馈管理
    path('feedback/', AdminFeedbackView.as_view()),
    path('feedback/<uuid:feedback_id>/', AdminFeedbackReplyView.as_view()),

    # 操作日志
    path('logs/', AdminLogView.as_view()),

    # 短信统计
    path('sms/stats/', SmsStatsView.as_view()),
    path('sms/logs/', SmsLogListView.as_view()),

    # 备份与升级
    path('backups/', BackupListView.as_view()),
    path('backups/create/', BackupCreateView.as_view()),
    path('backups/upload/', BackupUploadView.as_view()),
    path('backups/<str:filename>/download/', BackupDownloadView.as_view()),
    path('backups/<str:filename>/delete/', BackupDeleteView.as_view()),
    path('backups/<str:filename>/rename/', BackupRenameView.as_view()),
    path('backups/<str:filename>/restore/', BackupRestoreView.as_view()),
    path('upgrade/', DatabaseUpgradeView.as_view()),
]

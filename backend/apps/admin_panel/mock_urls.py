from django.urls import path
from .mock_apis import (
    MockPaymentView, MockPaymentCallbackView, MockMeetingView,
    TeacherReviewsView, TeacherShareCardView, MockCouponView,
    CalendarExportView, MockRecordingView, EnhancedReportView,
    EmailRegisterView, RoleSwitchView, PenaltyRuleView,
    BatchAppointmentView, TeacherPriceConfigView, ReviewAppealView,
    NotificationSettingsView, StudentListView, ReviewTimeLimitView,
    BatchConfirmView, NotificationReadView,
)

urlpatterns = [
    # 1. 支付模拟
    path('orders/<str:order_id>/pay/', MockPaymentView.as_view()),
    path('orders/payment-callback/', MockPaymentCallbackView.as_view()),
    # 3. 腾讯会议模拟
    path('appointments/<int:appointment_id>/meeting/', MockMeetingView.as_view()),
    # 4. 教师评价数据
    path('teachers/<uuid:teacher_id>/reviews/', TeacherReviewsView.as_view()),
    # 5. 教师名片
    path('teachers/<uuid:teacher_id>/share-card/', TeacherShareCardView.as_view()),
    # 6. 优惠券(模拟)
    path('coupons/', MockCouponView.as_view()),
    # 7. 课表导出
    path('appointments/export/', CalendarExportView.as_view()),
    # 8. 会议录制
    path('recordings/', MockRecordingView.as_view()),
    # 9. 统计报表
    path('admin/reports/', EnhancedReportView.as_view()),
    # 10. 邮箱注册
    path('auth/email-register/', EmailRegisterView.as_view()),
    # 11. 角色切换
    path('users/switch-role/', RoleSwitchView.as_view()),
    # 12. 违约金规则
    path('penalty-rules/', PenaltyRuleView.as_view()),
    # 13. 批量预约
    path('appointments/batch/', BatchAppointmentView.as_view()),
    path('appointments/batch-confirm/', BatchConfirmView.as_view()),
    # 14. 差异化价格
    path('teacher/price-config/', TeacherPriceConfigView.as_view()),
    # 15. 评价申诉
    path('reviews/<int:review_id>/appeal/', ReviewAppealView.as_view()),
    # 16. 通知偏好
    path('users/notification-settings/', NotificationSettingsView.as_view()),
    # 17. 学生列表(教师视角)
    path('teacher/students/', StudentListView.as_view()),
    # 18. 评价时限
    path('orders/<str:order_id>/review-check/', ReviewTimeLimitView.as_view()),
    # 19. 通知已读
    path('notifications/<int:notification_id>/read/', NotificationReadView.as_view()),
]

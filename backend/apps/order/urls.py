from django.urls import path
from .views import OrderViewSet, TeacherIncomeView

urlpatterns = [
    path('orders/', OrderViewSet.as_view({'get': 'list'})),
    path('orders/payment-callback/', OrderViewSet.as_view({'post': 'payment_callback'}), name='payment-callback'),
    path('orders/<str:pk>/', OrderViewSet.as_view({'get': 'retrieve'})),
    path('orders/<str:pk>/pay/', OrderViewSet.as_view({'post': 'pay'})),
    path('teacher/income/', TeacherIncomeView.as_view(), name='teacher-income'),
    path('teacher/withdraw/', OrderViewSet.as_view({'post': 'withdraw'}))
]

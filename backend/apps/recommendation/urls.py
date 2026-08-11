from django.urls import path
from .views import RecommendationView

urlpatterns = [
    path('recommendations/demand/<uuid:demand_id>/', RecommendationView.as_view()),
    path('recommendations/teacher/<uuid:teacher_id>/', RecommendationView.as_view()),
]

from django.urls import path
from .views import ReviewViewSet

urlpatterns = [
    path('reviews/', ReviewViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('reviews/<uuid:pk>/reply/', ReviewViewSet.as_view({'post': 'reply'})),
]

from django.urls import path
from .views import DemandViewSet

urlpatterns = [
    path('demands/', DemandViewSet.as_view({'get': 'list', 'post': 'create'}), name='demands'),
    path('demands/my_demands/', DemandViewSet.as_view({'get': 'my_demands'}), name='demand-my'),
    path('demands/<uuid:pk>/', DemandViewSet.as_view({'get': 'retrieve', 'put': 'update', 'delete': 'destroy'})),
    path('demands/<uuid:pk>/respond/', DemandViewSet.as_view({'post': 'respond'}), name='demand-respond'),
    path('demands/<uuid:pk>/pause/', DemandViewSet.as_view({'post': 'pause'}), name='demand-pause'),
    path('demands/<uuid:pk>/stop/', DemandViewSet.as_view({'post': 'stop'}), name='demand-stop'),
    path('demands/<uuid:pk>/resume/', DemandViewSet.as_view({'post': 'resume'}), name='demand-resume'),
    path('demands/recommendations/', DemandViewSet.as_view({'get': 'recommendations'}), name='demand-recommendations'),
    path('demands/save_draft/', DemandViewSet.as_view({'post': 'save_draft'}), name='demand-save-draft'),
    path('demands/get_draft/', DemandViewSet.as_view({'get': 'get_draft'}), name='demand-get-draft'),
]

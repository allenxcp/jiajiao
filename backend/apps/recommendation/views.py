from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from common.utils.response import api_response
from .engine import RecommendationEngine


class RecommendationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, demand_id=None, teacher_id=None):
        engine = RecommendationEngine()
        if demand_id:
            from apps.demand.models import TutorDemand
            demand = TutorDemand.objects.get(id=demand_id)
            results = engine.recommend_for_demand(demand)
            return api_response({'results': results})
        elif teacher_id:
            from apps.users.models import TeacherProfile
            teacher = TeacherProfile.objects.get(id=teacher_id)
            results = engine.recommend_for_teacher(teacher)
            return api_response({'results': results})
        return api_response({'results': []})

"""Recommendation tasks."""
from celery import shared_task
import logging

logger = logging.getLogger(__name__)


@shared_task
def trigger_recommendation(demand_id):
    """需求发布后触发推荐"""
    try:
        from apps.recommendation.engine import RecommendationEngine
        from apps.demand.models import TutorDemand
        from django.core.cache import cache
        demand = TutorDemand.objects.get(id=demand_id)
        engine = RecommendationEngine()
        recommendations = engine.recommend_for_demand(demand, limit=20)
        cache.set(f'recommendations:demand:{demand_id}', recommendations, timeout=1800)
        logger.info(f'Recommendation computed for demand {demand_id}, found {len(recommendations)} teachers')
    except Exception as e:
        logger.error(f'Recommendation task failed for demand {demand_id}: {e}')

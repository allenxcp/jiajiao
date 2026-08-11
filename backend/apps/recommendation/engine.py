"""Recommendation Engine."""
from apps.users.models import TeacherProfile
from apps.demand.models import TutorDemand


class RecommendationEngine:
    WEIGHTS = {'subject': 0.30, 'grade': 0.25, 'price': 0.20, 'time': 0.15, 'rating': 0.10}

    def recommend_for_demand(self, demand, limit=20):
        teachers = TeacherProfile.objects.filter(audit_status='approved', user__status='active')
        scored = []
        for t in teachers:
            score = self._score(demand, t)
            if score > 0:
                scored.append({
                    'id': t.id,
                    'real_name': t.user.username,
                    'avatar': t.user.avatar,
                    'score': round(score, 2),
                    'subjects': t.subjects,
                    'grade_levels': t.grade_levels,
                    'price_min': float(t.price_min),
                    'avg_rating': float(t.avg_rating),
                })
        scored.sort(key=lambda x: x['score'], reverse=True)
        return scored[:limit]

    def recommend_for_teacher(self, teacher, limit=20):
        demands = TutorDemand.objects.filter(status='寻找中')
        scored = []
        for d in demands:
            score = self._score(d, teacher)
            if score > 0:
                scored.append({
                    'id': d.id,
                    'subject': d.subject,
                    'grade': d.grade_level,
                    'budget_min': float(d.budget_min) if d.budget_min else None,
                    'budget_max': float(d.budget_max) if d.budget_max else None,
                    'score': round(score, 2),
                })
        scored.sort(key=lambda x: x['score'], reverse=True)
        return scored[:limit]

    def _score(self, demand, teacher):
        scores = {}
        subjects = teacher.subjects or []
        if demand.subject in subjects:
            scores['subject'] = 100.0
        else:
            return 0

        grades = teacher.grade_levels or []
        scores['grade'] = 100.0 if demand.grade_level in grades else 50.0

        price = float(teacher.price_min)
        if demand.budget_min and demand.budget_max:
            bmin, bmax = float(demand.budget_min), float(demand.budget_max)
            if bmin <= price <= bmax:
                scores['price'] = 100.0
            elif price < bmin:
                scores['price'] = 80.0
            else:
                diff = (price - bmax) / bmax
                scores['price'] = max(0, 60.0 if diff < 0.2 else 30.0 if diff < 0.5 else 0)
        else:
            scores['price'] = 50.0

        scores['time'] = 50.0
        scores['rating'] = (float(teacher.avg_rating) / 5.0 * 100) if teacher.avg_rating else 50.0

        return sum(scores[k] * self.WEIGHTS[k] for k in self.WEIGHTS)

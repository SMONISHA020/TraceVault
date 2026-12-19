
from rest_framework.routers import DefaultRouter
from .api_views import CaseViewSet
from django.urls import path
from .api_views import assign_case_users

router = DefaultRouter()
router.register(r'cases', CaseViewSet)

urlpatterns = router.urls + [
    path("cases/<int:case_id>/assignments/", assign_case_users),
]

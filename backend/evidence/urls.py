
from rest_framework.routers import DefaultRouter
from .api_views import EvidenceViewSet

router = DefaultRouter()
router.register(r'evidence', EvidenceViewSet)

urlpatterns = router.urls


from rest_framework.routers import DefaultRouter
from .api_views import TimelineEventViewSet

router = DefaultRouter()
router.register(r'timeline', TimelineEventViewSet)

urlpatterns = router.urls

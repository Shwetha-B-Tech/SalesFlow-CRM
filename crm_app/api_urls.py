from rest_framework.routers import DefaultRouter

from .views import ActivityViewSet, ContactViewSet, CustomerViewSet, LeadViewSet

router = DefaultRouter()
router.register("customers", CustomerViewSet)
router.register("contacts", ContactViewSet)
router.register("leads", LeadViewSet)
router.register("activities", ActivityViewSet)

urlpatterns = router.urls
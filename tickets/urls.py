from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TicketCategoryViewSet, TicketReservationViewSet

router = DefaultRouter()
router.register(r'categories', TicketCategoryViewSet, basename='ticket-category')
router.register(r'reservations', TicketReservationViewSet, basename='ticket-reservation')

urlpatterns = [
    path('', include(router.urls)),
]

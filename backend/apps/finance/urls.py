from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("categorias", views.CategoryViewSet, basename="categoria")
router.register("tarjetas", views.CardViewSet, basename="tarjeta")
router.register("estados", views.StatementViewSet, basename="estado")
router.register("sincronizaciones", views.BankSyncViewSet, basename="sincronizacion")
router.register("movimientos", views.MovementViewSet, basename="movimiento")
router.register("fijos", views.RecurringViewSet, basename="fijo")
router.register("deudas", views.DebtViewSet, basename="deuda")
router.register("metas", views.GoalViewSet, basename="meta")

urlpatterns = [
    path("resumen/", views.summary, name="resumen"),
    path("agenda/", views.agenda, name="agenda"),
    path("plan-deudas/", views.payoff_plan, name="plan-deudas"),
    *router.urls,
]

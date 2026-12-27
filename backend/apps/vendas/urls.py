from django.urls import path
from . import views

urlpatterns = [
    path("health", views.health),
    path("vendas", views.vendas),
    path("produtos", views.produtos),
    path("dashboard", views.dashboard),
    path("alertas", views.alertas),
    path("alertas/disparados", views.alertas_disparados),
    path("vendas/stream", views.vendas_stream),
]
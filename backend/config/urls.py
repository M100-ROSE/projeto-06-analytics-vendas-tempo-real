"""URLs raiz: API JSON em /api/ e handlers de erro que sempre respondem JSON."""
from __future__ import annotations

from django.http import JsonResponse
from django.urls import include, path


def handler400(request, exception=None):
    return JsonResponse({"erro": "Requisição inválida", "codigo": "requisicao_invalida"}, status=400)


def handler403(request, exception=None):
    return JsonResponse({"erro": "Acesso negado", "codigo": "acesso_negado"}, status=403)


def handler404(request, exception=None):
    return JsonResponse({"erro": "Rota não encontrada", "codigo": "nao_encontrado"}, status=404)


def handler500(request):
    return JsonResponse({"erro": "Erro interno do servidor. Tente novamente mais tarde.", "codigo": "erro_interno"}, status=500)


urlpatterns = [
    path("api/", include("vendas.urls")),
    path("api/", include("analytics.urls")),
]

"""Middleware CORS manual (sem dependências externas)."""
from __future__ import annotations

from django.conf import settings

METODOS_PERMITIDOS = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
CABECALHOS_PADRAO = "Content-Type, Authorization, Accept, Origin, X-Requested-With, Last-Event-ID, Cache-Control"


class CorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.origens = list(getattr(settings, "CORS_ORIGINS", ["*"]))
        self.liberar_tudo = "*" in self.origens

    def _origem_permitida(self, request) -> str | None:
        origem = request.headers.get("Origin")
        if self.liberar_tudo:
            return origem or "*"
        if origem and origem in self.origens:
            return origem
        return None

    def __call__(self, request):
        if request.method == "OPTIONS" and "HTTP_ACCESS_CONTROL_REQUEST_METHOD" in request.META:
            return self._preflight(request)

        response = self.get_response(request)
        origem = self._origem_permitida(request)
        if origem:
            response["Access-Control-Allow-Origin"] = origem
            if origem != "*":
                self._adicionar_vary(response, "Origin")
            response["Access-Control-Allow-Methods"] = METODOS_PERMITIDOS
            response["Access-Control-Allow-Headers"] = CABECALHOS_PADRAO
            response["Access-Control-Max-Age"] = "600"
        return response

    def _preflight(self, request):
        from django.http import HttpResponse

        response = HttpResponse(status=204)
        origem = self._origem_permitida(request)
        if origem:
            response["Access-Control-Allow-Origin"] = origem
            if origem != "*":
                self._adicionar_vary(response, "Origin")
            response["Access-Control-Allow-Methods"] = METODOS_PERMITIDOS
            response["Access-Control-Allow-Headers"] = (
                request.headers.get("Access-Control-Request-Headers") or CABECALHOS_PADRAO
            )
            response["Access-Control-Max-Age"] = "600"
        return response

    @staticmethod
    def _adicionar_vary(response, valor: str) -> None:
        existente = response.get("Vary", "")
        partes = [p.strip() for p in existente.split(",") if p.strip()]
        if valor not in partes:
            partes.append(valor)
        response["Vary"] = ", ".join(partes)

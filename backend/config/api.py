"""Utilitários da API: erros JSON, decorator de view, parsing e formatação de campos."""
from __future__ import annotations

import json
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from functools import wraps
from typing import Any, Callable, Iterable

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

CENTAVO = Decimal("0.01")


class ErroAPI(Exception):
    """Erro de negócio/validação que vira uma resposta JSON {"erro": ..., "codigo": ...}."""

    def __init__(self, mensagem: str, status: int = 400, *, codigo: str | None = None, detalhes: Any = None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status
        self.codigo = codigo
        self.detalhes = detalhes

    def para_resposta(self) -> JsonResponse:
        return json_resposta({"erro": self.mensagem, "codigo": self.codigo, "detalhes": self.detalhes}, status=self.status)


def json_resposta(corpo: dict, status: int = 200) -> JsonResponse:
    corpo = {k: v for k, v in corpo.items() if v is not None or k in {"erro"}}
    return JsonResponse(corpo, status=status, json_dumps_params={"ensure_ascii": False})


def api_view(metodos: Iterable[str]) -> Callable:
    """Restringe métodos HTTP, dispensa CSRF e converte ErroAPI em JSON."""
    permitidos = sorted({m.upper() for m in metodos})

    def decorador(view: Callable) -> Callable:
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.method not in permitidos:
                resp = json_resposta(
                    {
                        "erro": f"Método {request.method} não permitido nesta rota. Métodos aceitos: {', '.join(permitidos)}",
                        "codigo": "metodo_nao_permitido",
                    },
                    status=405,
                )
                resp["Allow"] = ", ".join(permitidos)
                return resp
            try:
                return view(request, *args, **kwargs)
            except ErroAPI as exc:
                return exc.para_resposta()

        return csrf_exempt(wrapper)

    return decorador


# ---------------------------------------------------------------------------
# Parsing / validação de entrada
# ---------------------------------------------------------------------------

def ler_json(request) -> dict:
    corpo = request.body
    if not corpo:
        raise ErroAPI("Corpo da requisição JSON é obrigatório", 400, codigo="corpo_vazio")
    try:
        dados = json.loads(corpo.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ErroAPI("JSON inválido no corpo da requisição", 400, codigo="json_invalido") from None
    if not isinstance(dados, dict):
        raise ErroAPI("O corpo da requisição deve ser um objeto JSON", 400, codigo="json_invalido")
    return dados


def exigir_campo(dados: dict, campo: str) -> Any:
    if campo not in dados or dados[campo] is None:
        raise ErroAPI(f"Campo obrigatório ausente: '{campo}'", 422, codigo="validacao")
    return dados[campo]


def texto(dados: dict, campo: str, *, minimo: int = 1, maximo: int = 255, obrigatorio: bool = True, padrao: str | None = None) -> str | None:
    valor = dados.get(campo, None)
    if valor is None:
        if obrigatorio:
            raise ErroAPI(f"Campo obrigatório ausente: '{campo}'", 422, codigo="validacao")
        return padrao
    if not isinstance(valor, str):
        raise ErroAPI(f"Campo '{campo}' deve ser um texto", 422, codigo="validacao")
    valor = valor.strip()
    if len(valor) < minimo or len(valor) > maximo:
        raise ErroAPI(f"Campo '{campo}' deve ter entre {minimo} e {maximo} caracteres", 422, codigo="validacao")
    return valor


def inteiro(dados: dict, campo: str, *, minimo: int | None = None, maximo: int | None = None, obrigatorio: bool = True, padrao: int | None = None) -> int | None:
    valor = dados.get(campo, None)
    if valor is None:
        if obrigatorio:
            raise ErroAPI(f"Campo obrigatório ausente: '{campo}'", 422, codigo="validacao")
        return padrao
    if isinstance(valor, bool):
        raise ErroAPI(f"Campo '{campo}' deve ser um número inteiro", 422, codigo="validacao")
    if isinstance(valor, float):
        if not valor.is_integer():
            raise ErroAPI(f"Campo '{campo}' deve ser um número inteiro", 422, codigo="validacao")
        valor = int(valor)
    if isinstance(valor, str):
        try:
            valor = int(valor.strip())
        except ValueError:
            raise ErroAPI(f"Campo '{campo}' deve ser um número inteiro", 422, codigo="validacao") from None
    if not isinstance(valor, int):
        raise ErroAPI(f"Campo '{campo}' deve ser um número inteiro", 422, codigo="validacao")
    if minimo is not None and valor < minimo:
        raise ErroAPI(f"Campo '{campo}' deve ser maior ou igual a {minimo}", 422, codigo="validacao")
    if maximo is not None and valor > maximo:
        raise ErroAPI(f"Campo '{campo}' deve ser menor ou igual a {maximo}", 422, codigo="validacao")
    return valor


def booleano(dados: dict, campo: str, *, obrigatorio: bool = True, padrao: bool | None = None) -> bool | None:
    valor = dados.get(campo, None)
    if valor is None:
        if obrigatorio:
            raise ErroAPI(f"Campo obrigatório ausente: '{campo}'", 422, codigo="validacao")
        return padrao
    if not isinstance(valor, bool):
        raise ErroAPI(f"Campo '{campo}' deve ser booleano (true/false)", 422, codigo="validacao")
    return valor


def decimal(dados: dict, campo: str, *, obrigatorio: bool = True, padrao: Decimal | None = None, permitir_zero: bool = False) -> Decimal | None:
    valor = dados.get(campo, None)
    if valor is None:
        if obrigatorio:
            raise ErroAPI(f"Campo obrigatório ausente: '{campo}'", 422, codigo="validacao")
        return padrao
    return para_decimal(valor, campo, permitir_zero=permitir_zero)


def para_decimal(valor: Any, campo: str = "valor", *, permitir_zero: bool = False, max_digitos: int = 12) -> Decimal:
    if isinstance(valor, bool) or valor is None:
        raise ErroAPI(f"Campo '{campo}' deve ser um número", 422, codigo="validacao")
    if isinstance(valor, str):
        texto_valor = valor.strip().replace(",", ".")
    else:
        texto_valor = valor
    try:
        numero = Decimal(str(texto_valor))
    except (InvalidOperation, ValueError):
        raise ErroAPI(f"Campo '{campo}' deve ser um número válido", 422, codigo="validacao") from None
    if not numero.is_finite():
        raise ErroAPI(f"Campo '{campo}' deve ser um número válido", 422, codigo="validacao")
    numero = numero.quantize(CENTAVO, rounding=ROUND_HALF_UP)
    if permitir_zero:
        if numero < 0:
            raise ErroAPI(f"Campo '{campo}' não pode ser negativo", 422, codigo="validacao")
    elif numero <= 0:
        raise ErroAPI(f"Campo '{campo}' deve ser maior que zero", 422, codigo="validacao")
    inteiros = len(str(abs(numero).to_integral_value()))
    if inteiros > max_digitos - 2:
        raise ErroAPI(f"Campo '{campo}' excede o valor máximo permitido", 422, codigo="validacao")
    return numero


def parse_datetime(valor: Any, campo: str = "dataHora") -> datetime:
    """Aceita ISO 8601 ('2026-12-27T14:30:00Z', com offset ou sem). Sem fuso => fuso local (America/Sao_Paulo)."""
    if not isinstance(valor, str) or not valor.strip():
        raise ErroAPI(f"Campo '{campo}' deve ser uma data/hora ISO 8601", 422, codigo="validacao")
    texto_valor = valor.strip()
    if texto_valor.endswith(("Z", "z")):
        texto_valor = texto_valor[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(texto_valor)
    except ValueError:
        raise ErroAPI(
            f"Campo '{campo}' inválido; use ISO 8601, ex.: '2026-12-27T14:30:00Z'",
            422,
            codigo="validacao",
        ) from None
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return dt


# ---------------------------------------------------------------------------
# Formatação de saída
# ---------------------------------------------------------------------------

def fmt_moeda(valor: Decimal | float | int) -> float:
    return float(Decimal(str(valor)).quantize(CENTAVO, rounding=ROUND_HALF_UP))


def iso_utc(dt: datetime) -> str:
    return dt.astimezone(dt_timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

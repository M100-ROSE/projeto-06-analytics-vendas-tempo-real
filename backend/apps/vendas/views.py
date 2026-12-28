import json
import os
import queue
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from django.http import JsonResponse, HttpResponseBadRequest, StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods


def _data_dir():
    raw = os.environ.get("VENDAS_DATA_DIR")
    base = Path(raw) if raw else Path(__file__).resolve().parents[2] / "data"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _file(name):
    return _data_dir() / name


def _read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------------------
# SSE (Server-Sent Events): canal em memória para entregar vendas e alertas
# ---------------------------------------------------------------------------
_sse_clients = []
_sse_lock = threading.Lock()


def sse_publish(event, data):
    """Envia um evento para todos os clientes SSE conectados."""
    payload = f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
    with _sse_lock:
        for client_queue in list(_sse_clients):
            client_queue.put(payload)


def _sse_stream():
    client_queue = queue.Queue()
    with _sse_lock:
        _sse_clients.append(client_queue)
    try:
        yield "event: conectado\ndata: {}\n\n"
        while True:
            try:
                yield client_queue.get(timeout=15)
            except queue.Empty:
                yield ": keep-alive\n\n"
    finally:
        with _sse_lock:
            if client_queue in _sse_clients:
                _sse_clients.remove(client_queue)


@require_http_methods(["GET"])
def health(request):
    return JsonResponse({"status": "ok"})


@csrf_exempt
@require_http_methods(["GET", "POST"])
def vendas(request):
    if request.method == "GET":
        vendas_list = _read(_file("vendas.json"), [])
        periodo = request.GET.get("periodo", "")
        canal = request.GET.get("canal", "")
        filtrado = []
        for v in vendas_list:
            if canal and v.get("canal") != canal:
                continue
            if periodo and not str(v.get("dataHora", "")).startswith(periodo):
                continue
            filtrado.append(v)
        return JsonResponse(filtrado, safe=False)

    try:
        body = json.loads(request.body or b"{}")
        venda = {
            "id": str(uuid.uuid4()),
            "produtoId": body["produtoId"],
            "quantidade": int(body["quantidade"]),
            "valorUnitario": float(body["valorUnitario"]),
            "canal": body.get("canal", ""),
            "dataHora": body.get("dataHora")
            or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        }
    except Exception as e:
        return HttpResponseBadRequest(str(e))

    vendas_list = _read(_file("vendas.json"), [])
    vendas_list.append(venda)
    _write(_file("vendas.json"), vendas_list)

    # Envia a venda em tempo real para quem estiver conectado no SSE.
    sse_publish("venda", venda)

    alertas_disparados = _avaliar_alertas(venda, vendas_list)
    return JsonResponse({**venda, "alertas_disparados": alertas_disparados}, status=201)


@csrf_exempt
@require_http_methods(["GET", "POST"])
def produtos(request):
    if request.method == "GET":
        return JsonResponse(_read(_file("produtos.json"), []), safe=False)
    try:
        body = json.loads(request.body or b"{}")
        p = {
            "id": str(uuid.uuid4()),
            "nome": body["nome"],
            "categoria": body.get("categoria", ""),
            "preco": float(body["preco"]),
        }
        produtos_list = _read(_file("produtos.json"), [])
        produtos_list.append(p)
        _write(_file("produtos.json"), produtos_list)
        return JsonResponse(p, status=201)
    except Exception as e:
        return HttpResponseBadRequest(str(e))


@require_http_methods(["GET"])
def dashboard(request):
    vendas_list = _read(_file("vendas.json"), [])
    receita_total = sum(v["quantidade"] * v["valorUnitario"] for v in vendas_list)
    ticket_medio = round(receita_total / len(vendas_list), 2) if vendas_list else 0
    top = {}
    for v in vendas_list:
        top[v["produtoId"]] = top.get(v["produtoId"], 0) + v["quantidade"]
    top_produtos = sorted(
        [{"produtoId": k, "quantidade": v} for k, v in top.items()],
        key=lambda x: x["quantidade"],
        reverse=True,
    )[:5]
    serie = {}
    for v in vendas_list:
        dia = v["dataHora"][:10] if v["dataHora"] else "desconhecido"
        serie[dia] = serie.get(dia, 0) + v["quantidade"] * v["valorUnitario"]
    serie_temporal = [{"data": k, "receita": v} for k, v in sorted(serie.items())]
    return JsonResponse(
        {
            "receita_total": receita_total,
            "ticket_medio": ticket_medio,
            "num_vendas": len(vendas_list),
            "top_produtos": top_produtos,
            "serie_temporal": serie_temporal,
        }
    )


# ---------------------------------------------------------------------------
# Alertas
# ---------------------------------------------------------------------------
def _valor_alerta(tipo, venda, vendas_list):
    """Determina qual valor o alerta monitora conforme o tipo."""
    tipo = (tipo or "").lower()
    valor_venda = venda["quantidade"] * venda["valorUnitario"]
    if tipo in ("receita", "receita_total", "vendas"):
        return sum(v["quantidade"] * v["valorUnitario"] for v in vendas_list)
    if tipo in ("quantidade", "quantidade_vendida"):
        return venda["quantidade"]
    # Tipos padrão/valor: valor total da venda atual.
    return valor_venda


def _avaliar_alertas(venda, vendas_list):
    alertas = _read(_file("alertas.json"), [])
    disparados = _read(_file("alertas_disparados.json"), [])
    novos = []
    for alerta in alertas:
        if alerta.get("status") == "disparado":
            continue
        valor = _valor_alerta(alerta.get("tipo"), venda, vendas_list)
        limite = float(alerta.get("limite", 0))
        if valor >= limite:
            disparo = {
                "id": str(uuid.uuid4()),
                "alertaId": alerta.get("id"),
                "descricao": alerta.get("descricao", ""),
                "tipo": alerta.get("tipo", ""),
                "limite": limite,
                "valor": valor,
                "mensagem": f"Alerta disparado: {alerta.get('descricao', '')} ({valor} >= {limite})",
                "dataHora": datetime.now(timezone.utc)
                .replace(microsecond=0)
                .isoformat()
                .replace("+00:00", "Z"),
            }
            alerta["status"] = "disparado"
            disparados.append(disparo)
            novos.append(disparo)

    if novos:
        _write(_file("alertas.json"), alertas)
        _write(_file("alertas_disparados.json"), disparados)
        for dis in novos:
            sse_publish("alerta", dis)
    return novos


@csrf_exempt
@require_http_methods(["GET", "POST"])
def alertas(request):
    if request.method == "GET":
        return JsonResponse(_read(_file("alertas.json"), []), safe=False)
    try:
        body = json.loads(request.body or b"{}")
        alerta = {
            "id": str(uuid.uuid4()),
            "descricao": body["descricao"],
            "tipo": body.get("tipo", "valor_venda"),
            "limite": float(body["limite"]),
            "status": "ativo",
        }
        alertas_list = _read(_file("alertas.json"), [])
        alertas_list.append(alerta)
        _write(_file("alertas.json"), alertas_list)
        return JsonResponse(alerta, status=201)
    except Exception as e:
        return HttpResponseBadRequest(str(e))


@require_http_methods(["GET"])
def alertas_disparados(request):
    return JsonResponse(_read(_file("alertas_disparados.json"), []), safe=False)


@require_http_methods(["GET"])
def vendas_stream(request):
    response = StreamingHttpResponse(_sse_stream(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response

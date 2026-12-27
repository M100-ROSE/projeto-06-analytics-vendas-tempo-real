import json, os, uuid
from pathlib import Path
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

DATA_DIR = Path(__file__).resolve().parents[3] / "data"
PRODUTOS_FILE = DATA_DIR / "produtos.json"
VENDAS_FILE = DATA_DIR / "vendas.json"

DATA_DIR.mkdir(parents=True, exist_ok=True)

def _read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default

def _write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

@require_http_methods(["GET"])
def health(request):
    return JsonResponse({"status": "ok"})

@csrf_exempt
@require_http_methods(["GET", "POST"])
def vendas(request):
    if request.method == "GET":
        vendas = _read(VENDAS_FILE, [])
        periodo = request.GET.get("periodo")
        canal = request.GET.get("canal")
        filtrado = []
        for v in vendas:
            if canal and v.get("canal") != canal:
                continue
            filtrado.append(v)
        return JsonResponse(filtrado, safe=False)
    try:
        body = json.loads(request.body)
        venda = {
            "id": str(uuid.uuid4()),
            "produtoId": body["produtoId"],
            "quantidade": body["quantidade"],
            "valorUnitario": body["valorUnitario"],
            "canal": body.get("canal", ""),
            "dataHora": body.get("dataHora", "")
        }
        vendas = _read(VENDAS_FILE, [])
        vendas.append(venda)
        _write(VENDAS_FILE, vendas)
        return JsonResponse(venda, status=201)
    except Exception as e:
        return HttpResponseBadRequest(str(e))

@csrf_exempt
@require_http_methods(["GET", "POST"])
def produtos(request):
    if request.method == "GET":
        return JsonResponse(_read(PRODUTOS_FILE, []), safe=False)
    try:
        body = json.loads(request.body)
        p = {"id": str(uuid.uuid4()), "nome": body["nome"], "categoria": body.get("categoria", ""), "preco": body["preco"]}
        produtos = _read(PRODUTOS_FILE, [])
        produtos.append(p)
        _write(PRODUTOS_FILE, produtos)
        return JsonResponse(p, status=201)
    except Exception as e:
        return HttpResponseBadRequest(str(e))

@require_http_methods(["GET"])
def dashboard(request):
    vendas = _read(VENDAS_FILE, [])
    produtos = _read(PRODUTOS_FILE, [])
    receita_total = sum(v["quantidade"] * v["valorUnitario"] for v in vendas)
    ticket_medio = round(receita_total / len(vendas), 2) if vendas else 0
    top = {}
    for v in vendas:
        top[v["produtoId"]] = top.get(v["produtoId"], 0) + v["quantidade"]
    top_produtos = sorted([{"produtoId": k, "quantidade": v} for k, v in top.items()], key=lambda x: x["quantidade"], reverse=True)[:5]
    serie = {}
    for v in vendas:
        dia = v["dataHora"][:10] if v["dataHora"] else "desconhecido"
        serie[dia] = serie.get(dia, 0) + v["quantidade"] * v["valorUnitario"]
    serie_temporal = [{"data": k, "receita": v} for k, v in serie.items()]
    return JsonResponse({
        "receita_total": receita_total,
        "ticket_medio": ticket_medio,
        "top_produtos": top_produtos,
        "serie_temporal": serie_temporal,
    })

@require_http_methods(["GET"])
def alertas(request):
    # placeholder: return empty list
    return JsonResponse([], safe=False)

@require_http_methods(["GET"])
def alertas_disparados(request):
    return JsonResponse([], safe=False)

@require_http_methods(["GET"])
def vendas_stream(request):
    # simple SSE stub
    response = JsonResponse({"stream": "sse", "mensagem": "polling"})
    response["Content-Type"] = "text/event-stream"
    return response

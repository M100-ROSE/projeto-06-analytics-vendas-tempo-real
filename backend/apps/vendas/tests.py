import json
import os
import tempfile

from django.test import TestCase

from apps.vendas import views


class VendasApiTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["VENDAS_DATA_DIR"] = self.tmp.name
        with views._sse_lock:
            views._sse_clients.clear()

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("VENDAS_DATA_DIR", None)
        with views._sse_lock:
            views._sse_clients.clear()

    def post_json(self, url, data):
        return self.client.post(url, data=json.dumps(data), content_type="application/json")

    def test_criar_e_listar_alerta(self):
        resp = self.post_json(
            "/api/alertas",
            {"descricao": "Venda alta", "tipo": "valor_venda", "limite": 1000},
        )
        self.assertEqual(resp.status_code, 201)
        alerta = resp.json()
        self.assertEqual(alerta["status"], "ativo")

        lista = self.client.get("/api/alertas").json()
        self.assertEqual(len(lista), 1)
        self.assertEqual(lista[0]["descricao"], "Venda alta")

    def test_venda_dispara_alerta_e_publica_no_sse(self):
        self.post_json(
            "/api/alertas",
            {"descricao": "Venda acima de 500", "tipo": "valor_venda", "limite": 500},
        )
        # Simula um cliente SSE conectado
        import queue

        fila = queue.Queue()
        with views._sse_lock:
            views._sse_clients.append(fila)

        resp = self.post_json(
            "/api/vendas",
            {
                "produtoId": "p1",
                "quantidade": 2,
                "valorUnitario": 300,
                "canal": "online",
            },
        )
        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        self.assertEqual(len(body["alertas_disparados"]), 1)
        self.assertEqual(body["alertas_disparados"][0]["valor"], 600)

        eventos = []
        while not fila.empty():
            eventos.append(fila.get_nowait())
        self.assertTrue(any("event: venda" in e for e in eventos))
        self.assertTrue(any("event: alerta" in e for e in eventos))

        disparados = self.client.get("/api/alertas/disparados").json()
        self.assertEqual(len(disparados), 1)

        # Alerta já disparado não dispara de novo
        resp2 = self.post_json(
            "/api/vendas",
            {"produtoId": "p1", "quantidade": 2, "valorUnitario": 300, "canal": "online"},
        )
        self.assertEqual(resp2.json()["alertas_disparados"], [])

    def test_alerta_receita_total(self):
        self.post_json(
            "/api/alertas",
            {"descricao": "Receita total", "tipo": "receita_total", "limite": 100},
        )
        resp = self.post_json(
            "/api/vendas",
            {"produtoId": "p2", "quantidade": 1, "valorUnitario": 150, "canal": "loja"},
        )
        self.assertEqual(len(resp.json()["alertas_disparados"]), 1)

    def test_venda_sem_alerta_quando_abaixo_do_limite(self):
        self.post_json(
            "/api/alertas",
            {"descricao": "Alto", "tipo": "valor_venda", "limite": 5000},
        )
        resp = self.post_json(
            "/api/vendas",
            {"produtoId": "p1", "quantidade": 1, "valorUnitario": 10, "canal": "online"},
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json()["alertas_disparados"], [])

    def test_filtro_de_vendas_por_canal_e_periodo(self):
        venda = {
            "produtoId": "p1",
            "quantidade": 1,
            "valorUnitario": 100,
            "canal": "online",
            "dataHora": "2026-01-15T10:00:00Z",
        }
        self.post_json("/api/vendas", venda)
        self.assertEqual(len(self.client.get("/api/vendas?canal=online").json()), 1)
        self.assertEqual(len(self.client.get("/api/vendas?canal=loja").json()), 0)
        self.assertEqual(len(self.client.get("/api/vendas?periodo=2026-01").json()), 1)
        self.assertEqual(len(self.client.get("/api/vendas?periodo=2026-02").json()), 0)

    def test_stream_sse_retorna_content_type_e_evento_inicial(self):
        resp = self.client.get("/api/vendas/stream")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/event-stream", resp["Content-Type"])
        self.assertTrue(resp.streaming)
        first = next(iter(resp.streaming_content)).decode()
        self.assertIn("event: conectado", first)
        resp.close()

    def test_dashboard_calcula_totais(self):
        self.post_json(
            "/api/vendas",
            {"produtoId": "p1", "quantidade": 2, "valorUnitario": 50, "canal": "online"},
        )
        data = self.client.get("/api/dashboard").json()
        self.assertEqual(data["receita_total"], 100)
        self.assertEqual(data["ticket_medio"], 100)
        self.assertEqual(data["num_vendas"], 1)

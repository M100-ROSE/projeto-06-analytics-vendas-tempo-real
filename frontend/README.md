# Projeto 06 - Analytics de Vendas em Tempo Real (Frontend)

Frontend em HTML/CSS/JS puro que consome a API Django em `http://localhost:8000/api/`.

## Funcionalidades

- Cards de receita total, ticket médio e número de vendas.
- Gráfico de receita por dia (SVG) e top produtos.
- Indicador de conexão SSE em tempo real (`/api/vendas/stream`).
- Atualização automática ao receber novas vendas e alertas pelo SSE.
- Tabela de vendas com filtros de período e canal.
- Formulário para registrar venda.
- Cadastro de produtos.
- Criação e listagem de alertas e histórico de alertas disparados.

## Como executar

1. Inicie o backend Django (porta 8000):

```bash
cd backend
python -m pip install -r requirements.txt
python manage.py runserver 0.0.0.0:8000
```

2. Sirva o frontend (porta 8080):

```bash
cd frontend
python -m http.server 8080
```

Acesse: http://localhost:8080

## SSE

O frontend abre um `EventSource` em `/api/vendas/stream`. O backend envia:
- `event: venda` ao registrar uma venda;
- `event: alerta` quando um alerta é disparado.

Em caso de queda, o navegador tenta reconectar automaticamente.

## Docker

```bash
docker compose up --build frontend
```

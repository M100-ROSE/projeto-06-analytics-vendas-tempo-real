# Analytics de Vendas em Tempo Real

Aplicação web para visualização em tempo real de vendas, com dashboard de receitas, ticket médio, top produtos, gráficos, filtros de período/canal, registro de vendas, cadastro de produtos e gestão de alertas. Vendas e alertas são enviados em tempo real via **SSE (Server-Sent Events)**.

## Stack
- **Backend**: Python + Django (SQLite como banco padrão; dados da aplicação em arquivos JSON).
- **Frontend**: HTML/CSS/JS puro, sem build e sem dependências externas.
- **Docker**: Compose para backend e frontend.

## Estrutura de pastas

```
backend/
  manage.py
  config/            # configurações do Django (settings, urls, asgi, middleware CORS)
  apps/vendas/       # rotas e views da API (vendas, produtos, dashboard, alertas, SSE)
  data/              # dados JSON (vendas, produtos, alertas, alertas disparados)
  requirements.txt   # dependências Python (Django)
  Dockerfile
frontend/
  index.html
  style.css
  app.js             # lógica da UI (fetch + EventSource/SSE)
  Dockerfile
  README.md
```

## Como rodar

### Backend (Django)

```bash
cd backend
python -m pip install -r requirements.txt
python manage.py check
python manage.py runserver 0.0.0.0:8000
```

A API fica disponível em **http://localhost:8000** (endpoints em `/api/`).

### Frontend

```bash
cd frontend
python -m http.server 8080
```

Acesse **http://localhost:8080**. O frontend chama a API em `http://localhost:8000/api/`.

### Via Docker Compose

```bash
docker compose up --build
```
- **backend**: porta **8000**
- **frontend**: porta **8081** (nginx na porta 80 do container)

## Endpoints da API

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/api/health` | Status da API |
| GET | `/api/vendas?periodo=&canal=` | Lista vendas com filtros |
| POST | `/api/vendas` | Registra venda, publica no SSE e avalia alertas |
| GET/POST | `/api/produtos` | Lista/cadastra produtos |
| GET | `/api/dashboard` | Receita, ticket médio, nº de vendas, top produtos e série por dia |
| GET/POST | `/api/alertas` | Lista/cria alertas (`valor_venda`, `receita_total`, `quantidade`) |
| GET | `/api/alertas/disparados` | Histórico de alertas disparados |
| GET | `/api/vendas/stream` | Stream SSE de vendas (`event: venda`) e alertas (`event: alerta`) |

## Alertas

Ao registrar uma venda, os alertas ativos são avaliados:
- `valor_venda`: valor total da venda atual (`quantidade × valorUnitario`)
- `receita_total`: soma da receita de todas as vendas
- `quantidade`: quantidade vendida na venda atual

Quando o valor atinge o limite, o alerta muda para status `disparado`, é salvo em `data/alertas_disparados.json` e enviado pelo SSE como `event: alerta`.

## Testes

```bash
cd backend
python manage.py test apps.vendas -v 2
```

Cobrem criação/listagem de alertas, disparo de alertas por valor/receita, envio via SSE, filtros de vendas e dashboard. Os testes usam um diretório temporário e não alteram os dados reais.

## Variáveis de ambiente

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `DJANGO_SECRET_KEY` | segredo dev | Chave do Django |
| `DJANGO_DEBUG` | `1` | Modo debug |
| `DJANGO_ALLOWED_HOSTS` | `*` | Hosts permitidos |
| `DJANGO_DB_PATH` | `backend/db.sqlite3` | Caminho do SQLite |
| `CORS_ORIGINS` | `*` | Origens permitidas |
| `DJANGO_TIME_ZONE` | `America/Sao_Paulo` | Fuso horário |
| `VENDAS_DATA_DIR` | `backend/data` | Diretório dos arquivos JSON |

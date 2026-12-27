# Analytics de Vendas em Tempo Real

Aplicação web para visualização em tempo real de vendas, com dashboard de receitas, ticket médio, top produtos, SSE, filtros de período/canal, registro de vendas, cadastro de produtos e gestão de alertas.

## Stack
- **Frontend**: HTML/CSS/JS puro (Vue via CDN) servido por Nginx (Docker) ou aberto diretamente no navegador.
- **Backend**: Python + Django (SQLite).
- **Docker**: Compose para backend e frontend.

## Estrutura de pastas

```
backend/
  manage.py
  config/            # configurações do Django
  apps/              # aplicações (vendas, analytics, etc.)
  data/              # dados de exemplo (JSON)
  requirements.txt   # dependências Python
  Dockerfile         # imagem para backend
  README.md          # (se existir)
frontend/
  index.html
  style.css
  app.js            # lógica de UI (Vue via CDN, fetch, SSE)
  Dockerfile        # imagem nginx para servir o frontend
  README.md
  .gitignore
```

## Como rodar

### Backend (Django)

```bash
cd backend
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

A API fica disponível em **http://localhost:8000** (endpoints em `/api/`).

### Frontend (HTML/JS)

Abra `frontend/index.html` no navegador (ou use um servidor estático simples):
```bash
cd frontend
python -m http.server 8080
```
A interface fica em **http://localhost:8080** (ou a porta do seu servidor).

### Via Docker Compose

```bash
docker compose up --build
```
- **backend**: expõe a porta **8000**  
- **frontend**: expõe a porta **8080** (nginx)

## Variáveis de ambiente (backend)

| Variável             | Padrão | Descrição |
|----------------------|---------|-----------|
| `DJANGO_SECRET_KEY`  | segredo dev | Chave do Django. |
| `DJANGO_DEBUG`       | `1` | Modo debug (dev). |
| `DJANGO_ALLOWED_HOSTS` | `*` | Hosts permitidos. |
| `DJANGO_DB_PATH`     | `backend/db.sqlite3` | Caminho do banco SQLite. |
| `CORS_ORIGINS`       | `*` | Origens permitidas (separadas por vírgula). |
| `DJANGO_TIME_ZONE`   | `America/Sao_Paulo` | Fuso horário. |
| `DJANGO_LOG_LEVEL`   | `WARNING` | Nível de log. |

## O que foi testado

- **Backend**: não há suíte de testes configurada; a validação foi feita via execução de comandos (verifique `python manage.py check`).  
- **Frontend**: não há build (frontend estático); foi verificado que a página carrega e o JS não apresenta erros de sintaxe.  

> **Observação**: As funcionalidades com SSE (`/api/vendas/stream`) foram implementadas, mas não testadas em tempo real (requer backend em execução e browser conectado).

## Links úteis

- [Frontend README](frontend/README.md)  

---

*Este README foi atualizado para refletir a estrutura atual do projeto, incluindo Docker Compose e variáveis de ambiente corretas.*
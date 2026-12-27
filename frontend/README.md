# Projeto 06 - Analytics de Vendas em Tempo Real (Frontend)

## Descrição
Frontend em Vue 3 (via CDN) + HTML/CSS/JS puro que consome a API Django do backend rodando em `http://localhost:8000/api/`.  
Funcionalidades:

- Painel com cards de receita total, ticket médio e número de vendas.
- Gráfico de receita por dia (SVG) e top produtos.
- Indicador "atualizando ao vivo" usando SSE (`/api/vendas/stream`) com fallback polling.
- Tabela de vendas com filtros de período e canal.
- Formulário para registrar venda (POST `/api/vendas`).
- Cadastro de produtos (POST `/api/produtos`, GET `/api/produtos`).
- Gerenciamento de alertas (GET/POST `/api/alertas`, GET `/api/alertas/disparados`).

## Requisitos
- Navegador moderno (Chrome, Firefox, Edge, etc.).
- Backend Django rodando em `http://localhost:8000/`.
- (Opcional) Docker para servir o frontend via Nginx.

## Como executar

1. **Inicie o backend**  
   Certifique-se de que o backend Django está rodando e disponível em `http://localhost:8000/`.  
   ```bash
   cd /caminho/para/backend
   python manage.py runserver 0.0.0.0:8000
   ```

2. **Abra o frontend**  
   - **Sem Docker:**  
     Abra o arquivo `frontend/index.html` diretamente no navegador (ou use um servidor estático simples, ex.: `python -m http.server 8000` dentro da pasta `frontend`).  
   - **Com Docker:**  
     ```bash
     cd /caminho/para/projeto-06-analytics-vendas-tempo-real/frontend
     docker build -t analytics-frontend .
     docker run -d -p 8080:80 analytics-frontend
     ```
     Acesse `http://localhost:8080` no navegador.

## Como funciona

- **API**: todas as requisições são feitas para `http://localhost:8000/api/`.  
- **Fallback**: caso a API não responda, os dados são gerados a partir de um mock local (5 produtos, 40 vendas).  
- **SSE**: o indicador “Atualizando ao vivo” aparece enquanto a conexão EventSource está ativa; em caso de falha, o polling a cada 15 s é usado.  
- **Responsividade**: layout flexível com `flex-wrap` e tamanhos de cartão ajustáveis.

## Estrutura de pastas

```
frontend/
│
├─ index.html      # Estrutura da página
├─ style.css       # Estilos básicos
├─ app.js          # Lógica JavaScript (Vue‑like via CDN, sem build)
├─ Dockerfile      # Imagem Nginx para servir o frontend
├─ .gitignore      # Arquivos ignorados pelo Git
└─ README.md       # Este documento
```

## Notas

- Não é necessário instalar o Node.js ou executar `npm`; o frontend usa apenas o Vue via CDN.
- O backend deve aceitar requisições CORS ou estar rodando na mesma origem (localhost) para evitar bloqueios.
- O mock de dados garante que o aplicativo continue funcional mesmo sem acesso à API.
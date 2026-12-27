# Dockerfile para backend (Django)
FROM python:3.11-slim

# Definir diretório de trabalho
WORKDIR /app

# Copiar arquivos de requisitos e instalar dependências
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar o código da aplicação
COPY . .

# Expor a porta que o Django usa (8000)
EXPOSE 8000

# Variáveis de ambiente padrão
ENV DJANGO_SETTINGS_MODULE=config.settings
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Comando para rodar o servidor de desenvolvimento (ou substituir com gunicorn em produção)
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
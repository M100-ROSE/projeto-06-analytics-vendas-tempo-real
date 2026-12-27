# Dockerfile - Frontend estático
FROM nginx:alpine

# Copia os arquivos do frontend para o diretório de trabalho do nginx
COPY . /usr/share/nginx/html

# Opcional: sobrescreve a configuração padrão para habilitar cache
# (não é necessário para este projeto simples)

EXPOSE 80

# Inicia o servidor nginx
CMD ["nginx", "-g", "daemon off;"]
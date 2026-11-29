FROM mysql:8.4

ENV MYSQL_DATABASE=monitoramento_processos
ENV MYSQL_ALLOW_EMPTY_PASSWORD=yes

COPY init.sql /docker-entrypoint-initdb.d/01-init.sql

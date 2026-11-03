# Imagem da aplicação Django do Tutor IA.
# Debian 12 (bookworm): versão suportada pelo driver ODBC 18 da Microsoft.
FROM python:3.13.18-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Driver ODBC 18 da Microsoft: o mssql-django usa o pyodbc, que depende dele para falar com o SQL Server
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl gnupg ca-certificates \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc \
        | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
    && curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list \
        -o /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 unixodbc \
    && apt-get purge -y --auto-remove gnupg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependências primeiro, para aproveitar o cache do Docker quando só o código muda
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Roda sem privilégios de root
RUN useradd --create-home --uid 1000 app
USER app

EXPOSE 8000

# Servidor de desenvolvimento com recarga automática; produção usará outro servidor
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

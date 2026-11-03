# Tutor IA — IESB / CRIA

Tutor de estudo que responde com o conteúdo e o tom do professor. Produto e código pertencem ao IESB.

Este repositório tem, por enquanto, o **ambiente local de desenvolvimento**: os serviços de apoio rodando em Docker. A aplicação Django entra na próxima etapa.

## Pré-requisitos

- Docker Desktop com Docker Compose
- Cerca de 4 GB de memória livre para os containers (o SQL Server sozinho usa 2 GB)

## Como subir o ambiente

```bash
cp .env.example .env      # depois troque todas as senhas no .env
docker compose up -d
docker compose ps         # todos devem ficar "healthy"
```

Na primeira subida, dois jobs rodam uma vez e encerram sozinhos:

- `sqlserver-init` cria o banco `tutor` com nível de compatibilidade 130 (SQL Server 2016);
- `rustfs-init` cria o bucket `tutor-materials`.

Os dois podem rodar de novo sem problema: se o banco ou o bucket já existir, nada muda.

## Serviços

| Serviço | Para quê | Endereço local | Credenciais (.env) |
|---|---|---|---|
| SQL Server 2022 | Banco relacional (compatibilidade 2016) | `127.0.0.1:1433` | usuário `sa` / `SQLSERVER_SA_PASSWORD` |
| MongoDB 9.0 | Logs de conversa | `127.0.0.1:27017` | `MONGO_ROOT_USERNAME` / `MONGO_ROOT_PASSWORD` |
| Redis 8.10 | Filas e limites de uso | `127.0.0.1:6379` | `REDIS_PASSWORD` |
| Qdrant 1.20 | Busca vetorial do RAG | `http://127.0.0.1:6333` (gRPC: 6334) | cabeçalho `api-key: QDRANT_API_KEY` |
| RustFS 1.0 | Armazenamento compatível com S3 | API: `http://127.0.0.1:9100` | `STORAGE_ACCESS_KEY` / `STORAGE_SECRET_KEY` |
| Painel do RustFS | Ver buckets e arquivos | `http://127.0.0.1:9101/rustfs/console/` | as mesmas do RustFS |

Todas as portas ficam presas em `127.0.0.1`, ou seja, só a sua máquina acessa.

## Comandos úteis

```bash
docker compose ps                 # estado dos serviços
docker compose logs -f qdrant     # acompanhar o log de um serviço
docker compose stop               # parar sem apagar dados
docker compose down               # remover containers (os dados ficam nos volumes)
docker compose down -v            # remover containers E APAGAR todos os dados locais
```

## Decisões deste ambiente

- **SQL Server 2022 em vez de 2016:** a TI do IESB usa a 2016 em produção, mas ela não tem imagem Docker. O banco local é criado com nível de compatibilidade 130, então o SQL Server recusa recursos de T-SQL que a 2016 não tem.
- **RustFS em vez de MinIO:** a imagem Docker do MinIO foi descontinuada. O RustFS é compatível com S3 e simula o Amazon S3 de produção. Ele só aceita endereçamento por caminho (`http://host/bucket`): configure os clientes S3 com *path style*.
- **Porta 9100 no RustFS:** a 9000, padrão do S3 local, costuma estar ocupada por outras ferramentas (ex.: Portainer).

## Dica para Git Bash no Windows

O Git Bash converte caminhos que começam com `/` em caminhos do Windows, o que quebra comandos dentro dos containers. Use `MSYS_NO_PATHCONV=1` na frente:

```bash
MSYS_NO_PATHCONV=1 docker compose exec sqlserver /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa
```

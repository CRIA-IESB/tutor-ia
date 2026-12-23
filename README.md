# Tutor IA — IESB / CRIA

Tutor de estudo que responde com o conteúdo e o tom do professor. Produto e código pertencem ao IESB.

Este repositório tem, por enquanto, o **ambiente local de desenvolvimento**: a aplicação Django (em `backend/`) e os serviços de apoio, todos rodando em Docker. A visão do produto está em [docs/visao-do-produto.md](docs/visao-do-produto.md).

## Pré-requisitos

- Docker Desktop com Docker Compose
- Cerca de 4 GB de memória livre para os containers (o SQL Server sozinho usa 2 GB)

## Como subir o ambiente

```bash
cp .env.example .env      # depois troque todas as senhas no .env
docker compose up -d
docker compose ps         # todos devem ficar "healthy"
docker compose exec backend python manage.py migrate
```

A aplicação fica em http://127.0.0.1:8000/admin/. Para criar o primeiro usuário administrador:

```bash
docker compose exec backend python manage.py createsuperuser
```

Na primeira subida, dois jobs rodam uma vez e encerram sozinhos:

- `sqlserver-init` cria o banco `tutor` com nível de compatibilidade 130 (SQL Server 2016);
- `rustfs-init` cria o bucket `tutor-materials`.

Os dois podem rodar de novo sem problema: se o banco ou o bucket já existir, nada muda.

## Estrutura do backend

```
backend/
├── config/          configurações do projeto Django
└── apps/
    ├── accounts/    usuários, perfis (aluno, professor, administrador) e aceite dos termos (LGPD)
    ├── materials/   arquivos do professor, fila de aprovação, habilidade e personalidade
    ├── chat/        conversas e mensagens do aluno com o tutor
    ├── knowledge/   extrator, trechos e busca no Qdrant (RAG)
    └── speech/      transcrição de áudio com Whisper
```

O modelo de usuário é próprio (`accounts.User`, configurado em `AUTH_USER_MODEL`), para receber depois os campos de perfil e a identificação do SSO do IESB. Os modelos de cada app e onde cada dado fica estão em [docs/modelo-de-dados.md](docs/modelo-de-dados.md). As rotas da API do aluno e do professor, com exemplos de resposta para o front, estão em [docs/api.md](docs/api.md).

## Testes e padrão de código

```bash
# Testes (usam um banco de testes no SQL Server e o banco tutor_test no MongoDB, apagados no fim)
docker compose exec backend python manage.py test apps

# Padrão PEP 8 (D-07) com o Ruff, sem instalar nada na máquina
docker run --rm -v ./backend:/io -w /io ghcr.io/astral-sh/ruff:0.17.3 check
docker run --rm -v ./backend:/io -w /io ghcr.io/astral-sh/ruff:0.17.3 format
```

As regras do Ruff ficam em `backend/ruff.toml`: linhas de até 79 colunas, nomes no padrão PEP 8 e imports ordenados.

### CI no GitHub

A cada pull request e a cada push na `main`, o GitHub Actions (`.github/workflows/ci.yml`) roda o Ruff, confere se falta alguma migration e executa os testes com SQL Server, MongoDB e RustFS de verdade. Como a equipe técnica tem um dev só, o CI faz o papel do segundo revisor: **só faça merge com tudo verde**.

## Serviços

| Serviço | Para quê | Endereço local | Credenciais (.env) |
|---|---|---|---|
| Django 5.2 LTS (`backend`) | Aplicação do Tutor | `http://127.0.0.1:8000` | `DJANGO_SECRET_KEY` |
| Celery (`worker`) | Trabalhos em segundo plano: indexar materiais | sem porta | os mesmos do backend |
| Ollama 0.40 | Modelos de IA locais: embeddings (`bge-m3`) e conversa do tutor (`qwen2.5:3b`) | `http://127.0.0.1:11434` | sem senha |
| SQL Server 2022 | Banco relacional (compatibilidade 2016) | `127.0.0.1:1433` | usuário `sa` / `SQLSERVER_SA_PASSWORD` |
| MongoDB 9.0 | Logs de conversa | `127.0.0.1:27017` | `MONGO_ROOT_USERNAME` / `MONGO_ROOT_PASSWORD` |
| Redis 8.10 | Filas e limites de uso | `127.0.0.1:6379` | `REDIS_PASSWORD` |
| Qdrant 1.20 | Busca vetorial do RAG | `http://127.0.0.1:6333` (gRPC: 6334) | cabeçalho `api-key: QDRANT_API_KEY` |
| RustFS 1.0 | Armazenamento compatível com S3 | API: `http://127.0.0.1:9100` | `STORAGE_ACCESS_KEY` / `STORAGE_SECRET_KEY` |
| Painel do RustFS | Ver buckets e arquivos | `http://127.0.0.1:9101/rustfs/console/` | as mesmas do RustFS |

Todas as portas ficam presas em `127.0.0.1`, ou seja, só a sua máquina acessa.

Além do ambiente local, há um **banco compartilhado** (SQL Server na Azure, só com dados fictícios) para o time ver os mesmos dados enquanto a TI do IESB não entrega o servidor. As migrations chegam nele sozinhas depois que o CI passa na `main`. Como acessar e as regras de uso estão em [docs/banco-compartilhado.md](docs/banco-compartilhado.md).

### Ollama com GPU

O Ollama roda em CPU por padrão. Em máquinas com placa NVIDIA, adicione ao `.env`:

```bash
COMPOSE_FILE=compose.yaml;compose.gpu.yaml   # Windows (separador ;)
COMPOSE_FILE=compose.yaml:compose.gpu.yaml   # Linux e macOS (separador :)
```

Na primeira subida, o job `ollama-init` baixa o modelo de embeddings `bge-m3` (cerca de 1,2 GB) e o modelo de conversa `qwen2.5:3b` (cerca de 1,9 GB). Ele também cria o `bge-m3-cpu`, uma cópia do `bge-m3` que roda só na CPU: numa GPU de 4 GB os dois modelos não cabem juntos, e trocar um pelo outro leva quase 1 minuto. Assim a GPU fica com o modelo de conversa.

### Modelo de conversa

Sem configuração, o tutor usa o `qwen2.5:3b` do Ollama local, escolhido por caber inteiro numa GPU de 4 GB. Ele serve para testar o fluxo, mas não segue bem as regras de ensino. Com uma GPU maior ou com o servidor do piloto, preencha `LLM_BASE_URL`, `LLM_API_KEY` e `LLM_MODEL` no `.env` (qualquer API compatível com OpenAI).

### Embeddings no piloto

Sem configuração, os embeddings vêm do Ollama local. Para usar o provedor em nuvem do piloto, preencha `EMBEDDING_BASE_URL`, `EMBEDDING_API_KEY` e `EMBEDDING_MODEL` no `.env`. Qualquer API compatível com OpenAI serve. Trocar o modelo muda o tamanho dos vetores: apague a coleção `tutor_chunks` do Qdrant e reindexe os materiais pelo painel (Indexações → "Reindexar selecionados").

### Worker do Celery

O worker não recarrega sozinho quando o código muda. Depois de editar algo que roda em segundo plano:

```bash
docker compose restart worker
docker compose logs -f worker   # acompanhar a indexação
```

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
- **Link dos materiais:** o backend fala com o RustFS por `http://rustfs:9000`, endereço que só existe dentro do Docker. Os links que vão para o navegador (fontes das respostas do tutor) são assinados em `STORAGE_PUBLIC_ENDPOINT_URL`, que o `compose.yaml` aponta para `http://127.0.0.1:9100`. Em produção, com o Amazon S3, a variável fica vazia.

## Dica para Git Bash no Windows

O Git Bash converte caminhos que começam com `/` em caminhos do Windows, o que quebra comandos dentro dos containers. Use `MSYS_NO_PATHCONV=1` na frente:

```bash
MSYS_NO_PATHCONV=1 docker compose exec sqlserver /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa
```

# Dados fictícios e acessos do banco

Scripts para ter dados de teste no banco e dar acesso ao time. Valem para o banco compartilhado na Azure (`tutor_iesb`) e para o SQL Server local do `docker compose`. Nenhum dado é real.

| Arquivo | O que faz | Onde rodar |
|---|---|---|
| `01_dados_ficticios.sql` | Carrega o piloto fictício (lista abaixo) | banco `tutor_iesb` ou `tutor` local |
| `02_limpar_dados_ficticios.sql` | Apaga só os dados fictícios (e-mails `@exemplo.test` e matérias `FIC-*`) | o mesmo banco |
| `03_acessos_do_time.sql` | Cria os papéis `time_dev` e `time_leitura` e um usuário por pessoa | só na Azure, banco `tutor_iesb` |
| `04_firewall_do_time.sql` | Libera o IP de cada pessoa no firewall | só na Azure, banco `master` |

As tabelas precisam existir antes: na Azure, o GitHub Actions já aplicou as migrations; no local, rode `docker compose exec backend python manage.py migrate`.

## O que o 01 carrega

| Item | Quantidade |
|---|---|
| Matérias | 3: `FIC-LGPD101` Proteção de Dados e LGPD, `FIC-ALG101` Algoritmos e Programação, `FIC-EST101` Estatística Aplicada |
| Coordenação (grupo Administrador, entra no painel) | 2: `coord.marina`, `coord.rafael` |
| Professores | 3: `prof.helena` (LGPD), `prof.otavio` (Algoritmos), `prof.beatriz` (Estatística) |
| Alunos | 90: `aluno001` a `aluno090`, 30 por matéria (001-030 LGPD, 031-060 Algoritmos, 061-090 Estatística) |
| Turmas e matrículas | 3 turmas (uma por matéria, 2026.2, turma A, com todos os objetivos e o modo Socrático) e 90 matrículas, cada aluno na turma da sua matéria |
| Aceites (LGPD) | todos os alunos aceitaram o uso do tutor; 30 aceitaram o refinamento do modelo, e 2 deles (`aluno030`, `aluno060`) revogaram depois |
| Materiais | 14: 10 aprovados, 3 pendentes e 1 recusado (com motivo) |
| Indexação no RAG | 9 indexados e 1 com erro |
| Transcrições de aula | 2 |
| Conversas | 135, de 0 a 3 por aluno |
| Rastro de acesso às conversas | 11 |

**Senha de todos os usuários fictícios:** `Tutor-Ficticio-2026`. É só para teste; nunca use em conta real.

**Limitações**
- Os arquivos dos materiais não existem no armazenamento: os caminhos são fictícios. No ambiente local, o comando `index_fictitious_materials` (abaixo) resolve isso para 7 materiais de texto.
- As mensagens das conversas ficam no MongoDB e não fazem parte destes scripts. As conversas aparecem na lista, mas vazias.
- Os trechos "indexados" não existem no Qdrant até rodar o mesmo comando.

O 01 recusa rodar duas vezes. Para recarregar, rode o 02 e depois o 01.

## Na Azure, pelo DBeaver

Conecte com o administrador do servidor (`gabriel_tutor`).

1. **Dados:** abra o `01_dados_ficticios.sql` conectado ao banco `tutor_iesb`, selecione tudo (Cmd+A ou Ctrl+A) e execute com **Ctrl+Enter**, como um comando só. Não use Alt+X: ele divide o script em partes e perde as tabelas temporárias. No fim aparece um resumo com as quantidades.
2. **Acessos:** abra o `03_acessos_do_time.sql` no banco `tutor_iesb`, troque cada `<SENHA_...>` só na cópia aberta no DBeaver (não salve o arquivo com senhas) e execute do mesmo jeito. Mande a senha de cada pessoa por mensagem privada.
3. **Firewall:** troque a conexão para o banco `master`, abra o `04_firewall_do_time.sql`, troque cada `<IP_...>` pelo IP da pessoa e execute.

Cada pessoa entra com o seu usuário, sem nunca usar o administrador. Com o papel `time_dev`, ela lê e grava dados, mas não cria nem altera tabelas: o esquema muda só pelo GitHub Actions.

## No ambiente local

Com o `docker compose` rodando, na pasta do repositório:

```bash
docker compose exec -T sqlserver sh -c '/opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -d tutor -b -W' < docker/sqlserver/dados-ficticios/01_dados_ficticios.sql
```

Para limpar, troque o arquivo por `02_limpar_dados_ficticios.sql`. Depois de carregar, entre em http://127.0.0.1:8000/admin/ com `coord.marina` e a senha acima.

### Materiais com conteúdo, para o tutor responder com fonte

O 01 só cria os registros dos materiais. Para o tutor responder citando a fonte, rode depois dele:

```bash
docker compose exec backend python manage.py index_fictitious_materials
```

O comando grava no armazenamento um texto fictício para 7 materiais aprovados (3 de LGPD, 2 de Algoritmos e 2 de Estatística) e indexa cada um no Qdrant, pelo mesmo caminho de um material enviado pelo sistema. Os textos ficam em `backend/apps/knowledge/fictitious_materials/`. Leva cerca de um minuto e pode rodar de novo: cada material troca os trechos antigos pelos novos. As gravações de aula, o material com erro e os pendentes ou recusados ficam como estão. Depois de recarregar os dados (02 e 01), rode o comando outra vez.

Para testar a API do aluno ([docs/api.md](../../../docs/api.md)), ligue `TUTOR_TEST_LOGIN=true` no `.env` e entre pela rota `/api/auth/login/` com um aluno, como `aluno001`, e a mesma senha.

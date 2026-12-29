# API do aluno e do professor (Sprint 3)

> **Rascunho do contrato (S3-01 a S3-03)**, para a Sofia ligar as telas com respostas de exemplo enquanto as rotas não ficam prontas. Os pontos marcados com **(em aberto)** ainda dependem de decisão; o resto só muda combinando com o front.

O que a API cobre nesta sprint: entrada de teste com usuários fictícios, as matérias do aluno, conversas por matéria com histórico próprio, perguntar e receber a resposta com as fontes, avaliar a resposta, pedir ajuda ao professor e o saldo de créditos. Cada aluno só vê as próprias conversas. Para o professor, a fila de dúvidas da turma (tela de Avisos): ver a troca que gerou cada aviso, responder ao aluno ou marcar como resolvido.

## Regras gerais

- **Endereço:** todas as rotas começam com `/api/`. O front é servido pelo mesmo endereço do Django (mesma origem), para o cookie de sessão funcionar sem CORS.
- **Onde ficam as telas:** o Django serve a pasta `frontend/` do repositório como ela está, sem template. A raiz abre o `frontend/index.html` (aluno), e uma pasta abre o `index.html` dela: `http://127.0.0.1:8000/professor/` é o `frontend/professor/index.html`. Os arquivos de `frontend/assets/` saem em `/assets/...`; nas páginas, use caminhos que começam com `/assets/`, para valerem em qualquer pasta. Abrir a página já cria o cookie `csrftoken`. `/api/`, `/admin/` e `/static/` continuam com o Django.
- **Formato:** o corpo vai e volta em JSON (`Content-Type: application/json`). Nomes de campos em inglês, como no código; textos para mostrar ao aluno vêm prontos em português.
- **Sessão:** depois da entrada, o navegador guarda o cookie `sessionid`. As chamadas usam `credentials: 'same-origin'`.
- **CSRF:** todo `POST`, `PUT` e `DELETE` manda o cabeçalho `X-CSRFToken` com o valor do cookie `csrftoken`. O cookie é criado pela rota `GET /api/auth/session/`, que o front chama ao abrir a página. O valor muda depois da entrada: leia o cookie a cada chamada, sem guardar numa variável.
- **Datas:** ISO 8601 com o fuso de Brasília, como `2026-12-16T14:12:05-03:00`.
- **IDs:** matérias, turmas e conversas têm ID numérico. Mensagens têm ID em texto (24 caracteres), porque ficam no MongoDB.
- **Perfil:** as rotas em `/api/teacher/` são do professor; as outras (fora a entrada) são do aluno. Quem não tem o perfil da rota recebe `403`.
- **Tempo de resposta:** perguntar leva alguns segundos (meta: até 30 s). O front mostra o aviso de espera e não deixa mandar outra pergunta enquanto isso.

### Erros

Todo erro volta no mesmo formato, com uma mensagem pronta para mostrar na tela:

```json
{
  "error": {
    "code": "credit_limit_reached",
    "message": "Você usou os seus 100 créditos deste mês. Eles renovam no dia 1º, e aí você pode perguntar de novo."
  }
}
```

| HTTP | `code` | Quando |
|---|---|---|
| 400 | `invalid_request` | Campo faltando ou inválido (pergunta vazia, longa demais, objetivo inexistente). `message` diz qual |
| 401 | `not_authenticated` | Sem sessão. O front volta para a entrada |
| 403 | `forbidden` | Perfil sem acesso à rota, ou objetivo e modo não habilitados na turma |
| 403 | `consent_required` | O aluno ainda não aceitou os termos de uso do tutor |
| 403 | `csrf_failed` | Faltou o cabeçalho `X-CSRFToken` ou ele não confere |
| 404 | `not_found` | Não existe, **ou é de outro aluno**: a API não diz qual dos dois |
| 405 | `method_not_allowed` | Método errado para a rota (ex.: `GET` no login). O cabeçalho `Allow` diz os aceitos |
| 409 | `alert_closed` | O professor tentou responder ou resolver um aviso que já foi tratado |
| 429 | `credit_limit_reached` | O aluno não tem mais créditos no período |
| 503 | `tutor_unavailable` | O modelo, os embeddings ou a busca falharam ou demoraram demais. O aluno pode tentar de novo, e o crédito não é gasto |

## Entrada de teste

Enquanto o login do IESB não chega (previsão de teste: 15/01), a entrada é com usuário e senha de **usuários fictícios**. Ela só funciona com `TUTOR_TEST_LOGIN=true` no `.env` (desligada por padrão) e some quando o SSO entrar.

Os usuários vêm dos [scripts de dados fictícios](../docker/sqlserver/dados-ficticios/README.md): os alunos `aluno001` a `aluno090`, 30 em cada matéria, e os professores `prof.helena`, `prof.otavio` e `prof.beatriz`. A senha está no README dos scripts.

### `GET /api/auth/session/`

Diz quem está na sessão e cria o cookie `csrftoken`.

```json
{
  "authenticated": true,
  "user": {
    "id": 12,
    "name": "Aluno Teste 1",
    "role": "student"
  }
}
```

Sem sessão: `{"authenticated": false, "user": null}`, com `200`. `role` é `student`, `teacher` ou `admin`.

### `POST /api/auth/login/`

```json
{ "username": "aluno1", "password": "..." }
```

Volta `200` com o mesmo corpo do `GET /api/auth/session/`. Usuário ou senha errados: `400 invalid_request`. Com a entrada de teste desligada: `404`.

### `POST /api/auth/logout/`

Encerra a sessão. Volta `204`, sem corpo.

## Créditos

### `GET /api/credits/`

```json
{
  "remaining": 87,
  "limit": 100,
  "period": "month",
  "renews_at": "2027-01-01T00:00:00-03:00"
}
```

`period` é `month` ou `day`, e o texto da tela segue ele: "neste mês" ou "hoje". Cada pergunta respondida gasta 1 crédito; pergunta que falhou com `503` não gasta. A resposta de `POST .../questions/` também traz o saldo atualizado, então o front não precisa chamar esta rota depois de cada pergunta.

**(em aberto)** A regra de créditos ainda é 100 por mês (o que está feito). Se o Pablo decidir por 50 iniciais e 5 por pergunta, os campos continuam os mesmos e só os números mudam.

## Matérias do aluno

### `GET /api/subjects/`

As matérias em que o aluno está matriculado (dados fictícios até as APIs do IESB), cada uma com a turma e o que a turma habilita na tela inicial.

```json
[
  {
    "id": 3,
    "code": "FIS101",
    "name": "Física I",
    "classroom": {
      "id": 7,
      "period": "2026.2",
      "code": "A",
      "teacher_name": "Professora Teste"
    },
    "objectives": [
      { "value": "ask_questions", "label": "Tirar dúvidas" },
      { "value": "test_knowledge", "label": "Testar conhecimentos" }
    ],
    "modes": [
      { "value": "socratic", "label": "Socrático" }
    ]
  }
]
```

`objectives` e `modes` são só os habilitados na turma, na ordem em que aparecem nos cartões. Hoje o único modo ativo é o Socrático (decisão de 01/12).

Os objetivos que existem: `ask_questions` (Tirar dúvidas), `learn_from_scratch` (Aprender do zero), `test_knowledge` (Testar conhecimentos), `prepare_presentation` (Preparar apresentação), `study_plan` (Montar plano de estudos) e `generate_prompts` (Gerar prompts).

## Conversas

### `GET /api/subjects/{subject_id}/conversations/`

As conversas do aluno nessa matéria, da mais recente para a mais antiga. Matéria em que o aluno não está matriculado: `404`.

```json
[
  {
    "id": 41,
    "title": "Atrito estático e dinâmico",
    "objective": { "value": "ask_questions", "label": "Tirar dúvidas" },
    "mode": { "value": "socratic", "label": "Socrático" },
    "created_at": "2026-12-16T14:10:00-03:00",
    "updated_at": "2026-12-16T14:12:05-03:00"
  }
]
```

### `POST /api/subjects/{subject_id}/conversations/`

Abre uma conversa nova (botão de começar na tela inicial e "Nova conversa").

```json
{ "objective": "ask_questions", "mode": "socratic" }
```

Volta `201` com a conversa no formato da lista acima e `"messages": []`. Objetivo ou modo que a turma não habilita: `403 forbidden`. O título começa vazio e vira o começo da primeira pergunta.

### `GET /api/conversations/{conversation_id}/`

A conversa com o histórico (as últimas 100 mensagens, em ordem cronológica). Conversa de outro aluno: `404`.

```json
{
  "id": 41,
  "subject": { "id": 3, "code": "FIS101", "name": "Física I" },
  "title": "Atrito estático e dinâmico",
  "objective": { "value": "ask_questions", "label": "Tirar dúvidas" },
  "mode": { "value": "socratic", "label": "Socrático" },
  "created_at": "2026-12-16T14:10:00-03:00",
  "updated_at": "2026-12-16T14:12:05-03:00",
  "messages": [
    {
      "id": "6761a2f0c1d2e3f4a5b6c7d8",
      "author": "student",
      "content": "Qual a diferença entre atrito estático e dinâmico?",
      "input_type": "text",
      "created_at": "2026-12-16T14:12:00-03:00"
    },
    {
      "id": "6761a2f5c1d2e3f4a5b6c7d9",
      "author": "tutor",
      "content": "Pense num livro parado sobre uma mesa inclinada...",
      "created_at": "2026-12-16T14:12:05-03:00",
      "sources": [
        {
          "material_id": 18,
          "title": "Aula 05 - Atrito",
          "url": "http://localhost:9100/tutor/materials/2026/12/aula05.pdf?X-Amz-..."
        }
      ],
      "rating": "useful"
    }
  ]
}
```

- `author` é `student`, `tutor` ou `teacher`. A mensagem `teacher` é a resposta do professor a um aviso (S3-03): a tela mostra como dele. Ela traz só `id`, `author`, `content` e `created_at`.
- `input_type` é `text` ou `audio` (pergunta falada, guardada só como texto).
- `sources` lista uma fonte por material. `url` expira em pouco tempo (link do armazenamento), por isso é gerado a cada chamada; vem `null` quando o material foi recusado ou desativado depois da resposta, e aí a tela mostra o título sem link.
- `rating` é `useful`, `not_useful` ou `null` (ainda não avaliada). Só aparece nas mensagens do tutor.

## Perguntar

### `POST /api/conversations/{conversation_id}/questions/`

```json
{ "question": "Qual a diferença entre atrito estático e dinâmico?" }
```

A pergunta tem até 2.000 caracteres. Volta `201`:

```json
{
  "question": {
    "id": "6761a2f0c1d2e3f4a5b6c7d8",
    "author": "student",
    "content": "Qual a diferença entre atrito estático e dinâmico?",
    "input_type": "text",
    "created_at": "2026-12-16T14:12:00-03:00"
  },
  "reply": {
    "id": "6761a2f5c1d2e3f4a5b6c7d9",
    "author": "tutor",
    "content": "Pense num livro parado sobre uma mesa inclinada...",
    "created_at": "2026-12-16T14:12:05-03:00",
    "sources": [
      { "material_id": 18, "title": "Aula 05 - Atrito", "url": "http://..." }
    ],
    "rating": null,
    "grounded": true
  },
  "credits": {
    "remaining": 86,
    "limit": 100,
    "period": "month",
    "renews_at": "2027-01-01T00:00:00-03:00"
  }
}
```

**Sem fonte, sem resposta (S3-02):** quando nenhum trecho do material chega à nota mínima de relevância, o tutor recusa com um texto fixo. No meio da conversa, falas curtas que respondem ao tutor ("não sei", "2000 N") são buscadas junto da troca anterior e não são recusadas por serem curtas. A volta é a mesma, com `"grounded": false`, `"sources": []` e o texto de recusa em `content`:

> Não encontrei esse assunto nos materiais de Física I, e eu só respondo com base neles. A sua pergunta ficou registrada para o professor.

Saudação, agradecimento e despedida ("oi", "obrigado!", "tchau") têm uma resposta pronta do tutor, com `"grounded": true` e `"sources": []`: não gastam crédito, não abrem aviso e não viram o título da conversa.

A recusa fica no histórico e abre um aviso na fila do professor. Por enquanto ela **não gasta crédito** (o saldo em `credits` não muda). **(em aberto)** Se o Pablo decidir que gasta, muda só a configuração, não o formato.

Erros: `400` (pergunta vazia ou longa demais), `403 consent_required`, `404`, `429 credit_limit_reached` e `503 tutor_unavailable`. Em todos eles nada é gravado: o histórico não fica com pergunta sem resposta.

## Avaliar a resposta

### `PUT /api/conversations/{conversation_id}/messages/{message_id}/rating/`

```json
{ "rating": "not_useful" }
```

`rating` é `useful` ou `not_useful`. O aluno pode trocar a avaliação: a nova substitui a anterior. Volta `200`:

```json
{ "message_id": "6761a2f5c1d2e3f4a5b6c7d9", "rating": "not_useful" }
```

Mensagem que não é resposta do tutor nessa conversa: `404`. A avaliação `not_useful` também abre um aviso "Aluno não entendeu a resposta" na fila do professor (S3-03).

## Pedir ajuda ao professor

### `POST /api/conversations/{conversation_id}/messages/{message_id}/help/`

Botão "Pedir ajuda à professora" numa resposta do tutor. O comentário é opcional (até 1.000 caracteres):

```json
{ "comment": "Não entendi por que 500 g vira 0,5 kg." }
```

Volta `201`. A avaliação que o aluno já tinha dado continua valendo:

```json
{ "message_id": "6761a2f5c1d2e3f4a5b6c7d9", "rating": null, "help_requested": true }
```

Entra na fila do professor como "Pedido de ajuda", com o comentário. Pedir de novo não duplica o aviso aberto, e sem comentário novo vale o anterior; se o professor já tratou o aviso, abre outro. Mensagem que não é resposta do tutor nessa conversa: `404`.

## Fila de dúvidas do professor (S3-03)

Rotas da tela de Avisos, só para o professor e só com os avisos das turmas dele (aviso de outra turma: `404`). Os gatilhos são:

| `reason.value` | `reason.label` | Quando abre |
|---|---|---|
| `no_source` | Sem resposta no material | O tutor recusou por falta de fonte |
| `not_understood` | Aluno não entendeu a resposta | O aluno avaliou como `not_useful` |
| `help_request` | Pedido de ajuda | O aluno pediu ajuda numa resposta |

**Sem item duplicado:** cada conversa tem no máximo um aviso aberto. Enquanto ele não é respondido ou resolvido, as dúvidas novas da mesma conversa entram nele: o último pedido de ajuda vira a dúvida principal, e as outras ficam em `other_exchanges`. Depois de tratado, um novo pedido de ajuda abre outro aviso, mesmo sobre a mesma resposta; mudar a avaliação dela, não. O aviso aparece só nesta tela; o e-mail espera a TI liberar o SMTP.

### `GET /api/teacher/alerts/`

A fila, dos avisos mais novos para os mais antigos (até 200). `?status=open` traz só os novos; `status` é `open`, `replied` ou `resolved`.

```json
[
  {
    "id": 7,
    "reason": { "value": "no_source", "label": "Sem resposta no material" },
    "status": { "value": "open", "label": "Novo" },
    "student_name": "Ana Souza",
    "topic": "Qual a diferença entre atrito estático e dinâmico?",
    "mode": { "value": "socratic", "label": "Socrático" },
    "classroom": { "id": 1, "subject_name": "Física I", "period": "2026.2", "code": "A" },
    "created_at": "2026-12-16T14:12:05-03:00",
    "handled_at": null
  }
]
```

`topic` é o começo da pergunta que gerou o aviso (vazio depois do prazo de guarda das mensagens). O contador de avisos do menu é o tamanho da lista com `?status=open`.

### `GET /api/teacher/alerts/{alert_id}/`

O aviso com **só as trocas que o geraram**: a pergunta do aluno, a resposta do tutor e o comentário do pedido de ajuda. O professor não vê o resto da conversa, e o acesso fica registrado (LGPD).

```json
{
  "id": 7,
  "reason": { "value": "no_source", "label": "Sem resposta no material" },
  "status": { "value": "open", "label": "Novo" },
  "student_name": "Ana Souza",
  "topic": "Qual a diferença entre atrito estático e dinâmico?",
  "mode": { "value": "socratic", "label": "Socrático" },
  "classroom": { "id": 1, "subject_name": "Física I", "period": "2026.2", "code": "A" },
  "created_at": "2026-12-16T14:12:05-03:00",
  "handled_at": null,
  "question": {
    "id": "6761a2f0c1d2e3f4a5b6c7d8",
    "author": "student",
    "content": "Qual a diferença entre atrito estático e dinâmico?",
    "input_type": "text",
    "created_at": "2026-12-16T14:12:00-03:00"
  },
  "answer": {
    "id": "6761a2f5c1d2e3f4a5b6c7d9",
    "author": "tutor",
    "content": "Não encontrei esse assunto nos materiais de Física I, e eu só respondo com base neles. A sua pergunta ficou registrada para o professor.",
    "created_at": "2026-12-16T14:12:05-03:00",
    "sources": [],
    "rating": null,
    "grounded": false
  },
  "comment": null,
  "teacher_reply": null,
  "other_exchanges": []
}
```

- `comment` é o texto do aluno no pedido de ajuda, ou `null`. É texto simples: a tela não interpreta HTML.
- `other_exchanges` traz as outras dúvidas da conversa que estão no mesmo aviso, cada uma com `reason`, `question`, `answer` e `comment`.

- `answer.grounded` falso é o caso "Fora do material desta disciplina" da tela.
- Depois de respondido, `teacher_reply` traz a mensagem do professor (`author: "teacher"`).
- Passado o prazo de guarda das mensagens, `question` e `answer` vêm `null`.

### `POST /api/teacher/alerts/{alert_id}/reply/`

"Responder ao aluno". A resposta tem até 4.000 caracteres e entra no histórico do aluno como do professor:

```json
{ "text": "A diferença está no slide 4 da aula 5. Veja e me diga se ficou claro." }
```

Volta `201` com o aviso no formato acima, `status` `replied` e `teacher_reply` preenchido. Aviso já tratado: `409 alert_closed`.

### `POST /api/teacher/alerts/{alert_id}/resolve/`

"Marcar como resolvido", sem mandar resposta ao aluno. Sem corpo. Volta `200` com o aviso no formato da fila e `status` `resolved`. Aviso já tratado: `409 alert_closed`.

## Do `tutor.php` para a API

A troca das chamadas do `tutor.js`, do `avaliacao.js` e do `duvida_professor.js` está feita em `frontend/assets/api.js`: na página do aluno (`frontend/index.html`) os três scripts mandam a ação para essa ponte, que chama a rota nova; no site PHP continuam chamando o `tutor.php`. A tela de Avisos do professor (`frontend/professor/index.html`) usa `frontend/assets/professor_api.js`. As duas páginas fazem as chamadas por `frontend/assets/http.js`.

| Ação no `tutor.php` | Rota nova |
|---|---|
| `iniciar` | Guarda objetivo e modo; a conversa é criada na primeira pergunta, para não ficar conversa vazia |
| `nova` | Idem: a conversa anterior continua no histórico |
| `perguntar` | `POST /api/subjects/{id}/conversations/` (só na primeira pergunta) e `POST /api/conversations/{id}/questions/` |
| `avaliar` | `PUT /api/conversations/{id}/messages/{message_id}/rating/` |
| `professor` | `POST /api/conversations/{id}/messages/{message_id}/help/` |
| `creditos` na resposta | `credits` na resposta de perguntar, ou `GET /api/credits/` |
| campo `csrf` no corpo | cabeçalho `X-CSRFToken` |
| `{ok: false, error}` | status HTTP e `{"error": {"code", "message"}}` |

## Depois desta parte

- **Tema sensível:** o quarto gatilho da fila espera a regra de detecção.
- **Aviso por e-mail:** espera a TI liberar o SMTP.
- **Treino pela prova:** a lógica já existe (`chat/exam_practice.py`), mas a rota fica fora do S3-01. Entra se sobrar tempo.
- **Pergunta falada:** a transcrição existe (`apps/speech`), mas a rota fica fora do S3-01.

## Em aberto

| Ponto | Quem decide |
|---|---|
| Regra de créditos: 100 por mês ou 50 iniciais e 5 por pergunta | Pablo |
| A recusa por falta de fonte gasta crédito? (hoje não gasta) | Pablo |
| Como detectar tema sensível (um dos 4 gatilhos do S3-03) | Gabriel e Pablo |

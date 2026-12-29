# Modelo de dados: Tutor IA

> O que cada app guarda, onde guarda e por quê. Complementa a [visão do produto](visao-do-produto.md).
> Última atualização: 03/11/2026.

## Onde cada dado fica

| Dado | Onde | Por quê |
|---|---|---|
| Usuários, aceites, matérias, materiais, conversas, filas | SQL Server | Banco corporativo da TI do IESB, entra no backup dos DBAs |
| Mensagens das conversas | MongoDB | Decisão do kick-off: logs em banco não relacional, com descarte após 5 anos |
| Arquivos dos professores (PDF, slides, gravações) | RustFS local / Amazon S3 em produção | Arquivos grandes fora do banco |
| Trechos dos materiais e vetores (RAG) | Qdrant | Busca por significado e por termo exato |

## Modelos por app

### accounts: contas

| Modelo | Campos principais | Regras |
|---|---|---|
| `User` | os do usuário padrão do Django | Modelo próprio, pronto para receber os dados do SSO do IESB |
| Grupos `Aluno`, `Professor`, `Administrador` | grupos do Django | Uma pessoa pode acumular perfis. Criados pela migration `0002`. O Administrador recebe as permissões do painel na `0004`: cuidar das matérias, revisar materiais e consultar conversas, aceites e filas. Usuários e grupos ficam de fora, porque são da TI (D-08) |
| `Consent` | usuário, finalidade (uso do tutor / refinamento do modelo), versão dos termos, aceito em, revogado em | No máximo um aceite ativo por pessoa e finalidade. Usuário com aceite não pode ser apagado (é a prova da LGPD). O painel só consulta |

### materials: materiais

| Modelo | Campos principais | Regras |
|---|---|---|
| `Subject` | código, nome | Código único |
| `Classroom` (turma) | matéria, professor, período (ex.: 2026.2), turma (ex.: A), objetivos habilitados, modos habilitados | Matéria + período + turma é único. Turma nova começa com todos os objetivos e modos; nunca fica com a lista vazia nem com opção que não existe. A configuração pode ser copiada para outras turmas ou trazida da turma anterior (mesma matéria e professor, último período antes), por `materials/classrooms.py` e pelo painel |
| `Enrollment` (matrícula) | turma, aluno, matriculado em | Um aluno por turma no máximo. Diz quais matérias o aluno vê no tutor e em que turma ele abre a conversa: a API usa a turma do período mais recente de cada matéria (`student_classrooms` e `student_classroom`, em `materials/classrooms.py`). Por enquanto só com dados fictícios, até as APIs do IESB |
| `Material` | matéria, professor, título, tipo, arquivo, status, revisado por, revisado em, motivo da recusa, ativo | Começa como pendente e ativo. Revisado sempre tem revisor e data; recusado sempre tem motivo. As duas regras valem no próprio banco. A **situação** mostrada nas telas (`availability`) junta revisão, indexação e ativo: aguardando revisão, recusado, na fila, processando, disponível, erro ou desativado |
| `TeachingGuidance` | material, habilidades, personalidade | Um por material; preenchido pelo professor depois da aprovação |

Aprovar ou recusar passa sempre por `review_material()` (em `materials/services.py`). Material aprovado entra na fila de indexação.

### chat: conversas

| Modelo | Campos principais | Regras |
|---|---|---|
| `Conversation` | aluno, matéria, título, modo de estudo, objetivo, prova do treino, tópicos da prova, iniciada em, última mensagem em | Não pode ser criada pelo painel. O modo começa como Socrático e o objetivo como Tirar dúvidas, também no próprio banco; o objetivo vai no prompt do tutor. No treino pela prova, guarda a prova e os tópicos listados pelo tutor |
| `ConversationAccessLog` | conversa, acessado por, acessado em | Criado sempre que alguém abre uma conversa no painel (rastro da LGPD). Ninguém altera nem apaga |
| `ReplyFeedback` | conversa, resposta (ID no MongoDB), avaliação (útil / não útil), avisar o professor, comentário do aluno | Uma por resposta; avaliar de novo substitui a anterior, sem apagar o pedido de ajuda. O professor vê o comentário no aviso. Precisa ter avaliação ou pedido de ajuda (regra no próprio banco). Gravada por `rate_reply()` em `chat/feedback.py`, que só aceita respostas do tutor da própria conversa. No painel, só consulta |
| `InteractionUsage` | conversa, resposta (ID no MongoDB), modelo, tokens de entrada, tokens de saída, custo (US$), data | Um por resposta do tutor. O custo usa o preço vigente (`LLM_PRICE_INPUT_PER_MTOK` e `LLM_PRICE_OUTPUT_PER_MTOK`, em US$ por milhão de tokens; zero no Ollama local) e fica gravado. No painel, só consulta, com os totais no topo. Relatório: `python manage.py usage_report --days 30 --projection 40000` |
| `TeacherAlert` | conversa, turma, motivo (sem resposta no material / aluno não entendeu / pedido de ajuda), resposta do tutor (ID no MongoDB), maior relevância e relevância mínima (só na recusa), outras dúvidas da conversa (JSON com esses mesmos campos), situação (novo / respondido / resolvido), tratado por, tratado em, resposta do professor (ID no MongoDB) | A fila de dúvidas da turma (S3-02 e S3-03), aberta por `open_alert()` em `chat/alerts.py`. **No máximo um aviso aberto por conversa** (índice único filtrado no próprio banco): com um aberto, a dúvida nova da mesma conversa entra nele, e o último pedido de ajuda vira a dúvida principal. Depois de tratado, um novo pedido de ajuda abre outro aviso, mesmo sobre a mesma resposta. A turma é a da matrícula do aluno quando o aviso abre. O professor vê só as trocas que geraram o aviso, com o acesso registrado em `ConversationAccessLog`, e responde (`reply_to_alert()`) ou resolve (`resolve_alert()`). Tema sensível espera a regra de detecção. No painel, só consulta |
| Mensagens (MongoDB, coleção `chat_messages`) | conversa, aluno, matéria, autor (aluno / tutor / professor), texto, entrada (texto / áudio), data, trechos usados (só nas respostas do tutor) | Gravadas e lidas por `message_store.py`. Pergunta por áudio guarda só o texto. Cada resposta guarda o material, o título, a posição, o texto e a nota dos trechos que o tutor recebeu. Índice TTL apaga as mensagens após `MESSAGE_RETENTION_DAYS` (padrão: 1825 dias) |

**Pergunta ao tutor** (`answer_question()` em `chat/tutor.py`):

1. Confere se o aluno tem aceite ativo dos termos de uso; sem aceite, a pergunta é recusada.
2. Confere os créditos: cada pergunta respondida gasta um. Com `TUTOR_CREDIT_LIMIT` perguntas (padrão: 100) no período, em todas as conversas do aluno, a pergunta é recusada com `CreditLimitReachedError` e uma mensagem dizendo quando os créditos renovam. O período é `TUTOR_CREDIT_PERIOD`: `month` (renova no dia 1º, o padrão) ou `day` (renova à meia-noite). `remaining_credits()` dá o saldo para a tela. Pergunta sem resposta não é gravada e não gasta crédito.
3. Se a mensagem é só uma saudação, um agradecimento ou uma despedida, responde com um texto pronto (`chat/small_talk.py`), sem busca, modelo, crédito ou aviso. No meio da conversa, a saudação retoma a pergunta que o tutor tinha feito. Os passos seguintes são para as outras mensagens.
4. Busca no Qdrant os 8 trechos mais parecidos com a pergunta, só na matéria da conversa, e fica só com os que chegam à nota mínima de relevância (`TUTOR_MIN_RELEVANCE`, padrão 0.52). No meio da conversa, a fala que não chega lá sozinha ("não sei", "a loja") pode ser só a continuação do assunto: uma chamada curta ao modelo decide isso (`chat/follow_up.py`) e, se for, a busca é refeita com a troca anterior junto. **Sem fonte, sem resposta:** se nenhum trecho chega à nota mínima, o tutor recusa com um texto fixo, grava a pergunta e a recusa e abre um aviso ao professor (`TeacherAlert`). Por padrão a recusa não gasta crédito (`TUTOR_REFUSAL_USES_CREDIT`).
5. Monta o prompt: as regras do modo de estudo da conversa, as 6 últimas mensagens e, junto da pergunta, os trechos e um lembrete das regras do modo.
6. Pede a resposta ao modelo de conversa (`chat/llm.py`, API compatível com OpenAI: Ollama no desenvolvimento) e tira dela os nomes de quem fala ("Aluno:", "Tutor:") que modelos pequenos às vezes escrevem.
7. Grava a pergunta e a resposta e registra os tokens e o custo da resposta (`InteractionUsage`), somados aos da chamada que classificou a fala, quando houve.
8. Devolve um `TutorReply` com o texto e as fontes: uma por material, com título e link do arquivo (`cite_sources()`). O link é gerado na hora, porque o do S3 expira; material que deixou de estar aprovado, ou foi desativado, aparece sem link. Para as respostas do histórico, `cite_sources()` refaz as fontes a partir dos trechos gravados.

Pergunta e resposta só são gravadas se o tutor conseguir responder. Falha do modelo, dos embeddings ou do Qdrant vira `TutorUnavailableError`, para a tela pedir que o aluno tente de novo.

**Treino pela prova** (`start_exam_practice()` em `chat/exam_practice.py`):

1. Confere se o material é uma prova aprovada e ativa da matéria da conversa e se o aluno tem aceite ativo.
2. Lê a prova (até 12.000 caracteres, com o mesmo extrator da indexação) e pede ao modelo a lista dos tópicos cobrados, no máximo 8.
3. Grava a prova e os tópicos na conversa e uma mensagem do tutor com a lista numerada, perguntando qual ou quais o aluno quer estudar. Os tokens e o custo são registrados; listar os tópicos não gasta crédito.
4. Daí em diante, a conversa segue por `answer_question()`, com as regras do treino no prompt: trabalhar só os tópicos escolhidos, um por vez, com perguntas no estilo da prova, sem resolver as questões.

### knowledge: base de conhecimento

| Modelo | Campos principais | Regras |
|---|---|---|
| `IngestionJob` | material, status (na fila / extraindo / indexado / erro / removido do índice), nº de trechos, erro | Criado na aprovação do material. O administrador pode reindexar pelo painel |

**Pipeline de indexação** (tarefa `ingest_material` do Celery, disparada quando o material é aprovado):

1. **Extração** (`extraction.py`): o MarkItDown lê PDF, slides e documentos. Gravações de aula usam o texto da transcrição.
2. **Trechos** (`chunking.py`): um por slide ou por título, para cada trecho tratar de um assunto só. No PDF e no Word sem estilos, que não marcam os títulos, vale a linha curta e isolada. A seção com mais de 700 caracteres (cerca de 175 tokens) vira vários trechos, cortados entre parágrafos, com o título repetido e 100 caracteres de sobreposição. Mudar o corte exige reindexar os materiais e medir a nota mínima de novo.
3. **Embeddings** (`embeddings.py`): API compatível com OpenAI (Ollama no desenvolvimento, provedor em nuvem no piloto, vLLM no servidor próprio).
4. **Qdrant** (`vector_store.py`): coleção `tutor_chunks`, com o texto, o material e a matéria de cada trecho. A busca sempre filtra pela matéria.

Se o material for recusado depois de indexado, a tarefa `remove_material_from_index` tira os trechos do Qdrant. O mesmo vale para o material **desativado** (`set_material_active()` em `materials/services.py`, ações do painel): ele sai das respostas, mas o arquivo, a revisão e o histórico ficam. Reativado, o material aprovado volta para a fila de indexação. Falhas de rede são tentadas de novo sozinhas; outros erros ficam registrados na indexação.

### speech: voz

| Modelo | Campos principais | Regras |
|---|---|---|
| `Transcription` | gravação de aula, status, texto, modelo do Whisper, duração, erro | Só para gravações dos professores; o worker com Whisper ainda vai ser escrito |

**Modos de estudo** (`Conversation.Mode`): por decisão do time (01/12/2026), só o **Socrático** está ativo. Avaliador, Facilitador e Gerador de prompts estão comentados no código, com as regras prontas (as que o Pablo definiu para o protótipo): para reativar, descomentar as linhas deles em `Conversation.Mode`, `MODE_RULES` e `MODE_CHECKLISTS` e gerar a migration. **Objetivos** (`StudyObjective`): Tirar dúvidas, Aprender do zero, Testar conhecimentos, Preparar apresentação, Montar plano de estudos e Gerar prompts.

## Pendências conhecidas

- **Acesso ao painel:** além de estar no grupo Administrador, a pessoa precisa ter "Membro da equipe" (`is_staff`) marcado. Quando o SSO do IESB chegar, isso deve ser automático.
- **Anonimização:** o fluxo de exclusão de dados a pedido do aluno ainda não existe. Ele precisa anonimizar o usuário, as conversas e as mensagens, mantendo a prova do consentimento.
- **Busca híbrida:** por enquanto a busca é só por significado (vetor). A busca por termo exato (BM25), prevista na proposta, entra depois.
- **Número da página:** o MarkItDown não informa a página de cada trecho, então o tutor ainda não consegue citar "livro, página X".
- **PDF escaneado:** o MarkItDown não faz OCR. Para esses casos, o Docling pode entrar como segundo extrator.
- **Provedor de embeddings do piloto:** ainda não escolhido. Até lá, o Ollama local cobre o desenvolvimento.
- **Qualidade das respostas:** o modelo de desenvolvimento (`qwen2.5:3b`, o que cabe numa GPU de 4 GB) não segue bem as regras de ensino: em testes, entregou resultados de exercícios e fugiu de perguntas fora do material. A avaliação de verdade precisa ser feita com o modelo do piloto.
- **Requisitos oficiais ainda fora do tutor:** aplicar a configuração da turma ao abrir a conversa pelo painel (a API do aluno já confere, pela matrícula, com `is_enabled`; os alunos e turmas de verdade dependem das APIs do IESB), aviso ao professor por e-mail (espera o SMTP da TI; a fila no painel já existe) e o gatilho de tema sensível (espera a regra), resposta assíncrona com limite de 30 s e créditos comprados ou extras (os créditos por período já existem). Dependem do documento de arquitetura.
- **Banco de testes:** o banco que o Django cria para os testes usa a compatibilidade padrão do SQL Server 2022, não a 130 (2016).
- **Usuário do MongoDB:** o ambiente local usa o usuário root; produção precisa de um usuário só da aplicação.

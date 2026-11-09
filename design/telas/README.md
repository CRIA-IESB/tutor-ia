# Telas do Tutor (v1)

Desenho das telas para a entrega de arquitetura e interface de 16/11. Segue o documento de respostas oficiais (*Tutor_IESB_Respostas*) e usa o design system [Organic](../organic/README.md).

Os arquivos `.dc.html` são a fonte do canvas no editor de design do Claude (dependem do `support.js` do editor e não abrem direto no navegador). O canvas publicado é privado: <https://claude.ai/artifact/8XfXm4aoyMKjbZ5YqaQYto>. Compartilhe pelo menu Share para outras pessoas verem.

## As 12 telas

| # | Arquivo | Perfil | O que mostra |
|---|---|---|---|
| 1 | `Main.dc.html` | Aluno | Aceite dos termos no primeiro acesso: uso do tutor (obrigatório) e refinamento do modelo (separado) |
| 2 | `Inicio.dc.html` | Aluno | Disciplina, objetivo da sessão (os 6 do documento) e modo do tutor; créditos, pontos, sequência e conversas anteriores |
| 3 | `Chat.dc.html` | Aluno | Conversa no modo Socrático, troca de modo, citações, painel "Fontes desta resposta", avaliação, avisar e pedir ajuda à professora, anexo e voz |
| 4 | `Estados.dc.html` | Aluno | Resposta passou de 30 s, créditos esgotados, fila virtual, fora do material, tema sensível, tutor indisponível |
| 5 | `Materiais.dc.html` | Professor | Envio de arquivos e gravação de aula, situação de cada material, prévia do texto extraído |
| 6 | `Aprovacao.dc.html` | Administração | Fila de aprovação com checklist "Dentro do padrão?"; recusa exige motivo |
| 7 | `ConfigurarTutor.dc.html` | Professor | Tom das respostas, textos do professor, recursos da turma, texto de recusa e prévia de teste |
| 8 | `Relatorios.dc.html` | Professor | Indicadores, participação por aluno (exporta planilha), temas e lacunas no material |
| 9 | `Avisos.dc.html` | Professor | Sem resposta, insatisfação, pedido de ajuda e tema sensível; responder ou resolver |
| 10 | `Simulados.dc.html` | Aluno | Questão no formato da prova, correção com fonte e lista de simulados |
| 11 | `BancoDeProvas.dc.html` | Aluno | Provas antigas da professora e dos colegas; envio passa pela aprovação |
| 12 | `Desempenho.dc.html` | Aluno | Pontos, nível, sequência, desafio da semana, ranking, semana e conquistas |

## Decisões refletidas nas telas

- **Aprovação de materiais com a equipe do Tutor** (decisão de 09/11), conferindo se está dentro do padrão. Provas enviadas por alunos entram na mesma fila.
- **Objetivo e modo são escolhas do aluno** em cada sessão; o professor ajusta só o tom e os recursos da turma.
- **Contraste para a V1** (item 57): botões terracota com texto escuro, links e textos em terracota escura.
- **Sem dados pessoais guardados:** nomes aparecem porque vêm do sistema acadêmico na hora.

## Pontos em aberto (levar à coordenação)

- Turma ou disciplina como escopo do material e da conversa.
- O professor lê o texto das conversas ou só vê a participação?
- Nome e e-mail do aluno vêm de uma API da TI?
- Aceite para refinar o modelo: opcional ou obrigatório? (jurídico)
- Ranking com nomes de colegas x item 5.b (o aluno não vê dados de colegas).

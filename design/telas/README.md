# Telas do Tutor (v1)

Desenho das telas do projeto Tutor (CRIA / IESB) para a entrega de arquitetura e interface de 16/11. Segue o documento de respostas oficiais (*Tutor_IESB_Respostas*) e adota a identidade visual institucional do IESB.

Os arquivos `.dc.html` são a fonte das telas no canvas do editor de design do Claude. Eles dependem do `support.js` do editor e não abrem diretamente no navegador.

O canvas publicado é privado: <https://claude.ai/artifact/8XfXm4aoyMKjbZ5YqaQYto>. Para compartilhar com outras pessoas, utilize o menu Share.

## As 12 telas

| # | Arquivo | Perfil | O que mostra |
|---|---|---|---|
| 1 | `Main.dc.html` | Aluno | Aceite dos termos no primeiro acesso: uso do tutor (obrigatório) e refinamento do modelo (separado) |
| 2 | `Inicio.dc.html` | Aluno | Disciplina, objetivo da sessão (os 6 do documento) e modo do tutor; créditos, pontos, sequência e conversas anteriores |
| 3 | `Chat.dc.html` | Aluno | Conversa no modo Socrático, troca de modo, citações, painel "Fontes desta resposta", avaliação, avisar e pedir ajuda à professora, anexo e voz |
| 4 | `Estados.dc.html` | Aluno | Resposta passou de 30 s, créditos esgotados, fila virtual, fora do material, tema sensível e tutor indisponível |
| 5 | `Materiais.dc.html` | Professor | Envio de arquivos e gravação de aula, situação de cada material e prévia do texto extraído |
| 6 | `Aprovacao.dc.html` | Administração | Fila de aprovação com checklist "Dentro do padrão?"; recusa exige motivo |
| 7 | `ConfigurarTutor.dc.html` | Professor | Tom das respostas, textos do professor, recursos da turma, texto de recusa e prévia de teste |
| 8 | `Relatorios.dc.html` | Professor | Indicadores, participação por aluno, exportação de planilha, temas e lacunas no material |
| 9 | `Avisos.dc.html` | Professor | Sem resposta, insatisfação, pedido de ajuda e tema sensível; responder ou resolver |
| 10 | `Simulados.dc.html` | Aluno | Questão no formato da prova, correção com fonte e lista de simulados |
| 11 | `BancoDeProvas.dc.html` | Aluno | Provas antigas da professora e dos colegas; envio passa pela aprovação |
| 12 | `Desempenho.dc.html` | Aluno | Pontos, nível, sequência, desafio da semana, ranking, semana e conquistas |

## Identidade visual

As telas adotam a identidade visual do IESB, com uma interface limpa, consistente e responsiva.

- **Vermelho institucional (`#D92936`):** ações principais, destaques e elementos ativos.
- **Vinho (`#66121F`):** navegação lateral e elementos de identidade.
- **Branco (`#FFFFFF`):** cartões, painéis e áreas de conteúdo.
- **Cinza (`#F7F7F8`, `#808285` e tons relacionados):** fundos, textos secundários e divisórias.
- **Preto (`#1D1D1B`):** textos principais.
- **Tipografia:** Inter, com pesos variados para estabelecer hierarquia visual.

A biblioteca `ds/organic/components/bundle.css` continua sendo utilizada como base de componentes e estilos. As personalizações da identidade IESB são aplicadas nos arquivos das telas.

## Decisões refletidas nas telas

- **Aprovação de materiais com a equipe do Tutor** (decisão de 09/11), conferindo se está dentro do padrão. Provas enviadas por alunos entram na mesma fila.
- **Objetivo e modo são escolhas do aluno** em cada sessão; o professor ajusta apenas o tom e os recursos da turma.
- **Identidade visual IESB:** utilização de vermelho, vinho, branco e tons neutros, com tipografia Inter e componentes consistentes.
- **Acessibilidade:** atenção ao contraste entre textos e fundos, legibilidade, organização dos elementos e responsividade.
- **Sem dados pessoais guardados:** nomes aparecem porque vêm do sistema acadêmico na hora.

## Pontos em aberto (levar à coordenação)

- Turma ou disciplina como escopo do material e da conversa.
- O professor lê o texto das conversas ou só vê a participação?
- Nome e e-mail do aluno vêm de uma API da TI?
- Aceite para refinar o modelo: opcional ou obrigatório? (jurídico)
- Ranking com nomes de colegas x item 5.b (o aluno não vê dados de colegas).

## Organização dos arquivos

- `telas/`: arquivos `.dc.html` que compõem as telas do Tutor.
- `ds/organic/components/`: biblioteca CSS utilizada como base visual.
- `support.js`: suporte necessário para renderização das telas no editor.

As telas devem preservar a estrutura e as interações existentes durante ajustes visuais. Novos estilos devem manter a identidade IESB e evitar alterações desnecessárias na biblioteca original.
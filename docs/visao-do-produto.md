# Visão do produto: Tutor IA

> Documento vivo com as decisões de produto da equipe. O que ainda não foi decidido fica em **Pontos em aberto**.
> Última atualização: 03/11/2026.

## Objetivo

O Tutor ensina o aluno **passo a passo**, a partir das aulas, provas e atividades dos professores do IESB. Ele não entrega a resposta pronta: guia o aluno por cada etapa da atividade até que ele chegue à solução.

## Fases

| Fase | Como o tutor funciona |
|---|---|
| **Agora** | Um **professor genérico**: o mesmo jeito de ensinar em todas as matérias, usando os materiais aprovados de cada uma. |
| **Depois** | **Personalidade de cada professor**, criada com Ollama a partir das orientações do próprio professor. Só começa depois da autorização formal de cada professor. |

## Perfis

| Perfil | O que faz |
|---|---|
| **Aluno** | Entra com o login do IESB, conversa com o tutor por texto ou áudio e tem o próprio histórico de conversas. |
| **Professor** | Envia arquivos (gravações de aula, provas, atividades, slides, PDFs). Depois que um arquivo é aprovado, informa as **habilidades** que a atividade trabalha e a **personalidade**, ou seja, como o tutor deve falar com os alunos sobre ela. |
| **Administrador** | Aprova ou recusa os arquivos enviados pelos professores e acessa as conversas dos alunos para refinar o modelo. |

## Fluxos

### 1. Entrada e aceite dos termos

1. O aluno faz login pelo sistema do IESB (SSO), e o Tutor já identifica quem entrou.
2. No primeiro acesso, o aluno aceita os termos de uso e de privacidade (LGPD). Sem o aceite, não usa o Tutor.

### 2. Material do professor

1. O professor envia um arquivo.
2. O extrator lê o texto dos documentos, e o Whisper transcreve as gravações de aula.
3. O arquivo entra na fila de aprovação do administrador.
4. **Recusado:** não é usado pelo tutor.
5. **Aprovado:** volta para o professor preencher **Habilidade** e **Personalidade**. O conteúdo e as orientações passam a alimentar o RAG da matéria.

### 3. Conversa do aluno

1. O aluno escolhe a matéria.
2. Faz a pergunta por texto ou por áudio; o áudio é transcrito pelo Whisper.
3. O tutor busca a resposta nos materiais aprovados daquela matéria (RAG) e ensina passo a passo, seguindo as orientações do professor.
4. Cada conversa fica guardada no histórico do aluno.

### 4. Refinamento do modelo

O administrador acessa as conversas para melhorar as respostas do tutor, dentro das regras de LGPD abaixo.

## LGPD

**Decidido:**

- O aceite dos termos é obrigatório para usar o Tutor.
- As conversas ficam visíveis para o administrador e são usadas para refinar o modelo.
- Quando o aluno pergunta por áudio, guardamos só o texto transcrito; o áudio é descartado (minimização de dados).

**Cuidados recomendados (validar com o encarregado de dados do IESB):**

- **Finalidade específica:** a LGPD exige que o consentimento cite cada finalidade; uma autorização genérica é nula (art. 8º, §4º). O uso das conversas para refinar o modelo precisa aparecer de forma explícita e destacada nos termos.
- **Anonimização:** retirar nome, matrícula e outros dados pessoais das conversas antes de usá-las no refinamento.
- **Rastro de acesso:** registrar qual administrador abriu qual conversa e quando.
- **Retenção:** informar nos termos o prazo de guarda das conversas (o checklist prevê 5 anos) e como elas são descartadas depois.
- **Direitos do aluno:** permitir revogar o consentimento e pedir a exclusão dos dados, inclusive dos conjuntos usados no refinamento.
- **Menores de 18 anos:** calouros menores de idade precisam do consentimento de um responsável (art. 14).
- **Professores:** gravações de aula contêm a voz e a imagem do professor, que também são dados pessoais dele. A autorização prevista para a fase de personalidade deve cobrir também esse uso.

## Pontos em aberto

1. No professor genérico, o aluno escolhe só a matéria ou também a turma?
2. Um material aprovado já é usado pelo tutor antes de o professor preencher Habilidade e Personalidade, ou só depois?
3. O aceite é único ou separado em dois: usar o Tutor e permitir o uso das conversas no refinamento? Se o refinamento for condição obrigatória para usar o Tutor, o consentimento pode ser questionado por não ser livre.
4. Quem é o administrador: a equipe do CRIA ou a TI do IESB? A D-08 deixa a administração dos dados dos alunos com a TI.
5. Os alunos também enviam arquivos, ou só os professores?
6. O tutor também responde em voz? O checklist pede "falar e escutar".
7. Quais formatos o extrator precisa ler: PDF, PPTX, DOCX, fotos de prova (exige OCR)?

## Referências

- Ata nº 01 do kick-off (20/10/2026): decisões D-06, D-08 e D-09.
- Checklist da reunião de kick-off.

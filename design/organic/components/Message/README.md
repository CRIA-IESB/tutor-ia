# Message

Bolhas da conversa com o tutor, marcadores de citação, cartão de fonte e aviso de pergunta fora do material.

## Partes

| Classe | O quê |
|---|---|
| `.msg-student` | Bolha do aluno, à direita, em `color-accent-2-200` |
| `.msg-tutor` | Bolha do tutor, à esquerda, em `color-neutral-100` com sombra |
| `.msg-actions` | Rodapé da resposta: "Isso ajudou?", avaliar, avisar o professor |
| `.cite` | Número da citação dentro do texto |
| `.source-card`, `.source-where`, `.mark` | Cartão do painel "Fontes desta resposta", com o trecho marcado |
| `.notice`, `.notice-title` | Aviso de pergunta fora do material |

## Regras

- Toda resposta baseada no material tem pelo menos uma `.cite`, e o número aponta para um `.source-card` com o arquivo e a página (ou o slide).
- O trecho usado vai marcado com `.mark` no cartão de fonte.
- Fora do material, a resposta vira um `.notice`: diz que não vai responder por conta própria e o que acontece em seguida (o professor é avisado).
- A avaliação ("Sim" / "Não entendi") fica em toda resposta do tutor; ela alimenta a meta de 90% de acerto da V1.
